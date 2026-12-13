"""Custom exceptions for the habit tracker.

Every error raised on purpose by the package inherits from
``HabitTrackerError``. The CLI catches that one base class and shows the
message to the user, so a wrong input never crashes the program.
"""


class HabitTrackerError(Exception):
    """Base class for all expected errors in the habit tracker."""


class InvalidHabitError(HabitTrackerError):
    """Raised when a habit is created with invalid values (e.g. an empty name)."""


class DuplicateHabitError(HabitTrackerError):
    """Raised when a habit with the same name already exists."""


class HabitNotFoundError(HabitTrackerError):
    """Raised when no habit with the requested name exists."""


class AlreadyCompletedError(HabitTrackerError):
    """Raised when a habit is checked off twice in the same period."""


class InvalidCompletionError(HabitTrackerError):
    """Raised when a check-off time is in the future or before the habit existed."""


class StorageError(HabitTrackerError):
    """Raised when the JSON data file cannot be read or is damaged."""
