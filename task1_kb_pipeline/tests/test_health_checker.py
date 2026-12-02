from app.health_checker import check_health


def test_health_checker():
    healthy_result = check_health(
        response_time_ms=500,
        error_rate=0.01,
        confidence=0.90,
    )

    unhealthy_result = check_health(
        response_time_ms=3000,
        error_rate=0.10,
        confidence=0.50,
    )

    assert healthy_result["healthy"] is True
    assert unhealthy_result["healthy"] is False