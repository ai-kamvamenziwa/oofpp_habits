"""Tests for the CLI's formatting helpers and the program entry point.

The interactive menus need a real keyboard, so they are tested by hand
(see the screenshots in the README). Everything they print is produced by
the pure helpers tested here.
"""

from habit_tracker import analytics
from habit_tracker.__main__ import main
from habit_tracker.analytics import StruggleReport
from habit_tracker.cli import format_habit_table, format_name_list, format_struggles, plural
from tests.conftest import TODAY


def test_plural():
    assert plural(1, "daily") == "1 day"
    assert plural(0, "daily") == "0 days"
    assert plural(3, "weekly") == "3 weeks"


def test_habit_table_lists_every_habit(sample_habits):
    table = format_habit_table(analytics.summarize_all(sample_habits, TODAY))
    assert table.splitlines()[0].startswith("Habit")
    for habit in sample_habits:
        assert habit.name in table
    assert "28 days" in table


def test_habit_table_without_habits():
    assert "not tracking any habits" in format_habit_table([])


def test_struggle_text():
    report = StruggleReport("Practise German", "daily", 9, 28, 19 / 28)
    text = format_struggles([report], 28)
    assert "missed 9 days of 28 (68% completed)" in text
    assert "Great consistency" in format_struggles([], 28)


def test_name_list():
    assert format_name_list("Daily:", ["A", "B"]) == "Daily:\n  - A\n  - B"
    assert "(none)" in format_name_list("Daily:", [])


def test_main_stops_with_error_code_on_damaged_file(tmp_path, capsys):
    broken = tmp_path / "habits.json"
    broken.write_text("not json", encoding="utf-8")
    assert main(["--data", str(broken)]) == 1
    assert "Could not read" in capsys.readouterr().err
