"""Tests for the predefined habits and their 4 weeks of example data."""

from datetime import date, timedelta

from habit_tracker.periodicity import Periodicity
from habit_tracker.sample_data import build_sample_habits
from tests.conftest import SAMPLE_END

FIRST_DAY = SAMPLE_END - timedelta(days=27)  # Monday 2026-11-09


def test_there_are_five_habits_with_unique_names(sample_habits):
    names = [habit.name for habit in sample_habits]
    assert len(names) == 5
    assert len(set(names)) == 5


def test_mix_of_daily_and_weekly_habits(sample_habits):
    daily = [h for h in sample_habits if h.periodicity is Periodicity.DAILY]
    weekly = [h for h in sample_habits if h.periodicity is Periodicity.WEEKLY]
    assert len(daily) == 3
    assert len(weekly) == 2


def test_every_habit_has_four_weeks_of_data(sample_habits):
    for habit in sample_habits:
        assert habit.created_at.date() == FIRST_DAY
        assert all(FIRST_DAY <= done.date() <= SAMPLE_END for done in habit.completions)
        assert habit.completions, f"{habit.name} has no example data"


def test_completions_happen_after_creation(sample_habits):
    for habit in sample_habits:
        assert all(done >= habit.created_at for done in habit.completions)


def test_at_most_one_completion_per_period(sample_habits):
    for habit in sample_habits:
        periods = [habit.periodicity.period_index(done.date()) for done in habit.completions]
        assert len(periods) == len(set(periods))


def test_weekly_data_only_uses_full_weeks_when_end_date_is_midweek():
    wednesday = date(2026, 12, 9)
    for habit in build_sample_habits(wednesday):
        if habit.periodicity is Periodicity.WEEKLY:
            assert habit.created_at.date().weekday() == 0  # starts on a Monday
            assert max(habit.completions).date() <= date(2026, 12, 6)  # last full Sunday


def test_sample_data_is_the_same_every_time():
    assert build_sample_habits(SAMPLE_END) == build_sample_habits(SAMPLE_END)
