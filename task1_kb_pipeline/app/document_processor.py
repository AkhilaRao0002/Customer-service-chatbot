
from app.text_extraction import extract_text
from app.text_chunking import chunk_text
from app.data_masking import mask_sensitive_data


def process_document(file_path: str) -> list[str]:
    text = extract_text(file_path)

    if not text.strip():
        raise ValueError("No readable text found in the document")

    # Mask sensitive information before chunking
    result = mask_sensitive_data(text)
    masked_text = result["masked_text"]

    if not masked_text.strip():
        raise ValueError("No usable text remains after masking")

    chunks = chunk_text(masked_text)
    return chunks