"""JSON file persistence with safe (atomic) writes."""

import json
import os
import tempfile
from pathlib import Path

from .exceptions import ExpenseNotFoundError, StorageError
from .models import Expense


def default_data_path() -> Path:
    """Use $EXPENSE_TRACKER_FILE if set, otherwise ~/.expense_tracker/expenses.json."""
    override = os.environ.get("EXPENSE_TRACKER_FILE")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".expense_tracker" / "expenses.json"


class ExpenseStorage:
    def __init__(self, path=None):
        self.path = Path(path).expanduser() if path else default_data_path()

    def load(self) -> list:
        """Return all expenses. A missing or empty file means no expenses yet."""
        if not self.path.exists():
            return []
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(f"Cannot read {self.path}: {exc.strerror or exc}") from exc

        if not raw.strip():
            return []
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"{self.path} is not valid JSON ({exc}). Fix or delete the file."
            ) from exc
        if not isinstance(data, list):
            raise StorageError(f"{self.path} has an unexpected format (expected a list).")
        return [Expense.from_dict(item) for item in data]

    def save(self, expenses) -> None:
        """Write atomically: write a temp file, then replace the real one."""
        tmp_path = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_path = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump([e.to_dict() for e in expenses], handle, indent=2)
            os.replace(tmp_path, self.path)
        except OSError as exc:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise StorageError(f"Cannot write {self.path}: {exc.strerror or exc}") from exc

    def add(self, amount, category, description, date) -> Expense:
        expenses = self.load()
        new_id = max((e.id for e in expenses), default=0) + 1
        expense = Expense(new_id, amount, category, description, date)
        expenses.append(expense)
        self.save(expenses)
        return expense

    def delete(self, expense_id: int) -> Expense:
        expenses = self.load()
        for expense in expenses:
            if expense.id == expense_id:
                expenses.remove(expense)
                self.save(expenses)
                return expense
        raise ExpenseNotFoundError(f"No expense found with ID {expense_id}.")
