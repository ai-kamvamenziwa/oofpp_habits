"""Shared test fixtures.

All tests use the predefined habits with a FIXED end date, so the expected
streaks never depend on the day the tests are run.

Sample data window: Monday 2026-11-09 to Sunday 2026-12-06 (exactly 4 weeks).
"Today" in the tests is Monday 2026-12-07, the first day after the data.
"""

from datetime import date

import pytest

from habit_tracker.manager import HabitManager
from habit_tracker.sample_data import build_sample_habits

SAMPLE_END = date(2026, 12, 6)  # Sunday, last day with example data
TODAY = date(2026, 12, 7)  # Monday, the day "after" the sample data


@pytest.fixture
def sample_habits():
    """A fresh list of the five predefined habits with 4 weeks of data."""
    return build_sample_habits(SAMPLE_END)


@pytest.fixture
def habits_by_name(sample_habits):
    """The sample habits in a dictionary keyed by name."""
    return {habit.name: habit for habit in sample_habits}


@pytest.fixture
def data_file(tmp_path):
    """Path to a JSON file inside a temporary folder (never the real data)."""
    return tmp_path / "habits.json"


@pytest.fixture
def manager(data_file):
    """A HabitManager that starts with the fixed 4-week sample data."""
    habit_manager = HabitManager(data_file, seed_if_missing=False)
    habit_manager.reset_to_sample_data(end_date=SAMPLE_END)
    return habit_manager
