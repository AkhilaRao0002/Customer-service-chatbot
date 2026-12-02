from datetime import datetime

from app.scheduling import ComplaintScheduler


def test_urgent_complaint_after_hours_goes_to_on_call():
    scheduler = ComplaintScheduler()

    result = scheduler.schedule_complaint(
        urgent=True,
        now=datetime(2026, 11, 2, 20, 0).astimezone(),
    )

    assert result["queue"] == "on_call"
    assert result["activated_condition"] == "urgent_after_hours"


def test_normal_complaint_after_hours_scheduled_next_day():
    scheduler = ComplaintScheduler()

    result = scheduler.schedule_complaint(
        urgent=False,
        now=datetime(2026, 11, 2, 20, 0).astimezone(),
    )

    assert result["queue"] == "normal_support"
    assert result["scheduled_for"].startswith("2026-11-03T09:00")


def test_weekend_complaint_scheduled_for_monday():
    scheduler = ComplaintScheduler()

    result = scheduler.schedule_complaint(
        urgent=False,
        now=datetime(2026, 11, 7, 14, 0).astimezone(),
    )

    assert result["queue"] == "normal_support"
    assert result["scheduled_for"].startswith("2026-11-09T09:00")


def test_complaint_during_business_hours_goes_to_normal_support():
    scheduler = ComplaintScheduler()

    result = scheduler.schedule_complaint(
        urgent=False,
        now=datetime(2026, 11, 2, 11, 0).astimezone(),
    )

    assert result["queue"] == "normal_support"
    assert result["activated_condition"] == "business_hours"