
from app.evidence_comparator import compare_evidence


def sample_document():
    return {
        "order_id": "ORD-12345",
        "date": "2026-10-22",
        "product": "Wireless Mouse",
        "amount": "1499.00",
        "currency": "INR",
        "error_code": "E204",
    }


def test_matching_evidence_is_consistent():
    message = (
        "Order ID: ORD-12345, Date: 2026-10-22, "
        "Product: Wireless Mouse, Amount: INR 1499.00, "
        "Error Code: E204"
    )

    result = compare_evidence(message, sample_document())

    assert result["status"] == "consistent"
    assert result["clarification_required"] is False
    assert len(result["matches"]) == 6
    assert result["conflicts"] == []


def test_amount_conflict_requires_clarification():
    message = (
        "Order ID: ORD-12345, Date: 2026-10-22, "
        "Product: Wireless Mouse, Amount: INR 1999.00, "
        "Error Code: E204"
    )

    result = compare_evidence(message, sample_document())

    assert result["status"] == "conflict"
    assert result["clarification_required"] is True
    assert any(
        item["field"] == "amount"
        for item in result["conflicts"]
    )


def test_missing_evidence_is_not_assumed_to_match():
    result = compare_evidence(
        "I have a problem with my purchase.",
        sample_document(),
    )

    assert result["status"] == "incomplete"
    assert result["clarification_required"] is True
    assert result["matches"] == []


def test_missing_document_values_are_unverified():
    document = sample_document()
    document["error_code"] = None

    result = compare_evidence(
        "Order ID: ORD-12345, Date: 2026-10-22, "
        "Product: Wireless Mouse, Amount: INR 1499.00, "
        "Error Code: E204",
        document,
    )

    assert result["status"] == "incomplete"
    assert any(
        item["field"] == "error_code"
        for item in result["unverified"]
    )
