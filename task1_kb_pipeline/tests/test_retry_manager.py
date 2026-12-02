
from unittest.mock import patch

from app.retry_manager import run_with_retries, RETRY_DELAYS


def test_operation_succeeds_immediately():
    with patch("app.retry_manager.time.sleep") as mock_sleep:
        result = run_with_retries(lambda: "success")

    assert result == "success"
    mock_sleep.assert_not_called()


def test_operation_succeeds_after_retries():
    attempts = {"count": 0}

    def eventually_succeeds():
        attempts["count"] += 1

        if attempts["count"] < 3:
            raise RuntimeError("Temporary failure")

        return "success"

    with patch("app.retry_manager.time.sleep") as mock_sleep:
        result = run_with_retries(eventually_succeeds)

    assert result == "success"
    assert attempts["count"] == 3
    assert [
        call.args[0] for call in mock_sleep.call_args_list
    ] == RETRY_DELAYS[:2]


def test_all_attempts_fail():
    def always_fails():
        raise RuntimeError("Simulated failure")

    with patch("app.retry_manager.time.sleep"):
        try:
            run_with_retries(always_fails)
        except RuntimeError as error:
            assert str(error) == "Simulated failure"
        else:
            raise AssertionError("Expected RuntimeError")


def test_retry_delays_are_15_30_and_60_minutes():
    assert RETRY_DELAYS == [15 * 60, 30 * 60, 60 * 60]
