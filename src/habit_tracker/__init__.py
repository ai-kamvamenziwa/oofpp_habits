"""Habit Tracker: a command-line habit tracking backend.

The package is split into small modules with one job each:

* ``periodicity`` - the ``Periodicity`` enum and the date maths for periods
* ``habit``       - the ``Habit`` class (one habit and its completion history)
* ``manager``     - the ``HabitManager`` class (collection + JSON persistence)
* ``analytics``   - pure functions that analyse habits (functional programming)
* ``sample_data`` - the five predefined habits with four weeks of example data
* ``cli``         - the interactive command-line menu
* ``exceptions``  - the custom error types used across the package
"""

from habit_tracker.habit import Habit
from habit_tracker.manager import HabitManager
from habit_tracker.periodicity import Periodicity

__all__ = ["Habit", "HabitManager", "Periodicity"]
__version__ = "1.0.0"
