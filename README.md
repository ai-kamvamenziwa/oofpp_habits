# Habit Tracker (OOFPP Portfolio Project)

A command-line habit tracker written in Python. It lets you create daily and
weekly habits, check them off, keep track of your streaks and find out which
habits you struggle with. Habits are modelled with **object-oriented
programming**; all analysis is done with **functional programming**.

Built for the IU course *Object Oriented and Functional Programming with
Python* (DLBDSOOFPP01) by Kamva Menziwa.

![Main menu](docs/screenshots/cli_menu.png)

---

## Contents

1. [Features](#features)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [Running the app](#running-the-app)
5. [How to use it](#how-to-use-it)
6. [Predefined habits and sample data](#predefined-habits-and-sample-data)
7. [How streaks are counted](#how-streaks-are-counted)
8. [Running the tests](#running-the-tests)
9. [Project structure](#project-structure)
10. [Design](#design)

---

## Features

- Create habits with a name, a task description and a periodicity (**daily** or **weekly**)
- Check off a habit at any time; the date and time are recorded
- Delete habits (with a confirmation step)
- Overview table with current streak, longest streak and whether the habit is done for the current day/week
- Analytics module (functional programming):
  - list of all currently tracked habits
  - list of all habits with the same periodicity
  - longest run streak of all habits
  - longest run streak of a given habit
  - extra: which habits you struggled with most in the last 4 weeks
- 5 predefined habits with 4 weeks of example data
- Data saved automatically to a JSON file after every change
- 104 unit tests (pytest)

## Requirements

- Python **3.9 or newer** (tests pass on 3.9, 3.10, 3.11, 3.12 and 3.13)
- macOS, Linux or Windows
- A normal terminal (macOS Terminal, VS Code terminal, Windows Terminal). The
  arrow-key menus do not work inside some IDE "Run" output panels.

Third-party packages (installed in step 3 below):

| Package | Why |
|---|---|
| `questionary` | arrow-key menus for the CLI |
| `pytest` | unit tests |

## Installation

```bash
# 1. Get the code
git clone https://github.com/ai-kamvamenziwa/oofpp_habits.git
cd oofpp_habits

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install everything (dependencies + this project)
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` also installs the project itself in editable mode
(`-e .`), which creates the `habit-tracker` command.

## Running the app

Run these commands from the project folder with the virtual environment active:

```bash
habit-tracker
```

or, equivalently:

```bash
python -m habit_tracker
```

Options:

| Option | Effect |
|---|---|
| `--data PATH` | use a different data file (default: `data/habits.json`) |
| `--reset` | delete all saved habits and restore the 5 predefined habits with fresh sample data |
| `--help` | show all options |

On the very first start, `data/habits.json` does not exist yet. The app then
creates it and fills it with the predefined habits, so every feature can be
tried right away.

## How to use it

Move through the menus with the **arrow keys** and confirm with **Enter**.
`Ctrl+C` cancels the current question and takes you back (in the main menu it closes the app).

### Create a new habit

1. Choose **Create a new habit**
2. Type a name (e.g. `Stretch`), must be unique, max. 40 characters
3. Optionally describe the task (e.g. `Stretch for 10 minutes after waking up`)
4. Choose `daily` or `weekly`

The habit is saved immediately.

### Complete a task (check off a habit)

1. Choose **Check off a habit**
2. Pick the habit you completed

Only habits that are still **open** for the current period are shown. A daily
habit can be checked off once per calendar day, a weekly habit once per
calendar week (Monday to Sunday). The exact date and time are stored.

![Check off and create](docs/screenshots/cli_checkoff_create.png)

### See your habits

**Show my habits** prints a table with each habit's periodicity, current
streak, longest streak and whether it is `done` or still `open` this period.

![Show habits](docs/screenshots/cli_show_habits.png)

### Delete a habit

Choose **Delete a habit**, pick the habit and confirm. Its whole history is removed.

### Analyse your habits

**Analyse my habits** opens the analytics menu:

![Analytics](docs/screenshots/cli_analytics.png)

### Using the classes from Python

The backend can also be used without the CLI:

```python
from habit_tracker import HabitManager
from habit_tracker import analytics

manager = HabitManager("data/habits.json")
manager.create_habit("Stretch", "daily", "Stretch for 10 minutes")
manager.check_off("Stretch")

print(analytics.list_all_habits(manager.habits))
print(analytics.longest_streak_overall(manager.habits))
```

## Predefined habits and sample data

| Habit | Task | Periodicity | Example data |
|---|---|---|---|
| Drink water | Drink 2 litres of water over the day | daily | missed 2 of 28 days |
| Study session | Study for at least 1 hour for IU coursework | daily | done all 28 days |
| Practise German | Practise German for 15 minutes | daily | missed 9 of 28 days |
| Plan content | Plan next week's content and posting schedule | weekly | done all 4 weeks |
| Call family | Have a proper phone call with family back home | weekly | missed 1 of 4 weeks |

The data is generated by `src/habit_tracker/sample_data.py` from fixed
patterns (no randomness). When the app starts for the first time, the 4 weeks
end **yesterday**, so today's check-offs are still open. The tests use the
same function with a fixed end date (Sunday 6 Dec 2026) as their **test
fixture**, so the expected results never change:

| Habit | Longest streak | Current streak (on 7 Dec 2026) |
|---|---|---|
| Drink water | 10 days | 7 days |
| Study session | 28 days | 28 days |
| Practise German | 4 days | 2 days |
| Plan content | 4 weeks | 4 weeks |
| Call family | 2 weeks | 2 weeks |

## How streaks are counted

- A **period** is one calendar day (daily) or one Monday-to-Sunday week (weekly).
- A habit is **broken** when a whole period passes without a check-off.
- A **streak** is the number of periods in a row in which the habit was checked off.
- The period that is **still running** is not judged yet. Not having done
  your habit *today* does not break your streak, because the day is not over.
  A check-off today is added to the streak once today is over. The column
  *This period* shows whether the running period is already done.

This "window" rule keeps streaks stable during the day and means a streak
only breaks when a period has really been missed.

## Running the tests

```bash
pytest            # all 104 tests
pytest -v         # one line per test
```

![Test results](docs/screenshots/tests_summary.png)

| Test file | What it checks |
|---|---|
| `test_habit.py` | creating habits, check-off rules (no doubles per period, no future dates), serialisation |
| `test_periodicity.py` | day/week maths, ISO weeks across New Year, input parsing |
| `test_manager.py` | create/delete/check-off, saving and reloading, damaged JSON files |
| `test_analytics.py` | every analytics function against the known sample data, the window rule, purity |
| `test_sample_data.py` | 5 habits, 4 weeks of data, one completion per period, deterministic data |
| `test_cli.py` | the text formatting used by the CLI and the start-up error handling |

The tests never touch `data/habits.json`; they use temporary files.

<details>
<summary>Detailed analytics test run</summary>

![Analytics tests](docs/screenshots/tests_analytics_verbose.png)

</details>

## Project structure

```
oofpp_habits/
├── src/habit_tracker/       # application code (one job per module)
│   ├── __init__.py
│   ├── __main__.py          # entry point and command-line options
│   ├── cli.py               # interactive menus (questionary)
│   ├── habit.py             # Habit class
│   ├── manager.py           # HabitManager class (collection + JSON file)
│   ├── analytics.py         # pure analytics functions
│   ├── periodicity.py       # Periodicity enum (daily/weekly date maths)
│   ├── sample_data.py       # 5 predefined habits + 4 weeks of data
│   └── exceptions.py        # custom error types
├── tests/                   # pytest test suite
├── data/                    # habits.json is created here (not committed)
├── docs/                    # diagrams and screenshots used in this README
├── pyproject.toml           # package metadata, `habit-tracker` command, pytest settings
├── requirements.txt         # pip install -r requirements.txt
├── .gitignore
└── README.md
```

## Design

![UML class diagram](docs/uml_class_diagram.png)

- **`Habit`** (OOP) stores one habit: name, task, periodicity, creation time
  and the list of completion times. It enforces the rules for checking off
  (one per period, not in the future, not before the habit existed).
- **`Periodicity`** (enum) turns any date into a period number. Consecutive
  days or weeks get consecutive numbers, which makes streak detection simple.
- **`HabitManager`** (OOP) holds all habits, looks them up by name and is
  the only part that reads and writes `habits.json`. Every change is saved
  straight away using an atomic write (temporary file + replace), so the file
  is never left half-written.
- **`analytics`** (functional) contains only pure functions. They take
  habits as input, never change them and return new values built with
  `map`, `filter`, `sorted`, `max` and `itertools.groupby`.
- **`cli`** connects the user to the manager and the analytics functions.

The user flow:

![User flow](docs/user_flow.png)

### Data format

```json
{
  "version": 1,
  "habits": [
    {
      "name": "Drink water",
      "task": "Drink 2 litres of water over the day",
      "periodicity": "daily",
      "created_at": "2026-11-09T07:00:00",
      "completions": ["2026-11-09T20:30:00", "2026-11-10T20:43:00"]
    }
  ]
}
```

All times use the ISO 8601 format and the computer's local time.

---

Kamva Menziwa, IU International University of Applied Sciences, 2026
