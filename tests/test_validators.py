import unittest
from datetime import date, timedelta
from decimal import Decimal

from expense_tracker.exceptions import ValidationError
from expense_tracker.validators import (
    validate_amount, validate_category, validate_date, validate_description,
    validate_expense_id, validate_month,
)


class AmountTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_amount("12.5"), Decimal("12.50"))
        self.assertEqual(validate_amount("100"), Decimal("100.00"))

    def test_invalid(self):
        for bad in ["abc", "", "0", "-5", "1.234", "NaN", "inf", "1e9", "2000000"]:
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                validate_amount(bad)


class CategoryTests(unittest.TestCase):
    def test_normalises(self):
        self.assertEqual(validate_category("  Eating   Out "), "eating out")

    def test_invalid(self):
        for bad in ["", "   ", "-food", "a" * 31, "food;rm", "=cmd"]:
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                validate_category(bad)


class DateTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_date("2024-02-29"), date(2024, 2, 29))

    def test_invalid_format_and_values(self):
        for bad in ["29/02/2024", "2023-02-29", "tomorrow", ""]:
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                validate_date(bad)

    def test_future_rejected(self):
        with self.assertRaises(ValidationError):
            validate_date((date.today() + timedelta(days=1)).isoformat())


class MiscTests(unittest.TestCase):
    def test_description_length(self):
        self.assertEqual(validate_description("  hi   there "), "hi there")
        with self.assertRaises(ValidationError):
            validate_description("x" * 101)

    def test_month(self):
        self.assertEqual(validate_month("2024-05"), "2024-05")
        with self.assertRaises(ValidationError):
            validate_month("2024-13")

    def test_expense_id(self):
        self.assertEqual(validate_expense_id("7"), 7)
        for bad in ["0", "-1", "x"]:
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                validate_expense_id(bad)


if __name__ == "__main__":
    unittest.main()
