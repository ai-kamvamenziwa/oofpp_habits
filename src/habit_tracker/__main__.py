"""Entry point: ``python -m habit_tracker`` or the ``habit-tracker`` command."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from habit_tracker.cli import HabitCLI
from habit_tracker.exceptions import StorageError
from habit_tracker.manager import DEFAULT_DATA_FILE, HabitManager


def build_parser() -> argparse.ArgumentParser:
    """Create the parser for the command-line options."""
    parser = argparse.ArgumentParser(
        prog="habit-tracker",
        description="Track daily and weekly habits and analyse your streaks.",
    )
    parser.add_argument(
        "--data",
        default=str(DEFAULT_DATA_FILE),
        help="path to the JSON data file (default: data/habits.json)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="delete all saved habits and restore the 5 predefined habits with 4 weeks of sample data",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Start the habit tracker and return the exit code."""
    args = build_parser().parse_args(argv)
    data_file = Path(args.data)

    if args.reset:
        # Removing the file makes the manager start fresh with the sample data.
        data_file.unlink(missing_ok=True)
        print("Sample data restored.")

    try:
        manager = HabitManager(data_file, seed_if_missing=True)
    except StorageError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    HabitCLI(manager).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
