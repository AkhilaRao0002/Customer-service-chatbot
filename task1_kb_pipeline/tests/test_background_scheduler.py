
from unittest.mock import patch
from app.background_scheduler import check_pending_updates


def test_scheduler_starts_monitor_thread():
    fake_result = {
        "status": "success",
        "activated": 1,
        "activated_versions": [
            {
                "filename": "faq.txt",
                "previous_version": "faq_previous.txt"
            }
        ]
    }

    with (
        patch(
            "app.background_scheduler.activate_pending_updates",
            return_value=fake_result
        ),
        patch(
            "app.background_scheduler.threading.Thread"
        ) as mock_thread,
    ):
        check_pending_updates()

        mock_thread.assert_called_once()
        mock_thread.return_value.start.assert_called_once()
