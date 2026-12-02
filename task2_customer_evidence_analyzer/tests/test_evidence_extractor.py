
from app.evidence_extractor import extract_evidence


def test_extract_all_invoice_fields():
    text = """
    INVOICE
    Order ID: ORD-12345
    Date: 2026-10-22
    Product: Wireless Mouse
    Amount: INR 1499.00
    Error Code: E204
    """

    result = extract_evidence(text)

    assert result["order_id"] == "ORD-12345"
    assert result["date"] == "2026-10-22"
    assert result["product"] == "Wireless Mouse"
    assert result["amount"] == "1499.00"
    assert result["currency"] == "INR"
    assert result["error_code"] == "E204"


def test_missing_values_are_not_invented():
    result = extract_evidence("Customer uploaded a blank invoice.")

    assert result["order_id"] is None
    assert result["date"] is None
    assert result["product"] is None
    assert result["amount"] is None
    assert result["currency"] is None
    assert result["error_code"] is None


def test_amount_without_currency_stays_without_currency():
    result = extract_evidence("Amount: 1499.00")

    assert result["amount"] == "1499.00"
    assert result["currency"] is None


def test_extract_fields_when_all_labels_are_on_one_line():
    text = (
        "Order ID: ORD-12345 Date: 2026-10-22 "
        "Product: Wireless Mouse Amount: INR 1499.00 "
        "Error Code: E204"
    )

    result = extract_evidence(text)

    assert result["order_id"] == "ORD-12345"
    assert result["date"] == "2026-10-22"
    assert result["product"] == "Wireless Mouse"
    assert result["amount"] == "1499.00"
    assert result["currency"] == "INR"
    assert result["error_code"] == "E204"


def test_extract_edtech_course_details():
    text = (
        "Order ID: EDU-12345 Date: 2026-10-22 "
        "Course: Python Programming Course "
        "Amount: INR 1999.00 Error Code: E204"
    )

    result = extract_evidence(text)

    assert result["order_id"] == "EDU-12345"
    assert result["date"] == "2026-10-22"
    assert result["product"] == "Python Programming Course"
    assert result["amount"] == "1999.00"
    assert result["currency"] == "INR"
    assert result["error_code"] == "E204"


def test_extract_subscription_name():
    result = extract_evidence(
        "Subscription: Premium Learning Plan Amount: INR 999.00"
    )

    assert result["product"] == "Premium Learning Plan"
    assert result["amount"] == "999.00"
    assert result["currency"] == "INR"

def test_extract_natural_language_date():
    result = extract_evidence(
        "I purchased a Wireless Mouse for INR 1499.00 "
        "on 22 October 2026. My order ID is ORD-12345 "
        "and the error code is E204."
    )

    assert result["date"] == "22 October 2026"
    assert result["order_id"] == "ORD-12345"
    assert result["product"] == "Wireless Mouse"
    assert result["amount"] == "1499.00"
    assert result["currency"] == "INR"
    assert result["error_code"] == "E204"