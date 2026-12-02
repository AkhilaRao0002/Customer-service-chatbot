
import pytest

from src.conversation_manager import ConversationManager


def test_add_user_and_assistant_messages():
    manager = ConversationManager()

    manager.add_message("user", "I need course information")
    manager.add_message("assistant", "Sure, how can I help?")

    assert len(manager.messages) == 2
    assert manager.messages[0]["role"] == "user"
    assert manager.messages[1]["role"] == "assistant"


def test_context_retains_at_least_ten_messages():
    manager = ConversationManager()

    for index in range(15):
        manager.add_message("user", f"Message {index}")

    context = manager.get_context()

    assert len(context) == 10
    assert context[0]["content"] == "Message 5"
    assert context[-1]["content"] == "Message 14"


def test_custom_context_limit():
    manager = ConversationManager(context_limit=15)

    assert manager.context_limit == 15


def test_context_limit_cannot_be_less_than_ten():
    with pytest.raises(ValueError):
        ConversationManager(context_limit=5)


def test_language_switching():
    manager = ConversationManager()

    manager.add_message("user", "Hello", language="en")
    manager.add_message(
        "user",
        "ನನಗೆ ಸಹಾಯ ಬೇಕು",
        language="kn",
    )
    manager.add_message(
        "user",
        "मुझे मदद चाहिए",
        language="hi",
    )

    assert manager.current_language == "hi"
    assert manager.get_language_history() == [
        "en",
        "kn",
        "hi",
    ]


def test_multiple_request_detection():
    manager = ConversationManager()

    requests = manager.split_multiple_requests(
        "I need a refund; also check my order; "
        "additionally update my address"
    )

    assert len(requests) == 3


def test_multiple_requests_are_recorded():
    manager = ConversationManager()

    manager.add_message(
        "user",
        "Check my order; also process my refund",
    )

    assert len(manager.requests) == 2


def test_detect_explicit_correction():
    result = manager_result = ConversationManager.detect_correction(
        "Actually, my order number is ORD-5678"
    )

    assert result["is_correction"] is True
    assert result["marker"] == "actually"
    assert "ORD-5678" in result["corrected_content"]


def test_correction_is_recorded_with_previous_message():
    manager = ConversationManager()

    manager.add_message(
        "user",
        "My order number is ORD-1234",
    )

    manager.add_message(
        "user",
        "Actually, my order number is ORD-5678",
    )

    corrections = manager.get_corrections()

    assert len(corrections) == 1
    assert corrections[0]["previous_user_message"] == (
        "My order number is ORD-1234"
    )
    assert "ORD-5678" in corrections[0]["corrected_content"]


def test_conversation_summary():
    manager = ConversationManager()

    manager.add_message(
        "user",
        "I need help with my order",
        language="en",
    )

    summary = manager.get_summary()

    assert summary["message_count"] == 1
    assert summary["current_language"] == "en"
    assert len(summary["recent_messages"]) == 1


def test_export_and_restore_state():
    manager = ConversationManager()

    manager.add_message(
        "user",
        "ನನಗೆ ಸಹಾಯ ಬೇಕು",
        language="kn",
    )

    state = manager.export_state()
    restored = ConversationManager.restore_state(state)

    assert restored.current_language == "kn"
    assert len(restored.messages) == 1
    assert restored.messages[0]["content"] == (
        "ನನಗೆ ಸಹಾಯ ಬೇಕು"
    )


def test_reject_unsupported_language():
    manager = ConversationManager()

    with pytest.raises(ValueError):
        manager.set_language("fr")


def test_reject_invalid_role():
    manager = ConversationManager()

    with pytest.raises(ValueError):
        manager.add_message("customer", "Hello")
