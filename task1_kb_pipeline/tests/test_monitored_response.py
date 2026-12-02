from unittest.mock import patch

from app.api.document import monitored_response


def test_monitored_response_records_metrics():
    with patch("app.api.document.record_request") as record:
        response = monitored_response(
            0.0,
            {"status": "pending", "quality_score": 0.9},
        )

        assert response["status"] == "pending"
        record.assert_called_once()

        kwargs = record.call_args.kwargs
        assert kwargs["success"] is True
        assert kwargs["confidence"] == 0.9