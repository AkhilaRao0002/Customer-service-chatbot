
import re
from difflib import SequenceMatcher

from app.models import SupportTicket


def normalize_text(value: str | None) -> str:
    """Normalize text for comparison."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", value.lower())).strip()


def find_duplicate(
    new_ticket: SupportTicket,
    existing_tickets: dict[str, SupportTicket],
    similarity_threshold: float = 0.85,
) -> SupportTicket | None:
    """
    Find an existing ticket representing the same request.

    Strong match: same order ID and same issue.
    Otherwise: same normalized issue and customer contact,
    with a high text similarity score.
    """
    new_issue = normalize_text(new_ticket.details.issue)
    new_order = normalize_text(new_ticket.details.order_id)
    new_email = normalize_text(new_ticket.details.contact_email)
    new_phone = normalize_text(new_ticket.details.contact_phone)

    for existing in existing_tickets.values():
        if existing.ticket_id == new_ticket.ticket_id:
            continue

        # Resolved or closed tickets should not block a new request.
        if existing.status.value in {"resolved", "closed"}:
            continue

        old_issue = normalize_text(existing.details.issue)
        old_order = normalize_text(existing.details.order_id)
        old_email = normalize_text(existing.details.contact_email)
        old_phone = normalize_text(existing.details.contact_phone)

        if not new_issue or not old_issue:
            continue

        same_order = bool(new_order and old_order and new_order == old_order)
        same_contact = bool(
            (new_email and old_email and new_email == old_email)
            or (new_phone and old_phone and new_phone == old_phone)
        )

        similarity = SequenceMatcher(None, new_issue, old_issue).ratio()
        same_issue = new_issue == old_issue or similarity >= similarity_threshold

        # Same order and same issue is a strong duplicate signal.
        if same_order and same_issue:
            return existing

        # Without an order ID, require matching contact and issue.
        if not new_order and not old_order and same_contact and same_issue:
            return existing

    return None


def find_related_tickets(
    new_ticket: SupportTicket,
    existing_tickets: dict[str, SupportTicket],
    similarity_threshold: float = 0.55,
) -> list[str]:
    """
    Find tickets with similar issues that are not exact duplicates.

    Related tickets can be linked for investigation while remaining
    separate tickets.
    """
    new_issue = normalize_text(new_ticket.details.issue)
    if not new_issue:
        return []

    related_ids = []

    for existing in existing_tickets.values():
        if existing.ticket_id == new_ticket.ticket_id:
            continue

        old_issue = normalize_text(existing.details.issue)
        if not old_issue:
            continue

        similarity = SequenceMatcher(None, new_issue, old_issue).ratio()

        if similarity >= similarity_threshold:
            related_ids.append(existing.ticket_id)

    return related_ids
