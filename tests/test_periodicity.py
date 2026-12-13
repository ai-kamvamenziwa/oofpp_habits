"""Tests for the Periodicity enum and its date maths."""

from datetime import date, timedelta

import pytest

from habit_tracker.exceptions import InvalidHabitError
from habit_tracker.periodicity import Periodicity


@pytest.mark.parametrize("offset", range(7))
def test_weekly_period_starts_on_monday(offset):
    day = date(2026, 12, 7) + timedelta(days=offset)  # Mon 7 Dec .. Sun 13 Dec
    assert Periodicity.WEEKLY.period_start(day) == date(2026, 12, 7)


def test_daily_period_starts_on_the_day_itself():
    assert Periodicity.DAILY.period_start(date(2026, 12, 9)) == date(2026, 12, 9)


def test_consecutive_days_have_consecutive_indices():
    first = Periodicity.DAILY.period_index(date(2026, 12, 31))
    second = Periodicity.DAILY.period_index(date(2027, 1, 1))
    assert second - first == 1


def test_consecutive_weeks_have_consecutive_indices():
    sunday = Periodicity.WEEKLY.period_index(date(2026, 12, 6))
    monday = Periodicity.WEEKLY.period_index(date(2026, 12, 7))
    assert monday - sunday == 1


def test_week_across_new_year_is_one_period():
    # Thursday 31 Dec 2026 and Sunday 3 Jan 2027 are in the same ISO week
    assert Periodicity.WEEKLY.period_index(date(2026, 12, 31)) == Periodicity.WEEKLY.period_index(
        date(2027, 1, 3)
    )


@pytest.mark.parametrize("text, expected", [
    ("daily", Periodicity.DAILY),
    ("Weekly", Periodicity.WEEKLY),
    ("  DAILY ", Periodicity.DAILY),
    (Periodicity.WEEKLY, Periodicity.WEEKLY),
])
def test_parse_accepts_any_case_and_spaces(text, expected):
    assert Periodicity.parse(text) is expected


@pytest.mark.parametrize("text", ["monthly", "", "every day"])
def test_parse_rejects_unknown_periodicity(text):
    with pytest.raises(InvalidHabitError):
        Periodicity.parse(text)
