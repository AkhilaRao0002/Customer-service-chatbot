from app.extraction import detect_severity
from app.priority import calculate_priority
from app.models import Sentiment, SLAStatus

message = "I paid for the course, but it isn't showing in my account."

severity = detect_severity(message)

priority = calculate_priority(
    severity=severity,
    sentiment=Sentiment.NEUTRAL,
    waiting_minutes=0,
    customer_impact=3,
    sla_status=SLAStatus.ON_TRACK,
)

print("Severity:", severity.value)
print("Priority:", priority.value)
