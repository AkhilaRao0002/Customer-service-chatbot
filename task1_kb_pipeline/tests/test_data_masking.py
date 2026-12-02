from app.data_masking import mask_sensitive_data


def test_sensitive_data_is_masked():
    sample_text = """
    Customer email: akhila@example.com
    Contact number: 9876543210
    Aadhaar number: 1234 5678 9012
    """

    result = mask_sensitive_data(sample_text)
    masked_text = result["masked_text"]

    assert "akhila@example.com" not in masked_text
    assert "9876543210" not in masked_text
    assert "1234 5678 9012" not in masked_text