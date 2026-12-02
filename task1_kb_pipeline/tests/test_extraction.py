from pathlib import Path

from app.text_extraction import extract_text


def test_extract_text_from_file():
    file_path = Path("sample_knowledge_base/faq.txt")

    assert file_path.is_file(), "Sample FAQ file is missing"

    text = extract_text(str(file_path))

    assert isinstance(text, str)
    assert text.strip(), "Extracted text should not be empty"