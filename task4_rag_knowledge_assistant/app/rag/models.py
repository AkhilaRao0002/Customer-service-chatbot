
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass
class DocumentMetadata:
    document_id: str
    filename: str
    version: str
    product: str
    region: str
    access_level: str
    effective_date: date
    expiry_date: date | None = None
    policy_id: str | None = None


@dataclass
class KnowledgeDocument:
    metadata: DocumentMetadata
    content: str
    source_path: Path


def is_applicable_on(
    metadata: DocumentMetadata,
    reference_date: date,
) -> bool:
    if metadata.effective_date > reference_date:
        return False

    if (
        metadata.expiry_date is not None
        and metadata.expiry_date < reference_date
    ):
        return False

    return True
