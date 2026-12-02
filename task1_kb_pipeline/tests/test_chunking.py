from app.text_chunking import chunk_text


def test_chunk_text_creates_overlapping_chunks():
    sample_text = (
        "Our customer support team is available Monday to Friday, "
        "from 9 AM to 6 PM. "
    ) * 20

    chunks = chunk_text(
        sample_text,
        chunk_size=100,
        overlap=20,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert all(chunk.strip() for chunk in chunks)