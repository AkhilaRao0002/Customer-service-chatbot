
import hashlib
import json
from datetime import date
from pathlib import Path

from app.rag.models import DocumentMetadata, KnowledgeDocument


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DOCUMENTS_DIR = (
    PROJECT_ROOT.parent
    / "task1_kb_pipeline"
    / "final_knowledge_base"
    / "documents"
)
DEFAULT_METADATA_FILE = PROJECT_ROOT / "data" / "document_metadata.json"


def load_knowledge_documents(
    documents_dir: Path = DEFAULT_DOCUMENTS_DIR,
    metadata_file: Path = DEFAULT_METADATA_FILE,
) -> list[KnowledgeDocument]:
    """
    Load Markdown documents only when their metadata is explicitly configured.

    Files with missing or invalid metadata are skipped.
    Identical file contents are loaded only once.
    """
    documents_dir = Path(documents_dir)
    metadata_file = Path(metadata_file)

    if not documents_dir.is_dir():
        raise FileNotFoundError(
            f"Knowledge documents directory not found: {documents_dir}"
        )

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Document metadata file not found: {metadata_file}"
        )

    with metadata_file.open("r", encoding="utf-8") as file:
        manifest = json.load(file)

    if not isinstance(manifest, dict):
        raise ValueError("Document metadata must be a JSON object.")

    loaded_documents = []
    seen_hashes = set()

    for source_path in sorted(documents_dir.glob("*.md")):
        content = source_path.read_text(encoding="utf-8").strip()

        if not content:
            print(f"Skipped empty document: {source_path.name}")
            continue

        content_hash = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

        if content_hash in seen_hashes:
            print(f"Skipped duplicate content: {source_path.name}")
            continue

        raw_metadata = manifest.get(source_path.name)

        if not isinstance(raw_metadata, dict):
            print(
                f"Skipped unconfigured document: {source_path.name}"
            )
            continue

        try:
            metadata = DocumentMetadata(
                document_id=str(raw_metadata["document_id"]),
                filename=source_path.name,
                version=str(raw_metadata["version"]),
                product=str(raw_metadata["product"]),
                region=str(raw_metadata["region"]),
                access_level=str(raw_metadata["access_level"]).lower(),
                effective_date=date.fromisoformat(
                    raw_metadata["effective_date"]
                ),
                expiry_date=(
                    date.fromisoformat(raw_metadata["expiry_date"])
                    if raw_metadata.get("expiry_date")
                    else None
                ),
                policy_id=str(raw_metadata.get("policy_id") or raw_metadata["document_id"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            print(
                f"Skipped document with invalid metadata "
                f"({source_path.name}): {exc}"
            )
            continue

        required_values = (
            metadata.document_id,
            metadata.version,
            metadata.product,
            metadata.region,
        )

        if any(not value.strip() for value in required_values):
            print(
                f"Skipped document with blank metadata: {source_path.name}"
            )
            continue

        if metadata.access_level not in {
            "public",
            "internal",
            "confidential",
            "restricted",
        }:
            print(
                f"Skipped document with invalid access level: "
                f"{source_path.name}"
            )
            continue

        if (
            metadata.expiry_date is not None
            and metadata.expiry_date < metadata.effective_date
        ):
            print(
                f"Skipped document with invalid policy dates: "
                f"{source_path.name}"
            )
            continue

        loaded_documents.append(
            KnowledgeDocument(
                metadata=metadata,
                content=content,
                source_path=source_path,
            )
        )
        seen_hashes.add(content_hash)

    return loaded_documents
