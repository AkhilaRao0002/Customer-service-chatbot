from datetime import datetime, timedelta, timezone

from app.escalation import EscalationEngine


def test_first_negative_message_does_not_escalate():
    engine = EscalationEngine()

    result = engine.evaluate(
        "conv-001",
        "My issue is unresolved.",
        {"sentiment": "negative"},
    )

    assert result["escalation_required"] is False


def test_three_consecutive_negative_messages_escalate():
    engine = EscalationEngine()
    sentiment = {"sentiment": "negative"}

    engine.evaluate("conv-002", "First complaint", sentiment)
    engine.evaluate("conv-002", "Second complaint", sentiment)

    result = engine.evaluate(
        "conv-002",
        "Third complaint",
        sentiment,
    )

    assert result["escalation_required"] is True
    assert result["record"]["activated_condition"] == (
        "repeated_negative_messages"
    )


def test_high_risk_issue_escalates_immediately():
    engine = EscalationEngine()

    result = engine.evaluate(
        "conv-003",
        "Someone accessed my account.",
        {"sentiment": "neutral"},
        {
            "is_high_risk": True,
            "risk_categories": ["account_compromise"],
        },
    )

    assert result["escalation_required"] is True
    assert result["record"]["activated_condition"] == "high_risk"


def test_negative_conversation_escalates_after_15_minutes():
    start = datetime(2026, 10, 31, 9, 0, tzinfo=timezone.utc)

    engine = EscalationEngine(clock=lambda: start)

    engine.evaluate(
        "conv-004",
        "My payment issue is unresolved.",
        {"sentiment": "negative"},
        now=start,
    )

    result = engine.check_timeouts(
        now=start + timedelta(minutes=16)
    )

    assert len(result) == 1
    assert result[0]["activated_condition"] == (
        "negative_unresolved_timeout"
    )


def test_timeout_escalation_contains_conversation_summary():
    start = datetime(2026, 10, 31, 9, 0, tzinfo=timezone.utc)

    engine = EscalationEngine(clock=lambda: start)

    engine.evaluate(
        "conv-005",
        "My payment issue is unresolved.",
        {"sentiment": "negative"},
        now=start,
    )

    engine.evaluate(
        "conv-005",
        "I contacted support twice.",
        {"sentiment": "negative"},
        now=start + timedelta(minutes=2),
    )

    result = engine.check_timeouts(
        now=start + timedelta(minutes=16)
    )

    summary = result[0]["conversation_summary"]

    assert "My payment issue is unresolved." in summary
    assert "I contacted support twice." in summary


def test_escalated_conversation_is_not_escalated_again():
    engine = EscalationEngine()

    sentiment = {"sentiment": "negative"}

    engine.evaluate("conv-006", "First complaint", sentiment)
    engine.evaluate("conv-006", "Second complaint", sentiment)

    engine.evaluate("conv-006", "Third complaint", sentiment)

    result = engine.evaluate(
        "conv-006",
        "Another complaint",
        sentiment,
    )

    assert result["escalation_required"] is False
    assert len(engine.escalation_records) == 1

def test_unrelated_issues_have_independent_negative_counts():
    engine = EscalationEngine()
    sentiment = {"sentiment": "negative"}

    # Two negative messages about the payment issue.
    engine.evaluate(
        "conv-007", "Payment deducted twice.", sentiment,
        issue_id="payment-001"
    )
    engine.evaluate(
        "conv-007", "I still need a payment refund.", sentiment,
        issue_id="payment-001"
    )

    # One negative message about an unrelated delivery issue.
    result = engine.evaluate(
        "conv-007", "My delivery is also delayed.", sentiment,
        issue_id="delivery-001"
    )

    assert result["escalation_required"] is False

    # Third negative payment message should escalate payment only.
    result = engine.evaluate(
        "conv-007", "Nobody has resolved my payment problem.", sentiment,
        issue_id="payment-001"
    )

    assert result["escalation_required"] is True
    assert result["record"]["issue_id"] == "payment-001"

    # Delivery issue must remain independent.
    assert engine.conversations["delivery-001"]["escalated"] is False


def test_high_risk_escalation_does_not_escalate_unrelated_issue():
    engine = EscalationEngine()

    result = engine.evaluate(
        "conv-008",
        "Someone accessed my account without permission.",
        {"sentiment": "neutral"},
        {
            "is_high_risk": True,
            "risk_categories": ["account_compromise"],
        },
        issue_id="account-001",
    )

    assert result["escalation_required"] is True

    # A separate delivery issue in the same conversation is unaffected.
    result = engine.evaluate(
        "conv-008",
        "Where is my delivery?",
        {"sentiment": "negative"},
        issue_id="delivery-002",
    )

    assert result["escalation_required"] is False
    assert engine.conversations["delivery-002"]["escalated"] is False