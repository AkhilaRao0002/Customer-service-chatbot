
from datetime import datetime, timedelta, timezone
from collections import defaultdict


class EscalationEngine:
    """
    Tracks customer issues independently and triggers escalation
    based on high risk, repeated negativity, and unresolved delays.
    """

    def __init__(
        self,
        negative_threshold=3,
        unresolved_minutes=15,
        clock=None,
    ):
        self.negative_threshold = negative_threshold
        self.unresolved_minutes = unresolved_minutes
        self.clock = clock or (lambda: datetime.now(timezone.utc))

        self.conversations = defaultdict(lambda: {
            "conversation_id": None,
            "issue_id": None,
            "negative_count": 0,
            "first_negative_at": None,
            "escalated": False,
            "messages": [],
        })

        self.escalation_records = []

    def _get_summary(self, issue_id, conversation_history=None):
        """Build a summary using messages associated with this issue."""

        messages = []

        if conversation_history:
            for item in conversation_history:
                if isinstance(item, str):
                    messages.append(item)

                elif isinstance(item, dict):
                    content = item.get(
                        "content",
                        item.get("message", "")
                    )
                    if content:
                        messages.append(str(content))

        messages.extend(self.conversations[issue_id]["messages"])

        return " | ".join(messages[-8:])

    def _create_escalation(
        self,
        conversation_id,
        issue_id,
        condition,
        reason,
        summary,
        timestamp,
    ):
        """Create an escalation audit record for one issue."""

        record = {
            "conversation_id": conversation_id,
            "issue_id": issue_id,
            "reason": reason,
            "activated_condition": condition,
            "conversation_summary": summary,
            "escalated_at": timestamp.isoformat(),
        }

        self.escalation_records.append(record)
        self.conversations[issue_id]["escalated"] = True

        return record

    def evaluate(
        self,
        conversation_id,
        message,
        sentiment_result,
        risk_result=None,
        conversation_history=None,
        now=None,
        issue_id=None,
    ):
        """Evaluate a message for escalation within its specific issue."""

        if not conversation_id:
            raise ValueError("Conversation ID is required.")

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if not isinstance(sentiment_result, dict):
            raise ValueError("Valid sentiment result is required.")

        # Backward compatibility: without issue_id, use conversation_id.
        issue_id = issue_id or conversation_id

        timestamp = now or self.clock()

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        state = self.conversations[issue_id]
        state["conversation_id"] = conversation_id
        state["issue_id"] = issue_id

        state["messages"].append(message)

        summary = self._get_summary(
            issue_id,
            conversation_history,
        )

        if state["escalated"]:
            return {
                "escalation_required": False,
                "reason": "Issue already escalated.",
                "record": None,
            }

        # Condition 1: High-risk issues escalate immediately.
        if risk_result and risk_result.get("is_high_risk"):
            categories = risk_result.get("risk_categories", [])

            record = self._create_escalation(
                conversation_id,
                issue_id,
                "high_risk",
                "High-risk issue detected: " + ", ".join(categories),
                summary,
                timestamp,
            )

            return {
                "escalation_required": True,
                "reason": record["reason"],
                "record": record,
            }

        # Condition 2: Track consecutive negative messages for this issue.
        sentiment = sentiment_result.get("sentiment")

        if sentiment == "negative":
            state["negative_count"] += 1

            if state["first_negative_at"] is None:
                state["first_negative_at"] = timestamp

        else:
            state["negative_count"] = 0
            state["first_negative_at"] = None

        if state["negative_count"] >= self.negative_threshold:
            record = self._create_escalation(
                conversation_id,
                issue_id,
                "repeated_negative_messages",
                (
                    f"Customer sent {state['negative_count']} "
                    "consecutive negative messages about this issue."
                ),
                summary,
                timestamp,
            )

            return {
                "escalation_required": True,
                "reason": record["reason"],
                "record": record,
            }

        # Condition 3: Negative issue unresolved for the configured time.
        if state["first_negative_at"] is not None:
            elapsed = timestamp - state["first_negative_at"]

            if elapsed >= timedelta(minutes=self.unresolved_minutes):
                record = self._create_escalation(
                    conversation_id,
                    issue_id,
                    "negative_unresolved_timeout",
                    (
                        "Negative issue remained unresolved "
                        f"for at least {self.unresolved_minutes} minutes."
                    ),
                    summary,
                    timestamp,
                )

                return {
                    "escalation_required": True,
                    "reason": record["reason"],
                    "record": record,
                }

        return {
            "escalation_required": False,
            "reason": "No escalation condition triggered.",
            "record": None,
        }

    def check_timeouts(self, now=None):
        """Check every issue independently for unresolved negative timeouts."""

        timestamp = now or self.clock()

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        escalations = []

        for issue_id, state in self.conversations.items():

            if state["escalated"]:
                continue

            first_negative = state["first_negative_at"]

            if first_negative is None:
                continue

            elapsed = timestamp - first_negative

            if elapsed >= timedelta(minutes=self.unresolved_minutes):
                summary = self._get_summary(issue_id)

                record = self._create_escalation(
                    state["conversation_id"],
                    issue_id,
                    "negative_unresolved_timeout",
                    (
                        "Negative issue remained unresolved "
                        f"for at least {self.unresolved_minutes} minutes."
                    ),
                    summary,
                    timestamp,
                )

                escalations.append(record)

        return escalations
