"""Tests for the functional analytics module.

Expected values for the sample data (today = Monday 2026-12-07):

    Habit            Period  Missed periods (0-based)      Longest  Current
    Drink water      daily   9, 20                          10       7
    Study session    daily   none                           28       28
    Practise German  daily   2,3,7,11,12,13,18,22,25        4        2
    Plan content     weekly  none                           4        4
    Call family      weekly  1                              2        2
"""

from datetime import date, datetime

import pytest

from habit_tracker import analytics
from habit_tracker.habit import Habit
from tests.conftest import TODAY


# ---- building blocks ---------------------------------------------------- #
@pytest.mark.parametrize("periods, expected", [
    ([], []),
    ([5], [1]),
    ([1, 2, 3], [3]),
    ([1, 2, 3, 7, 8, 10], [3, 2, 1]),
], ids=["empty", "single", "one-run", "three-runs"])
def test_run_lengths(periods, expected):
    assert analytics.run_lengths(periods) == expected


# ---- list and filter --------------------------------------------------- #
def test_list_all_habits_is_alphabetical(sample_habits):
    assert analytics.list_all_habits(sample_habits) == [
        "Call family", "Drink water", "Plan content", "Practise German", "Study session",
    ]


def test_list_all_habits_of_nothing_is_empty():
    assert analytics.list_all_habits([]) == []


def test_filter_daily_habits(sample_habits):
    assert analytics.habits_by_periodicity(sample_habits, "daily") == [
        "Drink water", "Practise German", "Study session",
    ]


def test_filter_weekly_habits_accepts_any_case(sample_habits):
    assert analytics.habits_by_periodicity(sample_habits, "WEEKLY") == ["Call family", "Plan content"]


# ---- streaks ----------------------------------------------------------- #
@pytest.mark.parametrize("name, expected", [
    ("Drink water", 10),
    ("Study session", 28),
    ("Practise German", 4),
    ("Plan content", 4),
    ("Call family", 2),
])
def test_longest_streak_per_habit(habits_by_name, name, expected):
    assert analytics.longest_streak(habits_by_name[name], TODAY) == expected


@pytest.mark.parametrize("name, expected", [
    ("Drink water", 7),
    ("Study session", 28),
    ("Practise German", 2),
    ("Plan content", 4),
    ("Call family", 2),
])
def test_current_streak_per_habit(habits_by_name, name, expected):
    assert analytics.current_streak(habits_by_name[name], TODAY) == expected


def test_longest_streak_of_all_habits(sample_habits):
    assert analytics.longest_streak_overall(sample_habits, TODAY) == ("Study session", 28)


def test_longest_streak_of_no_habits_is_none():
    assert analytics.longest_streak_overall([], TODAY) is None


def test_tie_for_longest_streak_goes_to_first_name_alphabetically():
    created = datetime(2026, 11, 30, 7, 0)
    days = [datetime(2026, 11, 30, 9, 0), datetime(2026, 12, 1, 9, 0)]
    zumba = Habit("Zumba", "daily", created_at=created, completions=days)
    art = Habit("Art", "daily", created_at=created, completions=days)
    assert analytics.longest_streak_overall([zumba, art], TODAY) == ("Art", 2)


def test_habit_without_completions_has_no_streak():
    habit = Habit("New", "daily", created_at=datetime(2026, 12, 1, 7, 0))
    assert analytics.longest_streak(habit, TODAY) == 0
    assert analytics.current_streak(habit, TODAY) == 0


# ---- the window model: the running period is never judged ------------- #
def test_open_period_does_not_break_the_streak(habits_by_name):
    water = habits_by_name["Drink water"]  # not done yet on TODAY
    assert not water.is_completed_in_period(TODAY)
    assert analytics.current_streak(water, TODAY) == 7


def test_completed_period_counts_once_it_is_over(habits_by_name):
    water = habits_by_name["Drink water"]
    water.check_off(datetime(2026, 12, 7, 9, 0))
    assert analytics.current_streak(water, TODAY) == 7  # day still running
    assert analytics.current_streak(water, date(2026, 12, 8)) == 8  # day is over


def test_missed_period_breaks_the_streak_once_it_is_over(habits_by_name):
    water = habits_by_name["Drink water"]
    assert analytics.current_streak(water, date(2026, 12, 8)) == 0  # 7 Dec was missed
    assert analytics.longest_streak(water, date(2026, 12, 8)) == 10  # history unchanged


def test_weekly_streak_survives_until_the_week_is_over(habits_by_name):
    plan = habits_by_name["Plan content"]
    assert analytics.current_streak(plan, date(2026, 12, 13)) == 4  # Sunday, week still open
    assert analytics.current_streak(plan, date(2026, 12, 14)) == 0  # week missed


def test_longest_streak_ignores_the_running_period(habits_by_name):
    study = habits_by_name["Study session"]
    # On the last sample day itself, that day is still running
    assert analytics.longest_streak(study, date(2026, 12, 6)) == 27


# ---- struggles ---------------------------------------------------------- #
def test_struggling_habits_worst_first(sample_habits):
    reports = analytics.struggling_habits(sample_habits, TODAY)
    assert [report.name for report in reports] == ["Practise German", "Call family", "Drink water"]
    german = reports[0]
    assert (german.missed, german.tracked) == (9, 28)
    assert german.completion_rate == pytest.approx(19 / 28)


def test_perfect_habits_are_not_listed_as_struggling(sample_habits):
    names = [report.name for report in analytics.struggling_habits(sample_habits, TODAY)]
    assert "Study session" not in names
    assert "Plan content" not in names


def test_periods_before_creation_are_not_counted_as_missed():
    habit = Habit("New", "daily", created_at=datetime(2026, 12, 5, 7, 0),
                  completions=[datetime(2026, 12, 5, 9, 0), datetime(2026, 12, 6, 9, 0)])
    report = analytics.struggle_report(habit, TODAY)
    assert (report.missed, report.tracked) == (0, 2)


# ---- summaries and purity --------------------------------------------- #
def test_summary_of_one_habit(habits_by_name):
    summary = analytics.summarize(habits_by_name["Call family"], TODAY)
    assert summary.periodicity == "weekly"
    assert (summary.current_streak, summary.longest_streak) == (2, 2)
    assert summary.done_this_period is False


def test_summarize_all_is_alphabetical(sample_habits):
    names = [summary.name for summary in analytics.summarize_all(sample_habits, TODAY)]
    assert names == analytics.list_all_habits(sample_habits)


def test_analytics_never_change_the_habits(sample_habits):
    before = [habit.to_dict() for habit in sample_habits]
    analytics.summarize_all(sample_habits, TODAY)
    analytics.struggling_habits(sample_habits, TODAY)
    analytics.longest_streak_overall(sample_habits, TODAY)
    analytics.habits_by_periodicity(sample_habits, "daily")
    assert [habit.to_dict() for habit in sample_habits] == before
