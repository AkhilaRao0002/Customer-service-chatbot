
from unittest.mock import patch
from app.auto_rollback import monitor_and_rollback


def test_auto_rollback():
    healthy_metrics = {
        "total_requests": 1,
        "response_time_ms": 500,
        "error_rate": 0.01,
        "confidence": 0.90,
    }

    unhealthy_metrics = {
        "total_requests": 1,
        "response_time_ms": 2500,
        "error_rate": 0.10,
        "confidence": 0.60,
    }

    metrics_sequence = iter([healthy_metrics, unhealthy_metrics])

    with (
        patch("app.auto_rollback.rollback_document") as mock_rollback,
        patch("app.auto_rollback.time.sleep"),
    ):
        mock_rollback.return_value = {
            "status": "rolled_back",
            "message": "Previous version restored.",
        }

        result = monitor_and_rollback(
            filename="faq.txt",
            previous_version="data/versions/faq_previous.txt",
            get_health_metrics=lambda: next(metrics_sequence),
            monitoring_duration_seconds=300,
            check_interval_seconds=30,
        )

        assert result["status"] == "rolled_back"
        mock_rollback.assert_called_once_with(
            "faq.txt",
            "faq_previous.txt",
        )
