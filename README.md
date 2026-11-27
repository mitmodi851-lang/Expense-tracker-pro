# Expense Tracker CLI

A dependency-free Python command-line app for recording and summarising expenses.
Built to demonstrate clean module structure, input validation and robust exception handling.

## Features

- `add`, `list`, `delete`, `summary` and `export` (CSV) commands
- Filter by category, month (`YYYY-MM`) or date range
- Money handled with `Decimal` (no floating-point rounding errors)
- Strict validation: positive amounts with max 2 decimals, real calendar dates, no future dates, safe category names
- Custom exceptions, friendly error messages and meaningful exit codes (no raw tracebacks)
- Atomic JSON writes, so a crash can't corrupt your data file
- CSV export neutralises spreadsheet formula injection
- Unit tests with the standard library only

## Install

Requires Python 3.9+.

```bash
git clone https://github.com/<your-username>/expense-tracker-cli.git
cd expense-tracker-cli
pip install .            # installs the `expense-tracker` command
# or run without installing:
python -m expense_tracker --help
```

## Usage

```bash
expense-tracker add 250 food -d "Team lunch"            # date defaults to today
expense-tracker add 1200.75 transport --date 2026-11-22
expense-tracker list                                    # all expenses
expense-tracker list -c food --sort amount --desc
expense-tracker list --from 2026-11-01 --to 2026-11-30
expense-tracker summary -m 2026-11                      # totals per category
expense-tracker delete 3                                # asks for confirmation
expense-tracker delete 3 --yes
expense-tracker export november.csv -m 2026-11
```

Example output:

```
$ expense-tracker summary -m 2026-11
Category      Total  Share
---------  --------  -----
transport  1,200.75   82.8% ################
food         250.00   17.2% ###

Grand total: 1,450.75
```

Data is stored in `~/.expense_tracker/expenses.json`. Override with `--file PATH`
or the `EXPENSE_TRACKER_FILE` environment variable.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Application error (bad data file, expense not found, write failure, ...) |
| 2 | Invalid command-line input |
| 130 | Interrupted (Ctrl+C) |

## Project structure

```
expense_tracker/
  cli.py          argparse setup and command handlers
  validators.py   input validation (raises ValidationError)
  models.py       Expense dataclass + (de)serialisation
  storage.py      JSON persistence with atomic writes
  reports.py      filtering, sorting, summaries, table/CSV output
  exceptions.py   custom exception hierarchy
tests/            unittest suite
```

## Run the tests

```bash
python -m unittest discover -v
```

## License

MIT
