"""Interactive command-line interface built with ``questionary``.

The user moves through menus with the arrow keys and Enter, so there are no
commands to remember. The CLI only talks to the user: it asks questions,
calls the ``HabitManager`` or the ``analytics`` functions and prints the
result. The text-formatting helpers at the top are pure functions, which
keeps them easy to test.
"""

from __future__ import annotations

from datetime import date
from typing import Callable, Dict, Iterable, List, Optional

import questionary

from habit_tracker import analytics
from habit_tracker.analytics import HabitSummary, StruggleReport
from habit_tracker.exceptions import HabitTrackerError
from habit_tracker.manager import HabitManager
from habit_tracker.periodicity import Periodicity

BACK = "Back"


# ---------------------------------------------------------------------- #
# Pure formatting helpers
# ---------------------------------------------------------------------- #
def plural(count: int, periodicity: str) -> str:
    """``plural(1, "daily")`` -> ``"1 day"``, ``plural(3, "weekly")`` -> ``"3 weeks"``."""
    unit = "day" if periodicity == Periodicity.DAILY.value else "week"
    return f"{count} {unit}" if count == 1 else f"{count} {unit}s"


def format_habit_table(summaries: Iterable[HabitSummary]) -> str:
    """Render habit summaries as an aligned text table."""
    rows = [
        (
            summary.name,
            summary.periodicity,
            plural(summary.current_streak, summary.periodicity),
            plural(summary.longest_streak, summary.periodicity),
            "done" if summary.done_this_period else "open",
        )
        for summary in summaries
    ]
    if not rows:
        return "You are not tracking any habits yet."
    header = ("Habit", "Period", "Current streak", "Longest streak", "This period")
    widths = [max(len(str(row[col])) for row in [header, *rows]) for col in range(len(header))]

    def line(row: tuple) -> str:
        return "  ".join(str(cell).ljust(width) for cell, width in zip(row, widths))

    return "\n".join([line(header), "  ".join("-" * width for width in widths), *map(line, rows)])


def format_struggles(reports: List[StruggleReport], days: int) -> str:
    """Render the "struggled most" analysis as readable lines."""
    if not reports:
        return f"No missed periods in the last {days} days. Great consistency!"
    lines = [f"Habits you struggled with in the last {days} days (worst first):"]
    lines += [
        f"  {r.name}: missed {plural(r.missed, r.periodicity)} of {r.tracked} "
        f"({r.completion_rate:.0%} completed)"
        for r in reports
    ]
    return "\n".join(lines)


def format_name_list(title: str, names: List[str]) -> str:
    """Render a titled bullet list of habit names."""
    if not names:
        return f"{title}\n  (none)"
    return "\n".join([title, *(f"  - {name}" for name in names)])


# ---------------------------------------------------------------------- #
# Interactive menus
# ---------------------------------------------------------------------- #
class HabitCLI:
    """Menu loop that connects the user to the ``HabitManager``."""

    def __init__(self, manager: HabitManager, today: Optional[Callable[[], date]] = None) -> None:
        self.manager = manager
        self._today = today or date.today

    def run(self) -> None:
        """Show the main menu until the user chooses Exit or presses Ctrl+C."""
        print("\nWelcome to your Habit Tracker!")
        print(f"(Data file: {self.manager.storage_path})\n")
        actions: Dict[str, Callable[[], None]] = {
            "Check off a habit": self.check_off,
            "Show my habits": self.show_habits,
            "Create a new habit": self.create_habit,
            "Delete a habit": self.delete_habit,
            "Analyse my habits": self.analytics_menu,
        }
        while True:
            choice = questionary.select(
                "What would you like to do?", choices=[*actions, "Exit"]
            ).ask()
            if choice in (None, "Exit"):
                print("Goodbye, see you tomorrow!")
                return
            try:
                actions[choice]()
            except HabitTrackerError as error:
                print(f"\n  ! {error}\n")

    # ---- habit management --------------------------------------------- #
    def show_habits(self) -> None:
        """Print the habit table."""
        print()
        print(format_habit_table(analytics.summarize_all(self.manager.habits, self._today())))
        print()

    def create_habit(self) -> None:
        """Ask for name, task and periodicity, then create the habit."""
        name = questionary.text(
            "Name of the new habit:",
            validate=lambda text: bool(text.strip()) or "Please enter a name.",
        ).ask()
        if name is None:
            return
        task = questionary.text("What exactly is the task? (optional):").ask()
        if task is None:
            return
        periodicity = questionary.select(
            "How often?", choices=[member.value for member in Periodicity]
        ).ask()
        if periodicity is None:
            return
        habit = self.manager.create_habit(name, periodicity, task)
        print(f"\n  Created '{habit.name}' ({habit.periodicity.value}).\n")

    def delete_habit(self) -> None:
        """Let the user pick a habit and delete it after confirmation."""
        name = self._pick_habit("Which habit do you want to delete?")
        if name is None:
            return
        if questionary.confirm(f"Delete '{name}' and its whole history?", default=False).ask():
            self.manager.delete_habit(name)
            print(f"\n  Deleted '{name}'.\n")

    def check_off(self) -> None:
        """Let the user pick a habit that is still open and check it off."""
        today = self._today()
        open_habits = [h.name for h in self.manager.habits if not h.is_completed_in_period(today)]
        if not open_habits:
            print("\n  Everything is already done for this period. Well done!\n")
            return
        name = self._pick_habit("Which habit did you complete?", open_habits)
        if name is None:
            return
        moment = self.manager.check_off(name)
        print(f"\n  Checked off '{name}' at {moment:%H:%M}. Keep it up!\n")

    # ---- analytics ------------------------------------------------------ #
    def analytics_menu(self) -> None:
        """Sub-menu with all analysis options."""
        options: Dict[str, Callable[[], str]] = {
            "List all habits": self._all_habits,
            "List habits by periodicity": self._by_periodicity,
            "Longest streak of all habits": self._longest_overall,
            "Longest streak of one habit": self._longest_for_one,
            "Which habits did I struggle with? (last 4 weeks)": self._struggles,
        }
        while True:
            choice = questionary.select("Analytics:", choices=[*options, BACK]).ask()
            if choice in (None, BACK):
                return
            text = options[choice]()
            if text:
                print(f"\n{text}\n")

    def _all_habits(self) -> str:
        return format_name_list("All tracked habits:", analytics.list_all_habits(self.manager.habits))

    def _by_periodicity(self) -> str:
        periodicity = questionary.select(
            "Which periodicity?", choices=[member.value for member in Periodicity]
        ).ask()
        if periodicity is None:
            return ""
        names = analytics.habits_by_periodicity(self.manager.habits, periodicity)
        return format_name_list(f"Your {periodicity} habits:", names)

    def _longest_overall(self) -> str:
        best = analytics.longest_streak_overall(self.manager.habits, self._today())
        if best is None:
            return "You are not tracking any habits yet."
        name, streak = best
        periodicity = self.manager.get_habit(name).periodicity.value
        return f"Your longest streak ever: '{name}' with {plural(streak, periodicity)} in a row."

    def _longest_for_one(self) -> str:
        name = self._pick_habit("Which habit?")
        if name is None:
            return ""
        habit = self.manager.get_habit(name)
        today = self._today()
        longest = analytics.longest_streak(habit, today)
        current = analytics.current_streak(habit, today)
        unit = habit.periodicity.value
        return (
            f"'{habit.name}': longest streak {plural(longest, unit)}, "
            f"current streak {plural(current, unit)}."
        )

    def _struggles(self) -> str:
        days = analytics.DEFAULT_REVIEW_DAYS
        reports = analytics.struggling_habits(self.manager.habits, self._today(), days)
        return format_struggles(reports, days)

    # ---- helpers -------------------------------------------------------- #
    def _pick_habit(self, question: str, names: Optional[List[str]] = None) -> Optional[str]:
        """Show a list of habits to choose from. Returns None if cancelled."""
        choices = names if names is not None else analytics.list_all_habits(self.manager.habits)
        if not choices:
            print("\n  You are not tracking any habits yet.\n")
            return None
        choice = questionary.select(question, choices=[*choices, BACK]).ask()
        return None if choice in (None, BACK) else choice
