from app.risk_detection import detect_high_risk


def test_account_compromise():
    result = detect_high_risk(
        "Someone accessed my account without permission."
    )

    assert result["is_high_risk"] is True
    assert "account_compromise" in result["risk_categories"]


def test_duplicate_payment():
    result = detect_high_risk(
        "My payment was deducted three times."
    )

    assert result["is_high_risk"] is True
    assert "duplicate_payment" in result["risk_categories"]


def test_unauthorized_transaction():
    result = detect_high_risk(
        "I did not make this transaction. Someone used my card without permission."
    )

    assert result["is_high_risk"] is True
    assert "unauthorized_transaction" in result["risk_categories"]


def test_legal_threat():
    result = detect_high_risk(
        "I am going to take legal action against your company."
    )

    assert result["is_high_risk"] is True
    assert "legal_threat" in result["risk_categories"]


def test_data_breach():
    result = detect_high_risk(
        "My personal information was leaked."
    )

    assert result["is_high_risk"] is True
    assert "data_breach" in result["risk_categories"]


def test_normal_message_is_not_high_risk():
    result = detect_high_risk(
        "Can you please explain how to download my invoice?"
    )

    assert result["is_high_risk"] is False
    assert result["risk_categories"] == []