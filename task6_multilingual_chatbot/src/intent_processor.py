
from .config import INTENT_CONFIDENCE_THRESHOLD


ALLOWED_INTENTS = {
    "conversation",
    "knowledge",
    "support",
    "evidence",
}

AMBIGUOUS_PHRASES = {
    "it",
    "this",
    "that",
    "it is not working",
    "it isn't working",
    "not working",
    "same issue",
    "that one",
    "this one",
    "help",
    "please help",
    "something is wrong",
}


def _get_confidence(classification):
    """Read and validate the classifier's confidence score."""
    try:
        confidence = float(classification.get("confidence"))
    except (TypeError, ValueError):
        return None

    if not 0.0 <= confidence <= 1.0:
        return None

    return confidence


def _is_ambiguous(message):
    """Identify common vague messages that need more context."""
    normalized = " ".join(message.lower().strip().split())

    if not normalized:
        return True

    if normalized in AMBIGUOUS_PHRASES:
        return True

    words = normalized.split()

    # Very short messages without a clear request can be ambiguous.
    if len(words) <= 2 and normalized not in {
        "hi", "hello", "hey", "thanks", "thank you", "okay", "ok"
    }:
        return True

    return False


def evaluate_intent(
    message,
    classification,
    confidence_threshold=None,
):
    print(">>> EVALUATE_INTENT FUNCTION EXECUTED <<<")
    """
    Validate an intent classification and decide whether
    clarification is required.

    Confidence must be supplied by the classifier.
    Missing or invalid confidence is treated as uncertain.
    """
    if confidence_threshold is None:
        confidence_threshold = INTENT_CONFIDENCE_THRESHOLD

    if not 0.0 <= confidence_threshold <= 1.0:
        raise ValueError("Confidence threshold must be between 0 and 1.")

    if not isinstance(classification, dict):
        classification = {}

    intent = classification.get("intent", "")

    if intent not in ALLOWED_INTENTS:
        intent = None

    confidence = _get_confidence(classification)
    print("INTENT DEBUG - message:", message)
    print("INTENT DEBUG - classification:", classification)
    print("INTENT DEBUG - intent:", intent)
    print("INTENT DEBUG - extracted confidence:", confidence)
    print("INTENT DEBUG - threshold:", confidence_threshold)
    print(
        "INTENT DEBUG - high confidence conversation:",
        intent == "conversation"
        and confidence is not None
        and confidence >= confidence_threshold
)
    # Trust high-confidence LLM classifications for natural conversation.
    # Greetings and casual messages should not trigger clarification.
    if intent == "conversation" and confidence is not None and confidence >= confidence_threshold:
        ambiguous = False
    else:
        ambiguous = _is_ambiguous(message)
    print("INTENT PROCESSOR DEBUG:", {
    "intent": intent,
    "confidence": confidence,
    "threshold": confidence_threshold,
    "ambiguous": ambiguous,
    "message": message,
})
    reasons = []

    if intent is None:
        reasons.append("invalid_or_missing_intent")

    if confidence is None:
        reasons.append("missing_or_invalid_confidence")
    elif confidence < confidence_threshold:
        reasons.append("low_intent_confidence")

    if ambiguous:
        reasons.append("ambiguous_message")

    needs_clarification = bool(reasons)

    if needs_clarification:
        clarification_question = (
            "Could you please provide a little more detail "
            "so I can understand what you need help with?"
        )
    else:
        clarification_question = None

    return {
        "intent": intent,
        "confidence": confidence,
        "needs_clarification": needs_clarification,
        "clarification_question": clarification_question,
        "reasons": reasons,
        "explicit_support_request": (
            bool(classification.get("explicit_support_request"))
            and intent == "support"
            and not needs_clarification
        ),
        "is_contact_information": bool(
            classification.get("is_contact_information", False)
        ),
    }
