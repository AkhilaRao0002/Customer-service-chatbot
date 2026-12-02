import re
from uuid import uuid4
from app.routing import route_ticket, release_ticket
from fastapi import FastAPI
import asyncio
from app.models import (
    ConversationInput,
    SupportTicket,
    TicketDetails,
    TicketStatus,
    SLAStatus,
)
from app.extraction import (
    detect_sentiment,
    detect_severity,
    find_missing_fields,
    generate_follow_up_questions,
)
from app.llm_extraction import extract_with_llm
from app.priority import calculate_priority
from app.duplicates import find_duplicate, find_related_tickets
from app.sla import calculate_sla_deadline, update_sla_status
from pydantic import BaseModel, Field
from app.models import Priority
from app.sla import set_sla_rule
from app.privacy import generate_handoff_summary, redact_credentials

app = FastAPI(
    title="Support Ticket Automation",
    description="Automatically extract, prioritize, and manage customer support tickets.",
    version="1.0.0",
)

# Temporary in-memory ticket storage.
# Tickets will be lost when the application restarts.
TICKETS: dict[str, SupportTicket] = {}


@app.get("/")
def home():
    return {
        "message": "Support Ticket Automation API is running."
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/tickets")
def create_ticket(conversation: ConversationInput):
    # Step 1: Extract information from the customer's message.
    safe_message = redact_credentials(conversation.message)
    extracted = extract_with_llm(safe_message)


    # Step 2: Prefer structured information supplied by the caller.
    # Identify credential values from the original message.
    credential_pattern = (
        r"(?i)\b(password|passcode|secret)\b"
        r"(?:\s+is\s+|\s*[:=]\s*|\s+)(\S+)"
    )
    credential_values = {
        match.group(2).strip(".,;!?\"'")
        for match in re.finditer(credential_pattern, conversation.message)
    }

    # Remove evidence that contains a credential or its exact value.
    supplied_evidence = conversation.evidence or extracted.evidence
    safe_evidence = [
        item
        for item in supplied_evidence
        if item
        and not re.search(credential_pattern, item)
        and not any(
            value and value.casefold() in item.casefold()
            for value in credential_values
        )
    ]

    details = TicketDetails(
        customer_name=conversation.customer_name or extracted.customer_name,
        order_id=conversation.order_id or extracted.order_id,
        product=conversation.product or extracted.product,
        issue=extracted.issue,
        evidence=safe_evidence,
        contact_email=conversation.contact_email or extracted.contact_email,
        contact_phone=conversation.contact_phone or extracted.contact_phone,
    )


    # Step 3: Find mandatory information that is missing.
    missing_fields = find_missing_fields(details)
    follow_up_questions = generate_follow_up_questions(missing_fields)


    # Step 4: Analyze severity and customer sentiment.
    severity = detect_severity(conversation.message)

    if conversation.sentiment is not None:
        sentiment = conversation.sentiment
    else:
        sentiment = detect_sentiment(conversation.message)

    # Step 5: Calculate ticket priority.
    priority = calculate_priority(
        severity=severity,
        sentiment=sentiment,
        waiting_minutes=conversation.waiting_minutes,
        customer_impact=conversation.customer_impact,
    )

    # Incorporate Task 5 risk and escalation analysis.
    if conversation.is_high_risk:
        priority = Priority.CRITICAL
    elif conversation.escalation_required or conversation.urgency_detected:
        if priority in {Priority.LOW, Priority.MEDIUM}:
            priority = Priority.HIGH


    # Step 6: Create the structured ticket.
    ticket_id = f"TKT-{uuid4().hex[:8].upper()}"

    ticket = SupportTicket(
        ticket_id=ticket_id,
        conversation_id=conversation.conversation_id,
        details=details,
        severity=severity,
        sentiment=sentiment,
        priority=priority,
        status=TicketStatus.OPEN,
        missing_fields=missing_fields,
        sla_status=SLAStatus.ON_TRACK,
    )

    # Calculate the SLA deadline using the ticket's priority.
    ticket.sla_deadline = calculate_sla_deadline(
        ticket.priority,
        ticket.created_at,
    )

    # Step 7: Check whether this request is a duplicate.
    duplicate = find_duplicate(ticket, TICKETS)

    if duplicate:
        return {
            "ticket": duplicate.model_dump(mode="json"),
            "duplicate": True,
            "duplicate_ticket_id": duplicate.ticket_id,
            "follow_up_questions": [],
            "message": (
                "This issue is already being tracked under an existing "
                "support ticket. No duplicate ticket was created."
            ),
        }

    # Step 8: Link related tickets without merging them.
    ticket.related_ticket_ids = find_related_tickets(ticket, TICKETS)

    # Step 9: Route only when mandatory information is complete.
    if missing_fields:
        ticket.status = TicketStatus.WAITING_FOR_CUSTOMER
        routing_result = {
            "status": "waiting_for_customer",
            "team": None,
            "reason": "Mandatory information is missing.",
        }
    else:
        routing_result = route_ticket(ticket)
        if routing_result["status"] == "assigned":
            ticket.status = TicketStatus.ASSIGNED

    # Step 10: Store the ticket temporarily.
    TICKETS[ticket_id] = ticket

    return {
        "ticket": ticket.model_dump(mode="json"),
        "duplicate": False,
        "follow_up_questions": follow_up_questions,
        "routing": routing_result,
    }

class TicketContactUpdate(BaseModel):
    contact_email: str | None = None
    contact_phone: str | None = None


@app.put("/tickets/{ticket_id}/contact")
def update_ticket_contact(
    ticket_id: str,
    update: TicketContactUpdate,
):
    from fastapi import HTTPException

    ticket = TICKETS.get(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    if update.contact_email:
        ticket.details.contact_email = update.contact_email

    if update.contact_phone:
        ticket.details.contact_phone = update.contact_phone

    missing_fields = find_missing_fields(ticket.details)
    ticket.missing_fields = missing_fields

    if not missing_fields:
        routing_result = route_ticket(ticket)

        if routing_result["status"] == "assigned":
            ticket.status = TicketStatus.ASSIGNED
    else:
        ticket.status = TicketStatus.WAITING_FOR_CUSTOMER
        routing_result = {
            "status": "waiting_for_customer",
            "team": None,
            "reason": "Mandatory information is still missing.",
        }

    return {
        "ticket": ticket.model_dump(mode="json"),
        "routing": routing_result,
        "follow_up_questions": generate_follow_up_questions(
            missing_fields
        ),
    }

class TicketNoteUpdate(BaseModel):
    message: str = Field(min_length=1)


@app.post("/tickets/{ticket_id}/notes")
def add_ticket_note(ticket_id: str, update: TicketNoteUpdate):
    from fastapi import HTTPException

    ticket = TICKETS.get(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    safe_note = redact_credentials(update.message.strip())

    if not safe_note:
        raise HTTPException(
            status_code=400,
            detail="Follow-up message cannot be empty.",
        )

    ticket.conversation_notes.append(safe_note)

    return {
        "updated": True,
        "ticket": ticket.model_dump(mode="json"),
    }

@app.get("/tickets/{ticket_id}/sla")
def get_ticket_sla(ticket_id: str):
    ticket = TICKETS.get(ticket_id)

    if ticket is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Ticket not found")

    sla_result = update_sla_status(ticket)

    return {
        "ticket_id": ticket.ticket_id,
        "priority": ticket.priority.value,
        "sla_deadline": ticket.sla_deadline.isoformat()
        if ticket.sla_deadline else None,
        "sla": sla_result,
    }

class SLARuleUpdate(BaseModel):
    priority: Priority
    minutes: int = Field(gt=0)


@app.put("/sla/rules")
def change_sla_rule(update: SLARuleUpdate):
    set_sla_rule(update.priority, update.minutes)

    return {
        "message": "SLA rule updated successfully",
        "priority": update.priority.value,
        "target_business_minutes": update.minutes,
    }


async def automatic_sla_monitor():
    """Check every open ticket for SLA warnings and breaches."""
    while True:
        for ticket in list(TICKETS.values()):
            if ticket.status.value in {"resolved", "closed"}:
                release_ticket(ticket)
                continue

            update_sla_status(ticket)

        await asyncio.sleep(60)


@app.on_event("startup")
async def start_sla_monitor():
    app.state.sla_monitor_task = asyncio.create_task(
        automatic_sla_monitor()
    )


@app.on_event("shutdown")
async def stop_sla_monitor():
    task = getattr(app.state, "sla_monitor_task", None)

    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
@app.get("/tickets/{ticket_id}/handoff")
def get_ticket_handoff(ticket_id: str):
    from fastapi import HTTPException

    ticket = TICKETS.get(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    summary = generate_handoff_summary(ticket)
    ticket.handoff_summary = summary

    return {
        "ticket_id": ticket.ticket_id,
        "handoff_summary": summary,
        "privacy_masking": True,
    }