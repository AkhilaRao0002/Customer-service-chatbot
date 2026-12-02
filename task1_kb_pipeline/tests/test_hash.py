from app.duplicate_detection import (
    calculate_file_hash,
    calculate_upload_hash,
)


def test_file_hash_methods_match():
    file_path = "sample_knowledge_base/faq.txt"

    hash1 = calculate_file_hash(file_path)

    with open(file_path, "rb") as file:
        hash2 = calculate_upload_hash(file)

    assert hash1 == hash2
    assert len(hash1) == 64