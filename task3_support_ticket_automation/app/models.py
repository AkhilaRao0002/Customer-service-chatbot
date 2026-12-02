from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Sentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    VERY_NEGATIVE = "very_negative"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(str, Enum):
    OPEN = "open"
    WAITING_FOR_CUSTOMER = "waiting_for_customer"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class SLAStatus(str, Enum):
    ON_TRACK = "on_track"
    WARNING = "warning"
    BREACHED = "breached"
    PAUSED = "paused"


class TicketDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: Optional[str] = None
    order_id: Optional[str] = None
    product: Optional[str] = None
    issue: Optional[str] = None
    evidence: list[str] = Field(default_factory=list)
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class ConversationInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    conversation_id: str = Field(min_length=1)
    message: str = Field(min_length=1)

    customer_name: Optional[str] = None
    order_id: Optional[str] = None
    product: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None

    evidence: list[str] = Field(default_factory=list)

    waiting_minutes: int = Field(default=0, ge=0)
    customer_impact: int = Field(default=1, ge=1, le=5)

    # Task 5 sentiment and escalation information
    sentiment: Optional[Sentiment] = None
    emotion: Optional[str] = None
    urgency_detected: bool = False
    is_high_risk: bool = False
    risk_categories: list[str] = Field(default_factory=list)
    escalation_required: bool = False


class SupportTicket(BaseModel):
    ticket_id: str
    conversation_id: str
    details: TicketDetails

    severity: Severity = Severity.MEDIUM
    sentiment: Sentiment = Sentiment.NEUTRAL
    priority: Priority = Priority.MEDIUM

    status: TicketStatus = TicketStatus.OPEN
    assigned_team: Optional[str] = None
    assigned_agent: Optional[str] = None

    duplicate_of: Optional[str] = None
    related_ticket_ids: list[str] = Field(default_factory=list)

    missing_fields: list[str] = Field(default_factory=list)

    # Follow-up messages belonging to this specific issue.
    # Kept separate from uploaded document evidence.
    conversation_notes: list[str] = Field(default_factory=list)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    sla_deadline: Optional[datetime] = None
    sla_status: SLAStatus = SLAStatus.ON_TRACK
    sla_warning_sent: bool = False
    escalation_level: int = Field(default=0, ge=0)

    handoff_summary: Optional[str] = None