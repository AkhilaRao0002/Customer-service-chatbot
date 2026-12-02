from unittest.mock import patch
from app.retry_manager import run_with_retries

attempts = {"count": 0}

def operation():
    attempts["count"] += 1
    raise ValueError("simulated failure")

with patch("app.retry_manager.time.sleep") as mock_sleep:
    try:
        run_with_retries(operation)
    except ValueError:
        pass

    print("Total attempts:", attempts["count"])
    print("Retry waits in seconds:", [call.args[0] for call in mock_sleep.call_args_list])
