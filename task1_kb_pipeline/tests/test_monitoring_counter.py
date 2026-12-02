from app.monitoring import record_request, get_metrics


def test_monitoring_counter_increases():
    before = get_metrics()["total_requests"]

    record_request(
        latency_ms=100,
        success=True,
        confidence=0.9,
        escalated=False,
    )

    after = get_metrics()["total_requests"]

    assert after == before + 1, "Request counter did not increase"