"""Tests for the Habit class."""

from datetime import date, datetime, timedelta

import pytest

from habit_tracker.exceptions import (
    AlreadyCompletedError,
    InvalidCompletionError,
    InvalidHabitError,
)
from habit_tracker.habit import Habit
from habit_tracker.periodicity import Periodicity

CREATED = datetime(2026, 11, 2, 8, 0)  # a Monday


def make_habit(periodicity="daily"):
    return Habit("Read", periodicity, "Read 10 pages", created_at=CREATED)


# ---- creation ---------------------------------------------------------- #
def test_new_habit_stores_its_attributes():
    habit = Habit("  Read  ", "Weekly", " Read 10 pages ", created_at=CREATED)
    assert habit.name == "Read"
    assert habit.task == "Read 10 pages"
    assert habit.periodicity is Periodicity.WEEKLY
    assert habit.created_at == CREATED
    assert habit.completions == ()


def test_created_at_defaults_to_now():
    before = datetime.now()
    habit = Habit("Read", "daily")
    assert before <= habit.created_at <= datetime.now()


@pytest.mark.parametrize("name", ["", "   ", "x" * 41])
def test_invalid_names_are_rejected(name):
    with pytest.raises(InvalidHabitError):
        Habit(name, "daily")


def test_invalid_periodicity_is_rejected():
    with pytest.raises(InvalidHabitError):
        Habit("Read", "monthly")


# ---- checking off ------------------------------------------------------ #
def test_check_off_records_date_and_time():
    habit = make_habit()
    moment = datetime(2026, 11, 3, 21, 15)
    assert habit.check_off(moment) == moment
    assert habit.completions == (moment,)


def test_check_off_without_time_uses_now():
    habit = Habit("Read", "daily")
    moment = habit.check_off()
    assert abs(datetime.now() - moment) < timedelta(seconds=5)


def test_daily_habit_cannot_be_checked_off_twice_on_the_same_day():
    habit = make_habit("daily")
    habit.check_off(datetime(2026, 11, 3, 8, 0))
    with pytest.raises(AlreadyCompletedError):
        habit.check_off(datetime(2026, 11, 3, 22, 0))
    assert len(habit.completions) == 1


def test_daily_habit_can_be_checked_off_on_the_next_day():
    habit = make_habit("daily")
    habit.check_off(datetime(2026, 11, 3, 23, 59))
    habit.check_off(datetime(2026, 11, 4, 0, 1))
    assert len(habit.completions) == 2


def test_weekly_habit_cannot_be_checked_off_twice_in_the_same_week():
    habit = make_habit("weekly")
    habit.check_off(datetime(2026, 11, 2, 9, 0))  # Monday
    with pytest.raises(AlreadyCompletedError):
        habit.check_off(datetime(2026, 11, 8, 20, 0))  # Sunday, same week


def test_weekly_habit_can_be_checked_off_in_the_next_week():
    habit = make_habit("weekly")
    habit.check_off(datetime(2026, 11, 8, 20, 0))  # Sunday
    habit.check_off(datetime(2026, 11, 9, 7, 0))  # next Monday
    assert len(habit.completions) == 2


def test_check_off_in_the_future_is_rejected():
    habit = Habit("Read", "daily")
    with pytest.raises(InvalidCompletionError):
        habit.check_off(datetime.now() + timedelta(days=1))


def test_check_off_before_creation_is_rejected():
    habit = make_habit()
    with pytest.raises(InvalidCompletionError):
        habit.check_off(CREATED - timedelta(minutes=1))


def test_late_check_offs_are_kept_in_order():
    habit = make_habit()
    habit.check_off(datetime(2026, 11, 5, 9, 0))
    habit.check_off(datetime(2026, 11, 3, 9, 0))  # forgotten earlier one
    assert habit.completions == (datetime(2026, 11, 3, 9, 0), datetime(2026, 11, 5, 9, 0))


def test_completions_cannot_be_changed_from_outside():
    habit = make_habit()
    with pytest.raises(AttributeError):
        habit.completions.append(datetime(2026, 11, 3))  # tuples have no append


def test_is_completed_in_period():
    habit = make_habit("weekly")
    habit.check_off(datetime(2026, 11, 4, 12, 0))  # Wednesday
    assert habit.is_completed_in_period(date(2026, 11, 2))  # Monday same week
    assert habit.is_completed_in_period(date(2026, 11, 8))  # Sunday same week
    assert not habit.is_completed_in_period(date(2026, 11, 9))  # next week


# ---- serialisation ----------------------------------------------------- #
def test_to_dict_uses_iso_8601_strings():
    habit = make_habit()
    habit.check_off(datetime(2026, 11, 3, 21, 15))
    assert habit.to_dict() == {
        "name": "Read",
        "task": "Read 10 pages",
        "periodicity": "daily",
        "created_at": "2026-11-02T08:00:00",
        "completions": ["2026-11-03T21:15:00"],
    }


def test_round_trip_through_dict_keeps_all_data(sample_habits):
    for habit in sample_habits:
        assert Habit.from_dict(habit.to_dict()) == habit


@pytest.mark.parametrize("broken", [
    {"periodicity": "daily", "created_at": "2026-11-02T08:00:00", "completions": []},
    {"name": "Read", "periodicity": "daily", "created_at": "yesterday", "completions": []},
    {"name": "Read", "periodicity": "yearly", "created_at": "2026-11-02T08:00:00", "completions": []},
    {"name": "Read", "periodicity": "daily", "created_at": "2026-11-02T08:00:00", "completions": None},
])
def test_from_dict_rejects_damaged_data(broken):
    with pytest.raises(InvalidHabitError):
        Habit.from_dict(broken)
