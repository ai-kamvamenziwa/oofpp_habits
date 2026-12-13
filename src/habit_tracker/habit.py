"""The ``Habit`` class: one habit and its completion history."""

from __future__ import annotations

from bisect import insort
from datetime import date, datetime
from typing import Any, Iterable

from habit_tracker.exceptions import (
    AlreadyCompletedError,
    InvalidCompletionError,
    InvalidHabitError,
)
from habit_tracker.periodicity import Periodicity

MAX_NAME_LENGTH = 40


class Habit:
    """A clearly defined task that has to be completed once per period.

    A habit stores its name, its task specification, its periodicity, the
    moment it was created and every moment it was checked off. The habit
    itself only records and validates data. Questions such as "how long is
    my streak?" are answered by the functional ``analytics`` module.

    Attributes:
        task: Free-text task specification, e.g. "Drink 2 litres of water".
    """

    def __init__(
        self,
        name: str,
        periodicity: Periodicity | str,
        task: str = "",
        created_at: datetime | None = None,
        completions: Iterable[datetime] = (),
    ) -> None:
        """Create a habit.

        Args:
            name: Short unique name shown in menus, e.g. "Drink water".
            periodicity: ``"daily"``/``"weekly"`` or a ``Periodicity`` member.
            task: Longer description of what has to be done.
            created_at: Creation time. Defaults to now.
            completions: Earlier check-off times (used when loading from file).

        Raises:
            InvalidHabitError: If the name is empty or too long, or the
                periodicity is unknown.
        """
        self._name = self._validate_name(name)
        self._periodicity = Periodicity.parse(periodicity)
        self.task = (task or "").strip()
        self._created_at = created_at or datetime.now()
        self._completions: list[datetime] = sorted(completions)

    # ------------------------------------------------------------------ #
    # Read-only properties
    # ------------------------------------------------------------------ #
    @property
    def name(self) -> str:
        """The habit's unique name."""
        return self._name

    @property
    def periodicity(self) -> Periodicity:
        """How often the habit has to be completed."""
        return self._periodicity

    @property
    def created_at(self) -> datetime:
        """When the habit was created."""
        return self._created_at

    @property
    def completions(self) -> tuple[datetime, ...]:
        """All check-off times, oldest first.

        A tuple is returned so that callers cannot change the history by
        accident. Use ``check_off`` to add a completion.
        """
        return tuple(self._completions)

    # ------------------------------------------------------------------ #
    # Behaviour
    # ------------------------------------------------------------------ #
    def check_off(self, at: datetime | None = None) -> datetime:
        """Mark the habit as completed.

        Only one check-off per period is stored: a habit is either done or
        not done in a given day/week, and extra entries would not change the
        streak.

        Args:
            at: When the task was completed. Defaults to now. Passing an
                earlier time allows a forgotten check-off to be added later.

        Returns:
            The stored completion time.

        Raises:
            InvalidCompletionError: If ``at`` is in the future or before the
                habit was created.
            AlreadyCompletedError: If the habit is already completed in the
                period that ``at`` falls in.
        """
        now = datetime.now()
        moment = at or now
        if moment > now:
            raise InvalidCompletionError("A habit cannot be checked off in the future.")
        if moment < self._created_at:
            raise InvalidCompletionError(
                f"'{self.name}' did not exist yet on {moment:%Y-%m-%d %H:%M}."
            )
        if self.is_completed_in_period(moment.date()):
            unit = "today" if self.periodicity is Periodicity.DAILY else "this week"
            if moment.date() != now.date():
                unit = f"in the period of {moment:%Y-%m-%d}"
            raise AlreadyCompletedError(f"'{self.name}' is already checked off {unit}.")
        insort(self._completions, moment)
        return moment

    def is_completed_in_period(self, day: date) -> bool:
        """Check whether the habit was completed in the period containing ``day``.

        Args:
            day: Any calendar date.

        Returns:
            True if at least one completion falls in the same period.
        """
        target = self.periodicity.period_index(day)
        return any(
            self.periodicity.period_index(done.date()) == target
            for done in self._completions
        )

    # ------------------------------------------------------------------ #
    # Serialisation
    # ------------------------------------------------------------------ #
    def to_dict(self) -> dict[str, Any]:
        """Convert the habit into a JSON-friendly dictionary (ISO 8601 times)."""
        return {
            "name": self.name,
            "task": self.task,
            "periodicity": self.periodicity.value,
            "created_at": self.created_at.isoformat(timespec="seconds"),
            "completions": [done.isoformat(timespec="seconds") for done in self._completions],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Habit:
        """Rebuild a habit from a dictionary produced by ``to_dict``.

        Args:
            data: Dictionary with the keys written by ``to_dict``.

        Returns:
            A new ``Habit`` instance.

        Raises:
            InvalidHabitError: If keys are missing or values have the wrong format.
        """
        try:
            return cls(
                name=data["name"],
                periodicity=data["periodicity"],
                task=data.get("task", ""),
                created_at=datetime.fromisoformat(data["created_at"]),
                completions=[datetime.fromisoformat(item) for item in data["completions"]],
            )
        except (KeyError, TypeError, ValueError) as error:
            raise InvalidHabitError(f"Habit data is incomplete or damaged: {error}") from error

    # ------------------------------------------------------------------ #
    # Helpers and dunder methods
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate_name(name: str) -> str:
        cleaned = (name or "").strip()
        if not cleaned:
            raise InvalidHabitError("A habit needs a name.")
        if len(cleaned) > MAX_NAME_LENGTH:
            raise InvalidHabitError(f"Habit names can be at most {MAX_NAME_LENGTH} characters.")
        return cleaned

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Habit):
            return NotImplemented
        return self.to_dict() == other.to_dict()

    def __repr__(self) -> str:
        return (
            f"Habit(name={self.name!r}, periodicity={self.periodicity.value!r}, "
            f"completions={len(self._completions)})"
        )
