
import re

from app.models import Sentiment, Severity, TicketDetails


# Extract information from a raw customer message.
# Never invent details that the customer did not provide.


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

ORDER_PATTERN = re.compile(r"\bORD[-#\s]?[A-Z0-9-]{4,}\b", re.IGNORECASE)

PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)"
)


PRODUCT_KEYWORDS = {
    "laptop": "Laptop",
    "phone": "Phone",
    "mobile": "Mobile phone",
    "headphones": "Headphones",
    "charger": "Charger",
    "tablet": "Tablet",
    "monitor": "Monitor",
    "keyboard": "Keyboard",
    "mouse": "Mouse",
}


ISSUE_KEYWORDS = {
    "has not been delivered": "Order not delivered",
    "hasn't been delivered": "Order not delivered",
    "not been delivered": "Order not delivered",
    "not delivered": "Order not delivered",
    "hasn't arrived": "Order not delivered",
    "has not arrived": "Order not delivered",
    "late delivery": "Delayed delivery",
    "delayed": "Delayed delivery",
    "refund": "Refund request",
    "return": "Product return",
    "damaged": "Damaged product",
    "broken": "Product not working",
    "not working": "Product not working",
    "defective": "Defective product",
    "payment failed": "Payment failure",
    "charged twice": "Duplicate payment",
    "wrong item": "Incorrect item received",
    "cancel my order": "Order cancellation",
}


def extract_email(message: str) -> str | None:
    """Extract the first email address found in the message."""
    match = EMAIL_PATTERN.search(message)
    return match.group(0) if match else None


def extract_order_id(message: str) -> str | None:
    """Extract an order ID when it matches a recognized pattern."""
    match = ORDER_PATTERN.search(message)
    if not match:
        return None

    return re.sub(r"[-#\s]", "", match.group(0)).upper()


def extract_phone(message: str) -> str | None:
    """Extract a phone-like number for later validation."""
    match = PHONE_PATTERN.search(message)
    return match.group(0).strip() if match else None


def extract_product(message: str) -> str | None:
    """Identify a product using known product keywords."""
    text = message.lower()

    for keyword, product_name in PRODUCT_KEYWORDS.items():
        if re.search(r"\b" + re.escape(keyword) + r"\b", text):
            return product_name

    return None


def extract_issue(message: str) -> str | None:
    """Identify a known issue from the customer's message."""
    text = message.lower()

    for keyword, issue_name in ISSUE_KEYWORDS.items():
        if keyword in text:
            return issue_name

    return None


def detect_sentiment(message: str) -> Sentiment:
    """Apply a basic, explainable sentiment heuristic."""
    text = message.lower()

    very_negative_phrases = [
        "furious",
        "unacceptable",
        "worst service",
        "extremely disappointed",
        "never buying again",
    ]

    negative_phrases = [
        "angry",
        "frustrated",
        "disappointed",
        "terrible",
        "poor service",
        "not happy",
    ]

    positive_phrases = [
        "thank you",
        "great service",
        "excellent",
        "happy with",
        "appreciate your help",
    ]

    if any(phrase in text for phrase in very_negative_phrases):
        return Sentiment.VERY_NEGATIVE

    if any(phrase in text for phrase in negative_phrases):
        return Sentiment.NEGATIVE

    if any(phrase in text for phrase in positive_phrases):
        return Sentiment.POSITIVE

    return Sentiment.NEUTRAL


def detect_severity(message: str) -> Severity:
    """Estimate issue severity using normalized risk indicators."""

    # Normalize punctuation and spacing.
    text = re.sub(r"[^a-z0-9\s]", " ", message.lower())
    text = re.sub(r"\s+", " ", text).strip()

    critical_indicators = [
        "safety hazard",
        "caught fire",
        "electric shock",
        "security breach",
        "multiple customers affected",
        "data breach",
    ]

    high_indicators = [
        "completely unusable",
        "business stopped",
        "payment charged twice",
        "charged twice",
        "urgent",
        "cannot access my account",
        "payment deducted but course not activated",
        "payment successful but course not activated",
        "payment deducted but not showing",
        "payment successful but not showing",
        "paid for the course but it isn t showing",
        "paid for the course but it is not showing",
        "paid but course not showing",
    ]

    medium_indicators = [
        "payment failed",
        "payment pending",
        "payment not reflecting",
        "course not activated",
        "course not showing",
        "not working",
        "broken",
        "damaged",
        "unable to access purchased course",
    ]

    if any(phrase in text for phrase in critical_indicators):
        return Severity.CRITICAL

    if any(phrase in text for phrase in high_indicators):
        return Severity.HIGH

    if any(phrase in text for phrase in medium_indicators):
        return Severity.MEDIUM

    return Severity.LOW


def extract_ticket_details(message: str) -> TicketDetails:
    """
    Convert a raw customer message into structured ticket details.

    Unknown values remain None rather than being invented.
    """
    return TicketDetails(
        customer_name=None,
        order_id=extract_order_id(message),
        product=extract_product(message),
        issue=extract_issue(message),
        evidence=[],
        contact_email=extract_email(message),
        contact_phone=extract_phone(message),
    )


def find_missing_fields(details: TicketDetails) -> list[str]:
    """
    Identify missing information required for ticket processing.

    The initial mandatory fields are issue, customer contact,
    and order ID when the issue is order-related.
    """
    missing = []

    if not details.issue:
        missing.append("issue_description")

    if not details.contact_email and not details.contact_phone:
        missing.append("contact_information")

    order_related_issues = {
        "Order not delivered",
        "Delayed delivery",
        "Refund request",
        "Product return",
        "Order cancellation",
        "Incorrect item received",
        "Duplicate payment",
    }

    if details.issue in order_related_issues and not details.order_id:
        missing.append("order_id")

    return missing


def generate_follow_up_questions(missing_fields: list[str]) -> list[str]:
    """Generate a clear question for each missing mandatory field."""
    questions = {
        "issue_description": (
            "Could you describe the problem you are experiencing?"
        ),
        "contact_information": (
            "Could you provide an email address or phone number "
            "so our support team can contact you?"
        ),
        "order_id": (
            "Could you provide your order ID so we can investigate?"
        ),
    }

    return [
        questions[field]
        for field in missing_fields
        if field in questions
    ]
