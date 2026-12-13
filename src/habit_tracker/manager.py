"""The ``HabitManager`` class: the collection of habits and its JSON file."""

from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from habit_tracker.exceptions import (
    DuplicateHabitError,
    HabitNotFoundError,
    InvalidHabitError,
    StorageError,
)
from habit_tracker.habit import Habit
from habit_tracker.periodicity import Periodicity
from habit_tracker.sample_data import build_sample_habits

DEFAULT_DATA_FILE = Path("data") / "habits.json"
FILE_FORMAT_VERSION = 1


class HabitManager:
    """Central controller for all habits.

    The manager is the only part of the program that touches the data file.
    Every change (create, delete, check off) is saved immediately, so no
    progress is lost if the program is closed.

    Habit names are unique and compared without case, so "Drink water" and
    "drink WATER" count as the same habit.
    """

    def __init__(self, storage_path: Path | str = DEFAULT_DATA_FILE, seed_if_missing: bool = True) -> None:
        """Create a manager and load the habits from ``storage_path``.

        Args:
            storage_path: Location of the JSON data file.
            seed_if_missing: If the file does not exist yet, fill the app with
                the five predefined habits and their four weeks of sample data.

        Raises:
            StorageError: If the file exists but cannot be read.
        """
        self._path = Path(storage_path)
        self._habits: dict[str, Habit] = {}
        self.load(seed_if_missing=seed_if_missing)

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    @property
    def storage_path(self) -> Path:
        """Where the habits are saved."""
        return self._path

    @property
    def habits(self) -> list[Habit]:
        """All habits in the order they were created (a copy of the list)."""
        return list(self._habits.values())

    def get_habit(self, name: str) -> Habit:
        """Look up a habit by name (case-insensitive).

        Raises:
            HabitNotFoundError: If no habit has that name.
        """
        try:
            return self._habits[self._key(name)]
        except KeyError:
            raise HabitNotFoundError(f"There is no habit called '{name}'.") from None

    # ------------------------------------------------------------------ #
    # Commands (each one saves straight away)
    # ------------------------------------------------------------------ #
    def create_habit(self, name: str, periodicity: Periodicity | str, task: str = "") -> Habit:
        """Create a new habit and save it.

        Raises:
            DuplicateHabitError: If a habit with that name already exists.
            InvalidHabitError: If the name or periodicity is invalid.
        """
        habit = Habit(name, periodicity, task)
        if self._key(habit.name) in self._habits:
            raise DuplicateHabitError(f"A habit called '{habit.name}' already exists.")
        self._habits[self._key(habit.name)] = habit
        self.save()
        return habit

    def delete_habit(self, name: str) -> Habit:
        """Delete a habit and its full history, then save.

        Returns:
            The deleted habit.

        Raises:
            HabitNotFoundError: If no habit has that name.
        """
        habit = self.get_habit(name)
        del self._habits[self._key(habit.name)]
        self.save()
        return habit

    def check_off(self, name: str, at: datetime | None = None) -> datetime:
        """Check off a habit and save.

        Args:
            name: Name of the habit.
            at: Completion time, defaults to now.

        Returns:
            The stored completion time.

        Raises:
            HabitNotFoundError, AlreadyCompletedError, InvalidCompletionError
        """
        moment = self.get_habit(name).check_off(at)
        self.save()
        return moment

    def reset_to_sample_data(self, end_date: date | None = None) -> None:
        """Replace all habits with the predefined habits and their sample data.

        Args:
            end_date: Last day of sample data. Defaults to yesterday, so that
                today's check-offs are still open for the user.
        """
        end = end_date or date.today() - timedelta(days=1)
        self._habits = {self._key(habit.name): habit for habit in build_sample_habits(end)}
        self.save()

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def load(self, seed_if_missing: bool = True) -> None:
        """Load habits from the JSON file.

        Raises:
            StorageError: If the file is not valid JSON or has the wrong shape.
        """
        if not self._path.exists():
            self._habits = {}
            if seed_if_missing:
                self.reset_to_sample_data()
            return

        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            habits = [Habit.from_dict(item) for item in raw["habits"]]
        except (OSError, json.JSONDecodeError, KeyError, TypeError, InvalidHabitError) as error:
            raise StorageError(
                f"Could not read '{self._path}'. Fix or delete the file, or start "
                f"with --reset to restore the sample data. Details: {error}"
            ) from error
        self._habits = {self._key(habit.name): habit for habit in habits}

    def save(self) -> None:
        """Write all habits to the JSON file.

        The data is first written to a temporary file which then replaces the
        real file in one step. If the program crashes mid-write, the old file
        stays intact instead of being left half-written.
        """
        payload = {
            "version": FILE_FORMAT_VERSION,
            "habits": [habit.to_dict() for habit in self._habits.values()],
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        temp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp_path, self._path)

    # ------------------------------------------------------------------ #
    @staticmethod
    def _key(name: str) -> str:
        """Normalise a name so look-ups ignore case and surrounding spaces."""
        return (name or "").strip().casefold()
