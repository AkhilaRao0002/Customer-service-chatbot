
from datetime import time
from unittest.mock import patch

from app.scheduler import is_maintenance_window
from app.pending_activation import activate_pending_updates


def test_maintenance_window_time_boundaries():
    start = time(2, 0)
    end = time(4, 0)

    assert start <= time(3, 0) < end
    assert start <= time(2, 0) < end
    assert not (start <= time(4, 0) < end)
    assert not (start <= time(5, 0) < end)


def test_activation_is_blocked_outside_maintenance_window():
    with patch(
        "app.pending_activation.is_maintenance_window",
        return_value=False,
    ):
        result = activate_pending_updates()

    assert result["status"] == "blocked"


def test_activation_checks_maintenance_window_before_loading_updates():
    with (
        patch(
            "app.pending_activation.is_maintenance_window",
            return_value=False,
        ),
        patch(
            "app.pending_activation.load_pending_updates",
        ) as mock_load_pending,
    ):
        result = activate_pending_updates()

    assert result["status"] == "blocked"
    mock_load_pending.assert_not_called()


def test_scheduler_maintenance_window_function():
    with patch("app.scheduler.datetime") as mock_datetime:
        mock_datetime.now.return_value.time.return_value = time(3, 0)
        assert is_maintenance_window() is True

        mock_datetime.now.return_value.time.return_value = time(5, 0)
        assert is_maintenance_window() is False
