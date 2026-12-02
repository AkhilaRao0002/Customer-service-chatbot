
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from app.pending_activation import activate_pending_updates
import threading
from app.auto_rollback import monitor_and_rollback
from app.monitoring import get_current_health_metrics

scheduler = BackgroundScheduler()



def check_pending_updates():
    print("Scheduler check started:", datetime.now().isoformat())

    try:
        result = activate_pending_updates()
        print("Activation check result:", result)

        if result.get("activated", 0) > 0:
            print("Scheduled activation:", result)

            for item in result.get("activated_versions", []):
                filename = item["filename"]
                previous_version = item.get("previous_version")

                thread = threading.Thread(
                    target=monitor_and_rollback,
                    kwargs={
                        "filename": filename,
                        "previous_version": previous_version,
                        "get_health_metrics": get_current_health_metrics,
                        "monitoring_duration_seconds": 300,
                        "check_interval_seconds": 30,
                    },
                    daemon=True,
                )
                thread.start()
                print(f"Health monitoring started for {filename}.")

    except Exception as error:
        print(f"Scheduled activation failed: {error}")



def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            check_pending_updates,
            trigger="interval",
            minutes=1,
            id="pending_update_activation",
            replace_existing=True,
            max_instances=1,
        )
        scheduler.start()
        print("Background scheduler started.")
