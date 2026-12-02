
from app.models import Priority, Sentiment, Severity, SLAStatus


def calculate_priority(
    severity: Severity,
    sentiment: Sentiment,
    waiting_minutes: int,
    customer_impact: int,
    sla_status: SLAStatus = SLAStatus.ON_TRACK,
) -> Priority:
    """
    Calculate ticket priority using severity, sentiment,
    waiting time, customer impact, and SLA status.
    """

    score = 0

    # 1. Severity: the seriousness of the issue
    severity_scores = {
        Severity.LOW: 1,
        Severity.MEDIUM: 2,
        Severity.HIGH: 4,
        Severity.CRITICAL: 6,
    }
    score += severity_scores[severity]

    # 2. Sentiment: how frustrated the customer sounds
    sentiment_scores = {
        Sentiment.POSITIVE: 0,
        Sentiment.NEUTRAL: 0,
        Sentiment.NEGATIVE: 1,
        Sentiment.VERY_NEGATIVE: 2,
    }
    score += sentiment_scores[sentiment]

    # 3. Waiting time: longer waits increase urgency
    if waiting_minutes >= 1440:
        score += 3
    elif waiting_minutes >= 480:
        score += 2
    elif waiting_minutes >= 120:
        score += 1

    # 4. Customer impact: wider impact increases urgency
    score += customer_impact - 1

    # 5. SLA status: deadlines take precedence
    if sla_status == SLAStatus.BREACHED:
        return Priority.CRITICAL

    if sla_status == SLAStatus.WARNING:
        score += 2

    # Convert the score into a priority level
    if score >= 10:
        return Priority.CRITICAL
    elif score >= 7:
        return Priority.HIGH
    elif score >= 4:
        return Priority.MEDIUM

    return Priority.LOW
