import re

from app.models import SupportTicket


def redact_credentials(text: str) -> str:
    """Redact values explicitly labelled as passwords or secrets."""

    return re.sub(
        r"(?i)\b(password|passcode|secret)\b"
        r"(?:\s+is\s+|\s*[:=]\s*|\s+)\S+",
        lambda match: f"{match.group(1)}=[REDACTED]",
        text,
    )


def mask_sensitive_data(text: str) -> str:
    """Mask common personal, payment, and credential information."""

    # Mask labelled credentials first.
    text = redact_credentials(text)

    # Mask email addresses.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL REDACTED]",
        text,
    )

    # Mask payment card numbers (13–19 digits).
    text = re.sub(
        r"\b(?:\d[ -]?){13,19}\b",
        "[CARD NUMBER REDACTED]",
        text,
    )

    # Mask phone numbers with 10–15 digits.
    def mask_phone(match):
        value = match.group(0)
        digits = re.sub(r"\D", "", value)

        if 10 <= len(digits) <= 15:
            return "[PHONE REDACTED]"

        return value

    text = re.sub(
        r"(?<!\w)\+?[\d][\d ()-]{7,}\d",
        mask_phone,
        text,
    )

    return text


def generate_handoff_summary(ticket: SupportTicket) -> str:
    """Create a concise, privacy-masked summary for the receiving team."""

    details = ticket.details

    summary = (
        f"Ticket: {ticket.ticket_id}\n"
        f"Issue: {details.issue or 'Not provided'}\n"
        f"Product: {details.product or 'Not provided'}\n"
        f"Severity: {ticket.severity.value}\n"
        f"Sentiment: {ticket.sentiment.value}\n"
        f"Priority: {ticket.priority.value}\n"
        f"Status: {ticket.status.value}\n"
        f"Assigned team: {ticket.assigned_team or 'Unassigned'}\n"
        f"Evidence: "
        f"{'; '.join(details.evidence) if details.evidence else 'None provided'}"
    )

    return mask_sensitive_data(summary)