
from pathlib import Path

from app.quality_checker import check_document_quality


def test_existing_faq_quality():
    file_path = Path("sample_knowledge_base/faq.txt")

    assert file_path.is_file(), "Sample FAQ file is missing"

    result = check_document_quality(str(file_path))

    assert result["total"] > 0
    assert 0 <= result["score"] <= 1
    assert isinstance(result["failed_questions"], list)
    assert isinstance(result["quality_passed"], bool)


def test_incorrect_refund_information_is_rejected(tmp_path):
    # Create an isolated temporary FAQ with incorrect refund information
    test_file = tmp_path / "faq_bad_test.txt"

    bad_faq = """
Q: What are your customer support hours?
A: Monday to Friday, from 9 AM to 6 PM.

Q: How can I return a product?
A: Contact customer support with your order ID to request a return.

Q: How long does a refund take?
A: Approved refunds are processed within 15 to 17 business days.

Q: How can I contact customer support?
A: You can contact our support team through the help section on our website.
"""

    test_file.write_text(bad_faq, encoding="utf-8")

    result = check_document_quality(str(test_file))

    assert result["quality_passed"] is False, (
        "Incorrect refund information was accepted."
    )
