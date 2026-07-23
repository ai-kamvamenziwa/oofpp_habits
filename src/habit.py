# src/habit.py
from datetime import datetime

class Habit:
    """
    Represents a habit with a defined periodicity
    """
    def __init__(self, name: str, periodicity: str):
        self.name = name
        self.periodicity = periodicity.lower() # daily or weekly
        self.creation_date = datetime.now()
        self.completion_dates = []

    def complete(self):
        """Mark the habit as completed for today"""
        today = datetime.now().date()
        if today not in self.completion_dates:
            self.completion_dates.append(today)
        else:
            print(f"Habit '{self.name}' already completed today.")

    def show(self):
        """Display habit info"""
        print(f"Habit: {self.name}")
        print(f"Periodicity: {self.periodicity}")
        print(f"Created: {self.creation_date.strftime('%Y-%m-%d')}")
        print(f"Completions: {self.completion_dates}")
