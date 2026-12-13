"""Tests for the HabitManager (collection handling and JSON persistence)."""

import json
from datetime import datetime

import pytest

from habit_tracker.exceptions import (
    AlreadyCompletedError,
    DuplicateHabitError,
    HabitNotFoundError,
    InvalidHabitError,
    StorageError,
)
from habit_tracker.manager import HabitManager
from habit_tracker.periodicity import Periodicity


# ---- first start ------------------------------------------------------- #
def test_first_start_creates_file_with_five_predefined_habits(data_file):
    manager = HabitManager(data_file)
    assert data_file.exists()
    assert len(manager.habits) == 5
    periodicities = {habit.periodicity for habit in manager.habits}
    assert periodicities == {Periodicity.DAILY, Periodicity.WEEKLY}


def test_first_start_without_seeding_is_empty(data_file):
    manager = HabitManager(data_file, seed_if_missing=False)
    assert manager.habits == []
    assert not data_file.exists()


def test_saved_file_has_version_and_habits(manager, data_file):
    content = json.loads(data_file.read_text(encoding="utf-8"))
    assert content["version"] == 1
    assert len(content["habits"]) == 5


# ---- create ------------------------------------------------------------ #
def test_created_habit_is_saved_and_survives_a_restart(manager, data_file):
    manager.create_habit("Stretch", "daily", "Stretch for 10 minutes")
    reloaded = HabitManager(data_file)
    habit = reloaded.get_habit("Stretch")
    assert habit.task == "Stretch for 10 minutes"
    assert habit.periodicity is Periodicity.DAILY


def test_duplicate_names_are_rejected_ignoring_case(manager):
    with pytest.raises(DuplicateHabitError):
        manager.create_habit("  drink WATER ", "daily")


def test_invalid_habit_is_not_saved(manager, data_file):
    with pytest.raises(InvalidHabitError):
        manager.create_habit("Meditate", "monthly")
    assert "Meditate" not in data_file.read_text(encoding="utf-8")


# ---- look-up and delete ------------------------------------------------ #
def test_get_habit_ignores_case(manager):
    assert manager.get_habit("call FAMILY").name == "Call family"


def test_get_unknown_habit_raises(manager):
    with pytest.raises(HabitNotFoundError):
        manager.get_habit("Skydiving")


def test_deleted_habit_is_gone_after_a_restart(manager, data_file):
    manager.delete_habit("Drink water")
    reloaded = HabitManager(data_file)
    assert len(reloaded.habits) == 4
    with pytest.raises(HabitNotFoundError):
        reloaded.get_habit("Drink water")


def test_deleting_unknown_habit_raises(manager):
    with pytest.raises(HabitNotFoundError):
        manager.delete_habit("Skydiving")


def test_habits_property_returns_a_copy(manager):
    manager.habits.clear()
    assert len(manager.habits) == 5


# ---- check off --------------------------------------------------------- #
def test_check_off_is_saved_with_date_and_time(manager, data_file):
    moment = datetime(2026, 12, 7, 9, 30)
    manager.check_off("Study session", at=moment)
    reloaded = HabitManager(data_file)
    assert reloaded.get_habit("Study session").completions[-1] == moment


def test_double_check_off_is_rejected_and_not_saved(manager, data_file):
    # "Call family" was missed in the week of 16-22 Nov 2026, so add it late
    manager.check_off("Call family", at=datetime(2026, 11, 17, 19, 0))
    with pytest.raises(AlreadyCompletedError):
        manager.check_off("Call family", at=datetime(2026, 11, 20, 19, 0))  # same week
    reloaded = HabitManager(data_file)
    assert len(reloaded.get_habit("Call family").completions) == 4


# ---- robustness of the data file -------------------------------------- #
def test_damaged_json_raises_storage_error(data_file):
    data_file.write_text("{ this is not json", encoding="utf-8")
    with pytest.raises(StorageError):
        HabitManager(data_file)


def test_json_with_wrong_structure_raises_storage_error(data_file):
    data_file.write_text(json.dumps({"something": "else"}), encoding="utf-8")
    with pytest.raises(StorageError):
        HabitManager(data_file)


def test_save_leaves_no_temporary_file_behind(manager, data_file):
    manager.create_habit("Stretch", "daily")
    assert not list(data_file.parent.glob("*.tmp"))


def test_save_creates_missing_folders(tmp_path):
    nested = tmp_path / "some" / "folder" / "habits.json"
    HabitManager(nested)
    assert nested.exists()
