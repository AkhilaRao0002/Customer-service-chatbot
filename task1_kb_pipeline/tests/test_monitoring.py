
import pytest

from app.monitoring import (
    record_request,
    get_metrics,
    _metrics,
)
import app.monitoring as monitoring


@pytest.fixture(autouse=True)
def reset_metrics():
    """Keep monitoring tests independent of previous requests."""
    _metrics.clear()
    monitoring._total_latency_ms = 0.0

    yield

    _metrics.clear()
    monitoring._total_latency_ms = 0.0


def test_monitoring_metrics():
    # Record three sample requests
    record_request(
        latency_ms=500,
        success=True,
        confidence=0.95,
    )

    record_request(
        latency_ms=1500,
        success=False,
        confidence=0.60,
        escalated=True,
    )

    record_request(
        latency_ms=1000,
        success=True,
        confidence=0.85,
    )

    metrics = get_metrics()

    assert metrics["total_requests"] == 3
    assert metrics["failed_requests"] == 1
    assert abs(metrics["failure_rate"] - (1 / 3)) < 0.001
    assert metrics["average_latency_ms"] == 1000
    assert abs(metrics["average_confidence"] - 0.8) < 0.001
    assert metrics["escalations"] == 1
