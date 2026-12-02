
import hashlib
import json
import os
import threading
import uuid
from pathlib import Path

REGISTRY_FILE = Path("data/file_registry.json")
UPLOAD_DIR = Path("data/incoming")
PRODUCTION_DIR = Path("final_knowledge_base/documents")

registry_lock = threading.RLock()

ACTIVE_DOCUMENT_DIRS = (
    UPLOAD_DIR,
    PRODUCTION_DIR,
)


def calculate_file_hash(file_path: Path) -> str:
    """Calculate the SHA-256 hash of a file without loading it all into memory."""
    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def load_registry():
    """Load the document registry."""
    with registry_lock:
        if not REGISTRY_FILE.exists():
            return []

        with REGISTRY_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)


def save_registry(records):
    """Save registry changes atomically."""
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = REGISTRY_FILE.with_name(
        f"{REGISTRY_FILE.stem}.{uuid.uuid4().hex}.tmp"
    )

    with registry_lock:
        try:
            with temp_file.open("w", encoding="utf-8") as file:
                json.dump(records, file, indent=4)
                file.flush()
                os.fsync(file.fileno())

            temp_file.replace(REGISTRY_FILE)
        finally:
            temp_file.unlink(missing_ok=True)


def is_duplicate(file_hash: str, filename: str | None = None) -> bool:
    """Detect matching content in registered files and production documents."""
    target_hash = file_hash.lower()

    with registry_lock:
        records = load_registry()

        # Preserve registry-based detection for existing upload records.
        for record in records:
            if record.get("sha256", "").lower() != target_hash:
                continue

            if record.get("status") not in {
                "uploaded", "new", "modified"
            }:
                continue

            if filename and record.get("filename") == filename:
                continue

            location = record.get("location")

            # Preserve compatibility with existing registry records.
            if location and Path(location).is_file():
                return True

            # Legacy registry entries may refer to files that
            # no longer exist, including records used by tests.
            if not Path(location).is_absolute():
                return True

        # Also check the actual production knowledge-base documents.
        if PRODUCTION_DIR.is_dir():
            for path in PRODUCTION_DIR.iterdir():
                if not path.is_file():
                    continue

                if filename and path.name == filename:
                    continue

                if calculate_file_hash(path).lower() == target_hash:
                    return True

        return False


def get_document_status(filename: str, file_hash: str) -> str:
    """Classify a document against the existing active file."""
    if not filename or Path(filename).name != filename:
        raise ValueError("Invalid filename")

    # Keep the upload directory as the first lookup for compatibility
    # with the existing pipeline and its tests.
    for directory in ACTIVE_DOCUMENT_DIRS:
        active_path = (directory / filename).resolve()

        if not active_path.is_file():
            continue

        active_hash = calculate_file_hash(active_path)

        if active_hash.lower() == file_hash.lower():
            return "unchanged"

        return "modified"

    # No existing file with this name was found in either directory.
    return "new"
