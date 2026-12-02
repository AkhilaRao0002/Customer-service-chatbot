
import time
from collections.abc import Callable
from app.health_checker import check_health
from app.rollback import rollback_document, deactivate_new_document
from pathlib import Path
from app.monitoring import get_current_health_metrics

def monitor_and_rollback(
    filename: str,
    previous_version: str | None,
    get_health_metrics: Callable[[], dict],
    monitoring_duration_seconds: int = 300,
    check_interval_seconds: int = 30
) -> dict:
    """Check fresh health metrics and roll back if the system is unhealthy."""

    deadline = time.monotonic() + monitoring_duration_seconds
    observed_health = False
    while True:

        metrics = get_health_metrics()

        if metrics.get("total_requests", 0) == 0:
            print("No health measurements yet; waiting for the next check.")
        else:
            observed_health = True
            health = check_health(
                response_time_ms=metrics["response_time_ms"],
                error_rate=metrics["error_rate"],
                confidence=metrics["confidence"]
            )

            if not health["healthy"]:
                print(f"Unhealthy metrics detected for {filename}.")

                if previous_version:
                    version_filename = Path(previous_version).name
                    return rollback_document(filename, version_filename)

                return deactivate_new_document(filename)


        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(check_interval_seconds, remaining))
            continue

        if not observed_health:
            return {
                "status": "unknown",
                "message": (
                    "No health measurements were collected "
                    "during the monitoring window."
                ),
            }

        return {
            "status": "healthy",
            "message": "Health checks passed throughout the monitoring window."
        }
