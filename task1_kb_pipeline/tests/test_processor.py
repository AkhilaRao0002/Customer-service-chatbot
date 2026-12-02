from pathlib import Path

from app.document_processor import process_document


def test_process_document_returns_chunks():
    file_path = Path("sample_knowledge_base/faq.txt")

    assert file_path.is_file(), "Sample FAQ file is missing"

    chunks = process_document(str(file_path))

    assert isinstance(chunks, list)
    assert len(chunks) > 0
    assert all(isinstance(chunk, str) and chunk.strip() for chunk in chunks)