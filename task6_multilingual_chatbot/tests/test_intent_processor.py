
import pytest

from src.intent_processor import evaluate_intent


def test_high_confidence_knowledge_intent():
    result = evaluate_intent(
        "What is your refund policy?",
        {"intent": "knowledge", "confidence": 0.95},
    )

    assert result["intent"] == "knowledge"
    assert result["needs_clarification"] is False


def test_high_confidence_support_intent():
    result = evaluate_intent(
        "Please create a support ticket for my payment issue.",
        {
            "intent": "support",
            "confidence": 0.92,
            "explicit_support_request": True,
        },
    )

    assert result["intent"] == "support"
    assert result["explicit_support_request"] is True


def test_low_confidence_requires_clarification():
    result = evaluate_intent(
        "I need help with my order",
        {"intent": "knowledge", "confidence": 0.35},
    )

    assert result["needs_clarification"] is True
    assert "low_intent_confidence" in result["reasons"]


def test_missing_confidence_requires_clarification():
    result = evaluate_intent(
        "Where is my order?",
        {"intent": "knowledge"},
    )

    assert result["needs_clarification"] is True
    assert "missing_or_invalid_confidence" in result["reasons"]


def test_invalid_confidence_requires_clarification():
    result = evaluate_intent(
        "Where is my order?",
        {"intent": "knowledge", "confidence": 1.5},
    )

    assert result["needs_clarification"] is True


def test_ambiguous_message_requires_clarification():
    result = evaluate_intent(
        "It isn't working",
        {"intent": "support", "confidence": 0.95},
    )

    assert result["needs_clarification"] is True
    assert "ambiguous_message" in result["reasons"]


def test_empty_message_requires_clarification():
    result = evaluate_intent(
        "",
        {"intent": "knowledge", "confidence": 0.95},
    )

    assert result["needs_clarification"] is True


def test_invalid_intent_requires_clarification():
    result = evaluate_intent(
        "Where is my order?",
        {"intent": "unknown", "confidence": 0.95},
    )

    assert result["intent"] is None
    assert result["needs_clarification"] is True


def test_conversation_greeting_does_not_need_clarification():
    result = evaluate_intent(
        "Hello",
        {"intent": "conversation", "confidence": 0.99},
    )

    assert result["needs_clarification"] is False


def test_custom_confidence_threshold():
    result = evaluate_intent(
        "Where is my order?",
        {"intent": "knowledge", "confidence": 0.75},
        confidence_threshold=0.80,
    )

    assert result["needs_clarification"] is True


def test_invalid_threshold_is_rejected():
    with pytest.raises(ValueError):
        evaluate_intent(
            "Where is my order?",
            {"intent": "knowledge", "confidence": 0.90},
            confidence_threshold=1.5,
        )


def test_support_request_not_confirmed_when_clarification_needed():
    result = evaluate_intent(
        "It isn't working",
        {
            "intent": "support",
            "confidence": 0.95,
            "explicit_support_request": True,
        },
    )

    assert result["needs_clarification"] is True
    assert result["explicit_support_request"] is False
