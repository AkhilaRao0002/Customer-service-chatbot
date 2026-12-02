
from datetime import datetime, time, timedelta
import time as time_module

MAINTENANCE_START = time(2, 0)
MAINTENANCE_END = time(4, 0)


def is_maintenance_window() -> bool:
    now = datetime.now().time()

    if MAINTENANCE_START <= MAINTENANCE_END:
        return MAINTENANCE_START <= now < MAINTENANCE_END

    # Supports windows that cross midnight
    return now >= MAINTENANCE_START or now < MAINTENANCE_END


def wait_for_maintenance_window() -> None:
    while not is_maintenance_window():
        print("Outside maintenance window. Checking again in 60 seconds...")
        time_module.sleep(60)

    print("Maintenance window open. Updates may activate.")