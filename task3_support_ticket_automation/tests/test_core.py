from app.models import (
    Priority,
    SLAStatus,
    SupportTicket,
    TicketDetails,
    TicketStatus,
)
from app.duplicates import find_duplicate
from app.privacy import mask_sensitive_data
from app.sla import update_sla_status
from datetime import datetime, timedelta, timezone
from app.routing import SupportAgent
from app.extraction import (
    extract_ticket_details,
    find_missing_fields,
    generate_follow_up_questions,
    detect_severity,
)
from app.models import Sentiment, Severity
from app.priority import calculate_priority
def make_ticket(ticket_id="TKT-001", issue="Order not delivered"):
    return SupportTicket(
        ticket_id=ticket_id,
        conversation_id=ticket_id,
        details=TicketDetails(
            order_id="ORD12345",
            issue=issue,
            contact_email="customer@example.com",
        ),
    )
from app.llm_extraction import extract_with_llm


def test_sensitive_data_is_masked():
    result = mask_sensitive_data(
        "Email customer@example.com, "
        "phone +1 415 555 2671, "
        "Password: secret123"
    )

    assert "customer@example.com" not in result
    assert "415 555 2671" not in result
    assert "secret123" not in result
    assert "[EMAIL REDACTED]" in result
    assert "[PHONE REDACTED]" in result

    # Regression test: a password label separated by a space.
    labelled_secret = mask_sensitive_data(
        "Evidence: password SecretPass123"
    )
    assert "SecretPass123" not in labelled_secret
    assert "[REDACTED]" in labelled_secret



def test_sla_breach_escalates_ticket():
    now = datetime.now(timezone.utc)

    ticket = make_ticket()
    ticket.priority = Priority.HIGH
    ticket.created_at = now - timedelta(days=5)
    ticket.sla_deadline = now - timedelta(days=1)

    result = update_sla_status(ticket, now)

    assert result["status"] == SLAStatus.BREACHED.value
    assert ticket.priority == Priority.CRITICAL
    assert ticket.escalation_level >= 1


def test_duplicate_ticket_is_detected():
    existing = make_ticket("TKT-001")
    new_ticket = make_ticket("TKT-002")

    duplicate = find_duplicate(new_ticket, {"TKT-001": existing})

    assert duplicate is not None
    assert duplicate.ticket_id == "TKT-001"


def test_resolved_ticket_is_not_escalated():
    now = datetime.now(timezone.utc)

    ticket = make_ticket()
    ticket.status = TicketStatus.RESOLVED
    ticket.sla_status = SLAStatus.ON_TRACK
    ticket.sla_deadline = now - timedelta(days=1)

    result = update_sla_status(ticket, now)

    assert result["escalated"] is False
    assert ticket.priority != Priority.CRITICAL


from datetime import datetime, time

import app.routing as routing
from app.routing import SupportTeam


def test_unavailable_teams_leave_ticket_unassigned(monkeypatch):
    teams = {
        "orders": SupportTeam(
            name="Orders Team",
            skills={"delivery", "order"},
            available=False,
        ),
        "general": SupportTeam(
            name="General Support",
            skills={"general"},
            available=False,
        ),
    }
    monkeypatch.setattr(routing, "TEAMS", teams)

    ticket = make_ticket()
    routing.route_ticket(ticket, now=datetime(2026, 10, 26, 10, 0))

    assert ticket.assigned_team is None


def test_unavailable_specialist_falls_back_to_general(monkeypatch):
    teams = {
        "orders": SupportTeam(
            name="Orders Team",
            skills={"delivery", "order"},
            available=False,
        ),
        "general": SupportTeam(
            name="General Support",
            skills={"general"},
            available=True,
        ),
    }
    monkeypatch.setattr(routing, "TEAMS", teams)

    ticket = make_ticket()
    routing.route_ticket(ticket, now=datetime(2026, 10, 26, 10, 0))

    assert ticket.assigned_team == "General Support"


def test_after_hours_ticket_is_not_assigned(monkeypatch):
    teams = {
        "orders": SupportTeam(
            name="Orders Team",
            skills={"delivery", "order"},
            available=True,
            business_start=time(9, 0),
            business_end=time(18, 0),
        ),
        "general": SupportTeam(
            name="General Support",
            skills={"general"},
            available=True,
            business_start=time(9, 0),
            business_end=time(18, 0),
        ),
    }
    monkeypatch.setattr(routing, "TEAMS", teams)

    ticket = make_ticket()
    # Monday at 8 PM, outside the configured 9 AM–6 PM window.
    routing.route_ticket(ticket, now=datetime(2026, 10, 26, 20, 0))

    assert ticket.assigned_team is None


from datetime import date
import app.sla as sla


def test_sla_deadline_skips_weekend():
    # Friday, 23 October 2026, at 5 PM UTC.
    start = datetime(2026, 10, 23, 17, 0, tzinfo=timezone.utc)

    deadline = sla.add_business_minutes(start, 120)

    # One hour on Friday, then one hour on Monday.
    assert deadline == datetime(
        2026, 10, 26, 10, 0, tzinfo=timezone.utc
    )


def test_sla_deadline_skips_configured_holiday(monkeypatch):
    # Monday, 26 October 2026 is configured as a holiday for this test.
    monkeypatch.setattr(sla, "HOLIDAYS", {date(2026, 10, 26)})

    start = datetime(2026, 10, 23, 17, 0, tzinfo=timezone.utc)
    deadline = sla.add_business_minutes(start, 120)

    # Friday's remaining hour, then Tuesday's first business hour.
    assert deadline == datetime(
        2026, 10, 27, 10, 0, tzinfo=timezone.utc
    )


def test_runtime_sla_rule_change_affects_new_deadlines(monkeypatch):
    monkeypatch.setitem(sla.SLA_RULES, Priority.HIGH, 240)

    start = datetime(2026, 10, 26, 9, 0, tzinfo=timezone.utc)

    original_deadline = sla.calculate_sla_deadline(
        Priority.HIGH, start
    )

    sla.set_sla_rule(Priority.HIGH, 30)

    updated_deadline = sla.calculate_sla_deadline(
        Priority.HIGH, start
    )

    assert original_deadline == datetime(
        2026, 10, 26, 13, 0, tzinfo=timezone.utc
    )
    assert updated_deadline == datetime(
        2026, 10, 26, 9, 30, tzinfo=timezone.utc
    )


from app.duplicates import find_related_tickets


def test_related_issues_are_grouped():
    existing = make_ticket(
        ticket_id="TKT-RELATED",
        issue="Order not delivered",
    )
    new_ticket = make_ticket(
        ticket_id="TKT-NEW",
        issue="Order delayed and not delivered",
    )

    related_ids = find_related_tickets(
        new_ticket,
        {"TKT-RELATED": existing},
    )

    assert "TKT-RELATED" in related_ids


def test_unrelated_issues_are_not_grouped():
    existing = make_ticket(
        ticket_id="TKT-EXISTING",
        issue="Order not delivered",
    )
    new_ticket = make_ticket(
        ticket_id="TKT-UNRELATED",
        issue="Laptop overheats and shuts down",
    )

    related_ids = find_related_tickets(
        new_ticket,
        {"TKT-EXISTING": existing},
    )

    assert "TKT-EXISTING" not in related_ids


def test_sla_warning_is_triggered_at_75_percent():
    now = datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc)
    ticket = make_ticket()
    ticket.priority = Priority.HIGH
    ticket.created_at = datetime(
        2026, 10, 26, 9, 0, tzinfo=timezone.utc
    )
    ticket.sla_deadline = datetime(
        2026, 10, 26, 13, 0, tzinfo=timezone.utc
    )

    result = update_sla_status(ticket, now)

    assert result["status"] == SLAStatus.WARNING.value
    assert ticket.sla_warning_sent is True


def test_runtime_sla_rule_change_updates_existing_ticket():
    original_rule = sla.SLA_RULES[Priority.HIGH]

    try:
        sla.set_sla_rule(Priority.HIGH, 240)

        ticket = make_ticket()
        ticket.priority = Priority.HIGH
        ticket.created_at = datetime(
            2026, 10, 26, 9, 0, tzinfo=timezone.utc
        )
        ticket.sla_deadline = sla.calculate_sla_deadline(
            Priority.HIGH, ticket.created_at
        )

        old_deadline = ticket.sla_deadline

        sla.set_sla_rule(Priority.HIGH, 30)

        update_sla_status(
            ticket,
            datetime(2026, 10, 26, 9, 5, tzinfo=timezone.utc),
        )

        expected_deadline = datetime(
            2026, 10, 26, 9, 30, tzinfo=timezone.utc
        )

        assert old_deadline != expected_deadline
        assert ticket.sla_deadline == expected_deadline

    finally:
        sla.set_sla_rule(Priority.HIGH, original_rule)


from app.extraction import (
    extract_ticket_details,
    find_missing_fields,
    generate_follow_up_questions,
)


def test_missing_mandatory_information_is_detected():
    details = extract_ticket_details(
        "Hello, I need help with my order."
    )

    missing = find_missing_fields(details)
    questions = generate_follow_up_questions(missing)

    assert "issue_description" in missing
    assert "contact_information" in missing
    assert "order_id" not in missing
    assert len(questions) == 2


def test_order_issue_requests_missing_order_id():
    details = extract_ticket_details(
        "My order has not been delivered. "
        "Please contact me at customer@example.com."
    )

    missing = find_missing_fields(details)
    questions = generate_follow_up_questions(missing)

    assert details.issue == "Order not delivered"
    assert "order_id" in missing
    assert any("order ID" in question for question in questions)

from fastapi.testclient import TestClient
from app.main import app, TICKETS


def test_api_returns_follow_up_questions_for_incomplete_ticket(monkeypatch):
    TICKETS.clear()
    client = TestClient(app)

    # Use rule-based extraction instead of calling the real Ollama model.
    monkeypatch.setattr(
        "app.main.extract_with_llm",
        lambda message: extract_ticket_details(message),
    )

    response = client.post(
        "/tickets",
        json={
            "conversation_id": "missing-info-test",
            "message": "Hello, I need help with my order.",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["follow_up_questions"]
    assert "issue_description" in body["ticket"]["missing_fields"]
    assert "contact_information" in body["ticket"]["missing_fields"]


def test_incomplete_ticket_waits_for_customer(monkeypatch):
    TICKETS.clear()
    client = TestClient(app)

    # Make extraction deterministic; do not call the real LLM.
    monkeypatch.setattr(
        "app.main.extract_with_llm",
        lambda message: extract_ticket_details(message),
    )

    response = client.post(
        "/tickets",
        json={
            "conversation_id": "incomplete-ticket-test",
            "message": "Hello, I need help with my order.",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["ticket"]["status"] == "waiting_for_customer"
    assert body["ticket"]["missing_fields"]
    assert body["routing"]["status"] == "waiting_for_customer"
    assert body["routing"]["team"] is None



def test_ticket_routes_to_team_with_lowest_workload(monkeypatch):
    teams = {
        "orders": SupportTeam(
            name="Orders Team",
            skills={"delivery", "order"},
            available=True,
            current_workload=5,
        ),
        "order_backup": SupportTeam(
            name="Order Backup Team",
            skills={"delivery", "order"},
            available=True,
            current_workload=1,
        ),
    }

    monkeypatch.setattr(routing, "TEAMS", teams)

    ticket = make_ticket()
    routing.route_ticket(
        ticket,
        now=datetime(2026, 10, 26, 10, 0),
    )

    assert ticket.assigned_team == "Order Backup Team"
    assert teams["order_backup"].current_workload == 2
    assert ticket.ticket_id in teams["order_backup"].assigned_ticket_ids
def test_delivery_ticket_routes_to_orders_team(monkeypatch):
    teams = {
        "orders": SupportTeam(
            name="Orders Team",
            skills={"delivery", "order", "return", "cancellation"},
            available=True,
        ),
        "general": SupportTeam(
            name="General Support",
            skills={"general", "customer_service"},
            available=True,
        ),
    }
    monkeypatch.setattr(routing, "TEAMS", teams)

    ticket = make_ticket()
    routing.route_ticket(
        ticket,
        now=datetime(2026, 10, 26, 10, 0),
    )

    assert ticket.assigned_team == "Orders Team"



def test_ticket_routes_to_least_loaded_agent(monkeypatch):
    team = SupportTeam(
        name="Orders Team",
        skills={"delivery", "order"},
        agents=[
            SupportAgent(
                name="Agent A",
                skills={"delivery", "order"},
                current_workload=3,
            ),
            SupportAgent(
                name="Agent B",
                skills={"delivery", "order"},
                current_workload=1,
            ),
        ],
    )
    monkeypatch.setattr(routing, "TEAMS", {"orders": team})

    ticket = make_ticket()
    result = routing.route_ticket(
        ticket,
        now=datetime(2026, 10, 26, 10, 0),
    )

    assert result["status"] == "assigned"
    assert ticket.assigned_team == "Orders Team"
    assert ticket.assigned_agent == "Agent B"
    assert team.agents[1].current_workload == 2


def test_unavailable_agents_leave_specialist_unassigned(monkeypatch):
    team = SupportTeam(
        name="Orders Team",
        skills={"delivery", "order"},
        agents=[
            SupportAgent(
                name="Agent A",
                skills={"delivery", "order"},
                available=False,
            ),
        ],
    )
    general = SupportTeam(
        name="General Support",
        skills={"general", "customer_service"},
        available=False,
    )
    monkeypatch.setattr(
        routing,
        "TEAMS",
        {"orders": team, "general": general},
    )

    ticket = make_ticket()
    result = routing.route_ticket(
        ticket,
        now=datetime(2026, 10, 26, 10, 0),
    )

    assert result["status"] == "unassigned"
    assert ticket.assigned_team is None
    assert ticket.assigned_agent is None

def test_payment_not_showing_in_account_is_high_severity():
    message = (
        "I paid for the course, but it isn't showing "
        "in my account."
    )

    severity = detect_severity(message)

    assert severity == Severity.HIGH


def test_high_severity_payment_issue_gets_medium_priority():
    message = (
        "I paid for the course, but it isn't showing "
        "in my account."
    )

    severity = detect_severity(message)

    priority = calculate_priority(
        severity=severity,
        sentiment=Sentiment.NEUTRAL,
        waiting_minutes=0,
        customer_impact=3,
    )

    assert priority == Priority.MEDIUM

def test_llm_extraction_preserves_detailed_issue_summary(monkeypatch):
    def unavailable_ollama(**kwargs):
        raise RuntimeError("Ollama unavailable for test")

    monkeypatch.setattr(
        "app.llm_extraction.ollama.Client",
        unavailable_ollama,
    )

    message = (
        "Issue type: billing\n"
        "Issue summary: I cannot download my invoice from the billing page.\n"
        "Customer message: I cannot download my invoice from the billing page.\n"
        "Reason for ticket creation: Customer requested support."
    )

    details = extract_with_llm(message)
    missing = find_missing_fields(details)

    assert details.issue == (
        "I cannot download my invoice from the billing page."
    )
    assert "issue_description" not in missing


def test_llm_extraction_keeps_vague_issue_incomplete(monkeypatch):
    def unavailable_ollama(**kwargs):
        raise RuntimeError("Ollama unavailable for test")

    monkeypatch.setattr(
        "app.llm_extraction.ollama.Client",
        unavailable_ollama,
    )

    message = (
        "Issue type: general\n"
        "Issue summary: I need help with my order.\n"
        "Customer message: I need help with my order.\n"
        "Reason for ticket creation: Customer requested support."
    )

    details = extract_with_llm(message)
    missing = find_missing_fields(details)

    assert details.issue is None
    assert "issue_description" in missing


def test_duplicate_api_returns_existing_ticket_without_creating_another(
    monkeypatch,
):
    TICKETS.clear()

    existing = make_ticket("TKT-EXISTING")
    TICKETS[existing.ticket_id] = existing

    client = TestClient(app)

    monkeypatch.setattr(
        "app.main.extract_with_llm",
        lambda message: TicketDetails(
            order_id="ORD12345",
            issue="Order not delivered",
            contact_email="customer@example.com",
        ),
    )

    response = client.post(
        "/tickets",
        json={
            "conversation_id": "duplicate-test",
            "message": "My order has not been delivered. Please help.",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["duplicate"] is True
    assert body["ticket"]["ticket_id"] == "TKT-EXISTING"
    assert body["duplicate_ticket_id"] == "TKT-EXISTING"
    assert body["follow_up_questions"] == []
    assert len(TICKETS) == 1