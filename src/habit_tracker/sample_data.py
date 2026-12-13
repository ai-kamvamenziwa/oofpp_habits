"""The five predefined habits with four weeks of example tracking data.

The same data serves two purposes:

1. On first start the app is filled with it, so a new user can try every
   menu option (including analytics) straight away.
2. The unit tests use it as a fixed test fixture with a known end date, so
   every expected streak can be worked out by hand.

The data is generated from simple patterns instead of random numbers, so it
is identical on every run.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from habit_tracker.habit import Habit
from habit_tracker.periodicity import Periodicity

SAMPLE_DAYS = 28  # 4 weeks of daily data
SAMPLE_WEEKS = 4

# name, task, periodicity, usual time of day, periods (0-based) that were missed
PREDEFINED_HABITS = (
    ("Drink water", "Drink 2 litres of water over the day",
     Periodicity.DAILY, time(20, 30), {9, 20}),
    ("Study session", "Study for at least 1 hour for IU coursework",
     Periodicity.DAILY, time(10, 0), set()),
    ("Practise German", "Practise German for 15 minutes",
     Periodicity.DAILY, time(8, 15), {2, 3, 7, 11, 12, 13, 18, 22, 25}),
    ("Plan content", "Plan next week's content and posting schedule",
     Periodicity.WEEKLY, time(18, 0), set()),
    ("Call family", "Have a proper phone call with family back home",
     Periodicity.WEEKLY, time(19, 30), {1}),
)


def _last_sunday_on_or_before(day: date) -> date:
    """Return ``day`` itself if it is a Sunday, otherwise the Sunday before it."""
    return day - timedelta(days=(day.weekday() + 1) % 7)


def build_sample_habits(end_date: date) -> list[Habit]:
    """Create the five predefined habits with four weeks of history.

    Daily habits cover the 28 days that end on ``end_date``. Weekly habits
    cover the four full Monday-to-Sunday weeks that end on the last Sunday on
    or before ``end_date``, so no weekly period is cut in half.

    Args:
        end_date: The last day that contains example data.

    Returns:
        A list of five ``Habit`` objects (three daily, two weekly).
    """
    daily_start = end_date - timedelta(days=SAMPLE_DAYS - 1)
    weekly_start = _last_sunday_on_or_before(end_date) - timedelta(days=SAMPLE_WEEKS * 7 - 1)

    habits = []
    for name, task, periodicity, usual_time, missed in PREDEFINED_HABITS:
        if periodicity is Periodicity.DAILY:
            start, period_count, step = daily_start, SAMPLE_DAYS, 1
        else:
            start, period_count, step = weekly_start, SAMPLE_WEEKS, 7

        created_at = datetime.combine(start, time(7, 0))
        completions = [
            # vary the minute a little so the data looks like real usage
            datetime.combine(start + timedelta(days=period * step + (step - 1)), usual_time)
            + timedelta(minutes=(period * 13) % 45)
            for period in range(period_count)
            if period not in missed
        ]
        habits.append(Habit(name, periodicity, task, created_at, completions))
    return habits
