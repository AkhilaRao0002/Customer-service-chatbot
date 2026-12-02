from datetime import datetime, time, timedelta


class ComplaintScheduler:
    """
    Schedules customer complaints based on urgency
    and business hours.
    """

    def __init__(
        self,
        opening_time=time(9, 0),
        closing_time=time(17, 0),
        working_days=None,
        holidays=None,
        clock=None,
    ):
        self.opening_time = opening_time
        self.closing_time = closing_time

        # Monday=0, Tuesday=1, ..., Sunday=6
        self.working_days = (
            set(working_days)
            if working_days is not None
            else {0, 1, 2, 3, 4}
        )

        self.holidays = set(holidays or [])

        # Uses the computer's local timezone by default.
        self.clock = clock or (lambda: datetime.now().astimezone())

        if opening_time >= closing_time:
            raise ValueError(
                "Opening time must be earlier than closing time."
            )

    def _is_working_day(self, date):
        return (
            date.weekday() in self.working_days
            and date not in self.holidays
        )

    def is_business_hours(self, timestamp):
        """Check whether a timestamp falls within business hours."""

        return (
            self._is_working_day(timestamp.date())
            and self.opening_time <= timestamp.time().replace(tzinfo=None)
            < self.closing_time
        )

    def _next_working_day(self, current_date):
        """Find the next working day."""

        next_date = current_date + timedelta(days=1)

        while not self._is_working_day(next_date):
            next_date += timedelta(days=1)

        return next_date

    def schedule_complaint(self, urgent=False, now=None):
        """
        Decide where and when a complaint should be handled.

        Urgent complaints outside business hours go to on-call.
        Normal complaints outside business hours are scheduled
        for the next working day.
        """

        timestamp = now or self.clock()

        if not isinstance(timestamp, datetime):
            raise ValueError("A valid datetime is required.")

        if self.is_business_hours(timestamp):
            return {
                "queue": "normal_support",
                "scheduled_for": timestamp.isoformat(),
                "reason": "Complaint received during business hours.",
                "activated_condition": "business_hours",
            }

        if urgent:
            return {
                "queue": "on_call",
                "scheduled_for": timestamp.isoformat(),
                "reason": (
                    "Urgent complaint received outside business hours."
                ),
                "activated_condition": "urgent_after_hours",
            }

        next_day = self._next_working_day(timestamp.date())

        scheduled_time = datetime.combine(
            next_day,
            self.opening_time,
            tzinfo=timestamp.tzinfo,
        )

        return {
            "queue": "normal_support",
            "scheduled_for": scheduled_time.isoformat(),
            "reason": (
                "Normal complaint received outside business hours. "
                "Scheduled for the next working day."
            ),
            "activated_condition": "normal_after_hours",
        }