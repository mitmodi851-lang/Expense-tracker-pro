import contextlib
import io
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from expense_tracker.cli import main
from expense_tracker.exceptions import ExpenseNotFoundError, StorageError
from expense_tracker.reports import totals_by_category
from expense_tracker.storage import ExpenseStorage


def run(*argv):
    """Run the CLI and return (exit_code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:  # argparse usage errors
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.file = self.dir / "data.json"


class StorageTests(TempDirCase):
    def test_missing_file_is_empty(self):
        self.assertEqual(ExpenseStorage(self.file).load(), [])

    def test_add_and_delete(self):
        s = ExpenseStorage(self.file)
        a = s.add(Decimal("5.00"), "food", "", date(2024, 1, 1))
        b = s.add(Decimal("7.50"), "travel", "bus", date(2024, 1, 2))
        self.assertEqual((a.id, b.id), (1, 2))
        s.delete(1)
        self.assertEqual([e.id for e in s.load()], [2])
        self.assertEqual(s.add(Decimal("1.00"), "x", "", date(2024, 1, 3)).id, 3)

    def test_delete_missing(self):
        with self.assertRaises(ExpenseNotFoundError):
            ExpenseStorage(self.file).delete(99)

    def test_corrupt_json(self):
        self.file.write_text("{not json")
        with self.assertRaises(StorageError):
            ExpenseStorage(self.file).load()

    def test_bad_record(self):
        self.file.write_text('[{"id": 1}]')
        with self.assertRaises(StorageError):
            ExpenseStorage(self.file).load()


class CliTests(TempDirCase):
    def cli(self, *argv):
        return run("--file", str(self.file), *argv)

    def test_add_list_summary(self):
        self.assertEqual(self.cli("add", "120.50", "Food", "-d", "lunch", "--date", "2024-03-05")[0], 0)
        self.cli("add", "30", "travel", "--date", "2024-03-06")
        self.cli("add", "10", "food", "--date", "2024-04-01")

        code, out, _ = self.cli("list", "-m", "2024-03")
        self.assertEqual(code, 0)
        self.assertIn("lunch", out)
        self.assertIn("2 expense(s), total: 150.50", out)

        code, out, _ = self.cli("summary")
        self.assertIn("Grand total: 160.50", out)

    def test_validation_errors_exit_nonzero(self):
        code, _, err = self.cli("add", "-5", "food")
        self.assertEqual(code, 2)
        code, _, err = self.cli("add", "5", "food", "--date", "not-a-date")
        self.assertEqual(code, 2)
        self.assertIn("YYYY-MM-DD", err)

    def test_delete_flow(self):
        self.cli("add", "5", "food")
        code, out, _ = self.cli("delete", "1", "--yes")
        self.assertEqual(code, 0)
        code, _, err = self.cli("delete", "1", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("No expense found", err)

    def test_corrupt_file_reports_error(self):
        self.file.write_text("garbage")
        code, _, err = self.cli("list")
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)

    def test_bad_date_range(self):
        code, _, err = self.cli("list", "--from", "2024-05-01", "--to", "2024-01-01")
        self.assertEqual(code, 1)

    def test_export_csv_neutralises_formulas(self):
        self.cli("add", "5", "food", "-d", "=HYPERLINK(1)", "--date", "2024-01-01")
        out_csv = self.dir / "out.csv"
        self.assertEqual(self.cli("export", str(out_csv))[0], 0)
        text = out_csv.read_text()
        self.assertIn("'=HYPERLINK(1)", text)
        self.assertTrue(text.startswith("id,date,category,amount,description"))

    def test_export_to_bad_path(self):
        code, _, err = self.cli("export", str(self.dir / "nope" / "x.csv"))
        self.assertEqual(code, 1)


class ReportTests(unittest.TestCase):
    def test_totals_sorted(self):
        from expense_tracker.models import Expense
        items = [
            Expense(1, Decimal("5"), "a", "", date(2024, 1, 1)),
            Expense(2, Decimal("9"), "b", "", date(2024, 1, 1)),
            Expense(3, Decimal("1"), "a", "", date(2024, 1, 1)),
        ]
        self.assertEqual(list(totals_by_category(items)), ["b", "a"])


if __name__ == "__main__":
    unittest.main()
