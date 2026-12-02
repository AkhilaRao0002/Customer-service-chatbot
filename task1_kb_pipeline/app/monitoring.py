
import time
from collections import Counter


_metrics = Counter()
_total_latency_ms = 0.0


def record_request(
    latency_ms: float,
    success: bool,
    confidence: float,
    escalated: bool = False
) -> None:
    global _total_latency_ms

    _metrics["total_requests"] += 1
    _total_latency_ms += latency_ms

    if not success:
        _metrics["failed_requests"] += 1

    if escalated:
        _metrics["escalations"] += 1

    _metrics["confidence_samples"] += 1
    _metrics["confidence_sum"] += confidence


def get_metrics() -> dict:
    total = _metrics["total_requests"]
    samples = _metrics["confidence_samples"]

    return {
        "total_requests": total,
        "failed_requests": _metrics["failed_requests"],
        "failure_rate": (
            _metrics["failed_requests"] / total if total else 0.0
        ),
        "average_latency_ms": (
            _total_latency_ms / total if total else 0.0
        ),
        "average_confidence": (
            _metrics["confidence_sum"] / samples if samples else 0.0
        ),
        "escalations": _metrics["escalations"],
    }



def get_current_health_metrics() -> dict:
    metrics = get_metrics()

    return {
        "total_requests": metrics["total_requests"],
        "response_time_ms": metrics["average_latency_ms"],
        "error_rate": metrics["failure_rate"],
        "confidence": metrics["average_confidence"]
    }
