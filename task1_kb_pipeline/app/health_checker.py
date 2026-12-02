def check_health(
    response_time_ms: float,
    error_rate: float,
    confidence: float
) -> dict:
    healthy = (
        response_time_ms < 2000
        and error_rate < 0.05
        and confidence >= 0.70
    )

    return {
        "healthy": healthy,
        "response_time_ms": response_time_ms,
        "error_rate": error_rate,
        "confidence": confidence
    }