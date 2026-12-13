"""Analytics for habits, written in a functional programming style.

Every function here is pure: it only reads the habits it is given, never
changes them, never touches the data file and returns a new value. Results
are plain values or immutable ``NamedTuple``s. The functions are built from
small pieces with ``map``, ``filter``, ``sorted``, ``max`` and
``itertools.groupby`` instead of loops that change shared state.

Streak rules (the "window" model)
---------------------------------
A period only counts once it is over. The period that is still running
(today for daily habits, this week for weekly habits) is never counted as a
break, because the user still has time to complete it. It is also not added
to the streak yet, because it is not finished. This keeps streaks stable
during the day and means a streak can only break after a period has really
been missed.

Every function takes an optional ``today`` argument. Passing it makes the
result fully deterministic, which is how the unit tests use these functions.
"""

from __future__ import annotations

from datetime import date, timedelta
from itertools import groupby
from typing import Iterable, List, NamedTuple, Optional, Sequence

from habit_tracker.habit import Habit
from habit_tracker.periodicity import Periodicity

DEFAULT_REVIEW_DAYS = 28


class HabitSummary(NamedTuple):
    """Overview of one habit, used for the habit table in the CLI."""

    name: str
    periodicity: str
    task: str
    current_streak: int
    longest_streak: int
    done_this_period: bool


class StruggleReport(NamedTuple):
    """How well a habit was kept during a review window."""

    name: str
    periodicity: str
    missed: int
    tracked: int
    completion_rate: float


# ---------------------------------------------------------------------- #
# Small building blocks
# ---------------------------------------------------------------------- #
def _today(today: Optional[date]) -> date:
    return today or date.today()


def _by_name(habits: Iterable[Habit]) -> List[Habit]:
    """Habits sorted alphabetically (case-insensitive)."""
    return sorted(habits, key=lambda habit: habit.name.casefold())


def completed_periods(habit: Habit) -> List[int]:
    """Sorted, unique period numbers in which the habit was completed."""
    to_period = habit.periodicity.period_index
    return sorted(set(map(lambda done: to_period(done.date()), habit.completions)))


def closed_completed_periods(habit: Habit, today: Optional[date] = None) -> List[int]:
    """Completed periods that are already over (the running period is left out)."""
    current = habit.periodicity.period_index(_today(today))
    return list(filter(lambda period: period < current, completed_periods(habit)))


def run_lengths(periods: Sequence[int]) -> List[int]:
    """Lengths of the runs of consecutive numbers in a sorted sequence.

    Example:
        ``run_lengths([1, 2, 3, 7, 8, 10])`` returns ``[3, 2, 1]``.

    Within a run, ``number - position`` stays constant, so ``groupby`` on that
    difference splits the sequence exactly where a period was missed.
    """
    groups = groupby(enumerate(periods), key=lambda pair: pair[1] - pair[0])
    return [sum(1 for _ in group) for _, group in groups]


# ---------------------------------------------------------------------- #
# Required analytics
# ---------------------------------------------------------------------- #
def list_all_habits(habits: Iterable[Habit]) -> List[str]:
    """Return the names of all currently tracked habits, A to Z."""
    return [habit.name for habit in _by_name(habits)]


def habits_by_periodicity(habits: Iterable[Habit], periodicity: Periodicity | str) -> List[str]:
    """Return the names of all habits with the given periodicity, A to Z."""
    wanted = Periodicity.parse(periodicity)
    return [habit.name for habit in _by_name(filter(lambda h: h.periodicity is wanted, habits))]


def longest_streak(habit: Habit, today: Optional[date] = None) -> int:
    """Return the longest run streak of one habit (in periods)."""
    return max(run_lengths(closed_completed_periods(habit, today)), default=0)


def longest_streak_overall(habits: Iterable[Habit], today: Optional[date] = None) -> Optional[tuple]:
    """Return ``(habit name, streak)`` for the longest streak of all habits.

    Ties go to the habit that comes first alphabetically. Returns ``None``
    when there are no habits.
    """
    pairs = map(lambda habit: (habit.name, longest_streak(habit, today)), _by_name(habits))
    return max(pairs, key=lambda pair: pair[1], default=None)


# ---------------------------------------------------------------------- #
# Extra analytics
# ---------------------------------------------------------------------- #
def current_streak(habit: Habit, today: Optional[date] = None) -> int:
    """Return the streak that is still alive.

    The streak is alive if the most recently finished period was completed.
    The running period neither adds to it nor breaks it.
    """
    closed = closed_completed_periods(habit, today)
    last_finished_period = habit.periodicity.period_index(_today(today)) - 1
    if not closed or closed[-1] != last_finished_period:
        return 0
    return run_lengths(closed)[-1]


def summarize(habit: Habit, today: Optional[date] = None) -> HabitSummary:
    """Collect the key facts about one habit in a ``HabitSummary``."""
    day = _today(today)
    return HabitSummary(
        name=habit.name,
        periodicity=habit.periodicity.value,
        task=habit.task,
        current_streak=current_streak(habit, day),
        longest_streak=longest_streak(habit, day),
        done_this_period=habit.is_completed_in_period(day),
    )


def summarize_all(habits: Iterable[Habit], today: Optional[date] = None) -> List[HabitSummary]:
    """``summarize`` for every habit, A to Z."""
    return [summarize(habit, today) for habit in _by_name(habits)]


def struggle_report(
    habit: Habit, today: Optional[date] = None, days: int = DEFAULT_REVIEW_DAYS
) -> StruggleReport:
    """Count missed periods of a habit in the finished periods of the last ``days`` days.

    Periods before the habit was created are not counted.
    """
    day = _today(today)
    to_period = habit.periodicity.period_index
    first = max(to_period(day - timedelta(days=days)), to_period(habit.created_at.date()))
    window = range(first, to_period(day))  # finished periods only
    done = set(completed_periods(habit))
    missed = sum(1 for period in window if period not in done)
    tracked = len(window)
    rate = (tracked - missed) / tracked if tracked else 1.0
    return StruggleReport(habit.name, habit.periodicity.value, missed, tracked, rate)


def struggling_habits(
    habits: Iterable[Habit], today: Optional[date] = None, days: int = DEFAULT_REVIEW_DAYS
) -> List[StruggleReport]:
    """Answer "which habits did I struggle with most?" for the last ``days`` days.

    Returns only habits that missed at least one period, worst completion
    rate first.
    """
    reports = map(lambda habit: struggle_report(habit, today, days), _by_name(habits))
    struggling = filter(lambda report: report.missed > 0, reports)
    return sorted(struggling, key=lambda report: (report.completion_rate, -report.missed))
