
from datetime import date

from app.rag.models import DocumentMetadata, is_applicable_on


def filter_applicable_documents(
    documents: list[DocumentMetadata],
    reference_date: date | None = None,
) -> list[DocumentMetadata]:
    """
    Keep only documents active on the requested date.

    If no date is supplied, use today's date.
    """
    selected_date = reference_date or date.today()

    return [
        document
        for document in documents
        if is_applicable_on(document, selected_date)
    ]
