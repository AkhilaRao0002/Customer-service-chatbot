
from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Optional

from app.models import SupportTicket


@dataclass
class SupportAgent:
    name: str
    skills: set[str]
    available: bool = True
    current_workload: int = 0
    business_start: time = time(9, 0)
    business_end: time = time(18, 0)
    assigned_ticket_ids: list[str] = field(default_factory=list)


@dataclass
class SupportTeam:
    name: str
    skills: set[str]
    available: bool = True
    current_workload: int = 0
    business_start: time = time(9, 0)
    business_end: time = time(18, 0)
    assigned_ticket_ids: list[str] = field(default_factory=list)
    agents: list[SupportAgent] = field(default_factory=list)


TEAMS: dict[str, SupportTeam] = {
    "orders": SupportTeam(
        name="Orders Team",
        skills={"delivery", "order", "return", "cancellation"},
        agents=[
            SupportAgent("Orders Agent 1", {"delivery", "order", "return", "cancellation"}),
            SupportAgent("Orders Agent 2", {"delivery", "order", "return", "cancellation"}),
        ],
    ),
    "payments": SupportTeam(
        name="Payments Team",
        skills={"payment", "refund", "billing"},
        agents=[
            SupportAgent("Payments Agent 1", {"payment", "refund", "billing"}),
            SupportAgent("Payments Agent 2", {"payment", "refund", "billing"}),
        ],
    ),
    "technical": SupportTeam(
        name="Technical Support",
        skills={"technical", "device", "product_defect", "account"},
        agents=[
            SupportAgent("Technical Agent 1", {"technical", "device", "product_defect", "account"}),
            SupportAgent("Technical Agent 2", {"technical", "device", "product_defect", "account"}),
        ],
    ),
    "general": SupportTeam(
        name="General Support",
        skills={"general", "customer_service"},
        agents=[
            SupportAgent("General Agent 1", {"general", "customer_service", "delivery", "order", "payment", "refund", "billing", "account", "technical", "device", "product_defect"}),
        ],
    ),
}


def get_ticket_skill(ticket: SupportTicket) -> str:
    """Map a ticket issue to the most relevant support skill."""
    issue = (ticket.details.issue or "").lower()
    product = (ticket.details.product or "").lower()

    if any(word in issue for word in ["payment", "refund", "billing", "charged"]):
        return "payment"

    if any(word in issue for word in ["delivery", "arrived", "order", "return", "cancellation"]):
        return "delivery"

    if any(word in issue for word in ["account", "login", "password"]):
        return "account"

    if any(word in issue for word in ["damaged", "broken", "defective", "not working"]):
        return "product_defect"

    if product in {"laptop", "phone", "mobile phone", "headphones", "tablet", "monitor"}:
        return "device"

    return "general"


def is_business_hours(
    team_or_agent: SupportTeam | SupportAgent,
    now: Optional[datetime] = None,
) -> bool:
    """Check whether a team or agent is within business hours."""
    now = now or datetime.now()
    current_time = now.time().replace(tzinfo=None)
    return team_or_agent.business_start <= current_time < team_or_agent.business_end


def _eligible_agents(team: SupportTeam, skill: str, now: Optional[datetime]):
    """Return agents who can handle this ticket right now."""
    return [
        agent
        for agent in team.agents
        if skill in agent.skills
        and agent.available
        and is_business_hours(agent, now)
    ]


def route_ticket(
    ticket: SupportTicket,
    now: Optional[datetime] = None,
) -> dict:
    """Assign a ticket to an eligible team and, when configured, an agent."""
    if ticket.assigned_team:
        return {
            "status": "already_assigned",
            "team": ticket.assigned_team,
            "reason": "This ticket already has an assigned team.",
        }

    required_skill = get_ticket_skill(ticket)

    eligible_teams = []
    for team in TEAMS.values():
        if not team.available or not is_business_hours(team, now):
            continue

        if required_skill not in team.skills:
            continue

        # If agents are configured, at least one must be eligible.
        # Teams without agent records retain legacy team-only routing.
        if team.agents and not _eligible_agents(team, required_skill, now):
            continue

        eligible_teams.append(team)

    if not eligible_teams:
        general = TEAMS.get("general")
        if (
            general
            and general.available
            and is_business_hours(general, now)
            and (
                not general.agents
                or bool(_eligible_agents(general, required_skill, now))
            )
        ):
            eligible_teams = [general]

    if not eligible_teams:
        return {
            "status": "unassigned",
            "team": None,
            "reason": "No suitable team or agent is currently available during business hours.",
            "required_skill": required_skill,
        }

    selected_team = min(
        eligible_teams,
        key=lambda team: (team.current_workload, team.name),
    )

    selected_agent = None
    if selected_team.agents:
        eligible_agents = _eligible_agents(selected_team, required_skill, now)
        selected_agent = min(
            eligible_agents,
            key=lambda agent: (agent.current_workload, agent.name),
        )
        selected_agent.current_workload += 1
        selected_agent.assigned_ticket_ids.append(ticket.ticket_id)
        ticket.assigned_agent = selected_agent.name

    selected_team.current_workload += 1
    selected_team.assigned_ticket_ids.append(ticket.ticket_id)
    ticket.assigned_team = selected_team.name

    result = {
        "status": "assigned",
        "team": selected_team.name,
        "required_skill": required_skill,
        "workload": selected_team.current_workload,
    }
    if selected_agent:
        result["agent"] = selected_agent.name
        result["agent_workload"] = selected_agent.current_workload

    return result


def release_ticket(ticket: SupportTicket) -> bool:
    """Release a ticket from its team's and agent's workloads."""
    if not ticket.assigned_team:
        return False

    for team in TEAMS.values():
        if team.name != ticket.assigned_team:
            continue

        if ticket.ticket_id not in team.assigned_ticket_ids:
            return False

        team.assigned_ticket_ids.remove(ticket.ticket_id)
        team.current_workload = max(0, team.current_workload - 1)

        if ticket.assigned_agent:
            for agent in team.agents:
                if agent.name == ticket.assigned_agent:
                    if ticket.ticket_id in agent.assigned_ticket_ids:
                        agent.assigned_ticket_ids.remove(ticket.ticket_id)
                        agent.current_workload = max(0, agent.current_workload - 1)
                    break

        ticket.assigned_team = None
        ticket.assigned_agent = None
        return True

    return False
