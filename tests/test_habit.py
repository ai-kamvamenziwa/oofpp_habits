from src.habit import Habit

def test_habit_creation():
    habit = habit("Workout", "daily")
    assert habit.name == "Workout"
    assert habit.periodicity == "daily"
    assert len(habit.completion_dates) == 0

def test_check_off():
    habit = habit("Read", "daily")
    habit.check_off()
    assert len(habit.completion_dates) == 1