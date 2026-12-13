"""Periodicity of a habit and the date maths that belongs to it."""

from __future__ import annotations

from datetime import date, timedelta
from enum import Enum

from habit_tracker.exceptions import InvalidHabitError


class Periodicity(str, Enum):
    """How often a habit has to be completed.

    Each periodicity knows how to map any calendar day to the period it falls
    in. Weekly periods follow ISO 8601 and run from Monday to Sunday.
    """

    DAILY = "daily"
    WEEKLY = "weekly"

    @property
    def length_in_days(self) -> int:
        """Number of days in one period (1 for daily, 7 for weekly)."""
        return 1 if self is Periodicity.DAILY else 7

    def period_start(self, day: date) -> date:
        """Return the first day of the period that contains ``day``.

        Args:
            day: Any calendar date.

        Returns:
            The same day for daily habits, or the Monday of that week for
            weekly habits.
        """
        if self is Periodicity.DAILY:
            return day
        return day - timedelta(days=day.weekday())

    def period_index(self, day: date) -> int:
        """Return a whole number that identifies the period containing ``day``.

        Consecutive periods always have consecutive numbers, which turns streak
        detection into "find runs of consecutive integers".

        Args:
            day: Any calendar date.

        Returns:
            An integer period number.
        """
        # date(1, 1, 1) is a Monday with ordinal 1, so integer division by 7
        # gives every Monday-to-Sunday week its own consecutive number.
        return self.period_start(day).toordinal() // self.length_in_days

    @classmethod
    def parse(cls, value: str | Periodicity) -> Periodicity:
        """Turn user input such as ``"Daily"`` or ``" weekly "`` into a Periodicity.

        Args:
            value: A periodicity name or an existing ``Periodicity``.

        Returns:
            The matching ``Periodicity`` member.

        Raises:
            InvalidHabitError: If the value is not a supported periodicity.
        """
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError:
            allowed = ", ".join(member.value for member in cls)
            raise InvalidHabitError(
                f"Unknown periodicity '{value}'. Use one of: {allowed}."
            ) from None
