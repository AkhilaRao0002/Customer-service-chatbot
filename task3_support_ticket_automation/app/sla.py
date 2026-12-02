
from datetime import date, datetime, time, timedelta

from app.models import Priority, SLAStatus, SupportTicket


# Initial response-time targets, in business minutes.
SLA_RULES: dict[Priority, int] = {
    Priority.CRITICAL: 60,
    Priority.HIGH: 240,
    Priority.MEDIUM: 480,
    Priority.LOW: 1440,
}

BUSINESS_START = time(9, 0)
BUSINESS_END = time(18, 0)

# Add holiday dates here, using YYYY-MM-DD.
HOLIDAYS: set[date] = set()

# Remember the SLA target last applied to each ticket.
# This lets runtime rule changes update existing deadlines.
_APPLIED_SLA_TARGETS: dict[str, int] = {}


def set_sla_rule(priority: Priority, minutes: int) -> None:
    """Change an SLA target at runtime."""
    if minutes <= 0:
        raise ValueError("SLA minutes must be greater than zero.")
    SLA_RULES[priority] = minutes


def is_business_time(moment: datetime) -> bool:
    """Return True during weekday business hours, excluding holidays."""
    if moment.weekday() >= 5 or moment.date() in HOLIDAYS:
        return False

    current_time = moment.time().replace(tzinfo=None)
    return BUSINESS_START <= current_time < BUSINESS_END


def next_business_start(moment: datetime) -> datetime:
    """Find the next weekday business opening time."""
    candidate = moment.replace(
        hour=BUSINESS_START.hour,
        minute=BUSINESS_START.minute,
        second=0,
        microsecond=0,
    )

    if moment.time().replace(tzinfo=None) >= BUSINESS_END:
        candidate += timedelta(days=1)

    while candidate.weekday() >= 5 or candidate.date() in HOLIDAYS:
        candidate += timedelta(days=1)

    return candidate


def add_business_minutes(start: datetime, minutes: int) -> datetime:
    """Add business minutes while skipping nights, weekends, and holidays."""
    current = start
    remaining = minutes

    while remaining > 0:
        if not is_business_time(current):
            current = next_business_start(current)

        end_of_business = current.replace(
            hour=BUSINESS_END.hour,
            minute=BUSINESS_END.minute,
            second=0,
            microsecond=0,
        )

        available = int(
            (end_of_business - current).total_seconds() // 60
        )

        if available <= 0:
            current = next_business_start(
                current + timedelta(seconds=1)
            )
            continue

        consumed = min(remaining, available)
        current += timedelta(minutes=consumed)
        remaining -= consumed

    return current


def calculate_sla_deadline(
    priority: Priority,
    created_at: datetime,
) -> datetime:
    """Calculate a deadline using the configured business-minute target."""
    return add_business_minutes(created_at, SLA_RULES[priority])


def update_sla_status(ticket: SupportTicket, now=None):
    """Update deadlines, warn at 75%, and escalate breached tickets."""
    now = now or datetime.now(ticket.created_at.tzinfo)

    current_target = SLA_RULES[ticket.priority]
    previous_target = _APPLIED_SLA_TARGETS.get(ticket.ticket_id)

    # Set the initial deadline, or recalculate it when its target changes.
    if (
        ticket.sla_deadline is None
        or previous_target != current_target
    ):
        ticket.sla_deadline = calculate_sla_deadline(
            ticket.priority,
            ticket.created_at,
        )
        _APPLIED_SLA_TARGETS[ticket.ticket_id] = current_target

    # Do not escalate a ticket that has already been resolved or closed.
    if ticket.status.value in {"resolved", "closed"}:
        return {
            "status": ticket.sla_status.value,
            "warning": False,
            "escalated": False,
            "deadline": ticket.sla_deadline.isoformat(),
        }

    # SLA has been breached.
    if now >= ticket.sla_deadline:
        ticket.sla_status = SLAStatus.BREACHED
        ticket.priority = Priority.CRITICAL
        ticket.escalation_level = max(ticket.escalation_level, 1)

        return {
            "status": ticket.sla_status.value,
            "warning": False,
            "escalated": True,
            "deadline": ticket.sla_deadline.isoformat(),
            "priority": ticket.priority.value,
            "escalation_level": ticket.escalation_level,
        }

    # Calculate the 75% warning point using the same target as the deadline.
    warning_deadline = add_business_minutes(
        ticket.created_at,
        int(current_target * 0.75),
    )
    warning = now >= warning_deadline

    if warning:
        ticket.sla_status = SLAStatus.WARNING
        ticket.sla_warning_sent = True
    else:
        ticket.sla_status = SLAStatus.ON_TRACK

    return {
        "status": ticket.sla_status.value,
        "warning": warning,
        "escalated": False,
        "deadline": ticket.sla_deadline.isoformat(),
        "priority": ticket.priority.value,
        "escalation_level": ticket.escalation_level,
    }
