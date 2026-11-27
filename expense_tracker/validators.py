"""Input validation. Every function returns a cleaned value or raises ValidationError."""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .exceptions import ValidationError

MAX_AMOUNT = Decimal("1000000")
MAX_DESCRIPTION_LENGTH = 100
_CATEGORY_RE = re.compile(r"^[a-z0-9][a-z0-9 _-]{0,29}$")


def validate_amount(value) -> Decimal:
    """Return a positive Decimal with at most 2 decimal places."""
    try:
        amount = Decimal(str(value).strip())
    except InvalidOperation:
        raise ValidationError(f"'{value}' is not a valid number.") from None

    if not amount.is_finite():
        raise ValidationError(f"'{value}' is not a valid number.")
    if amount <= 0:
        raise ValidationError("Amount must be greater than zero.")
    if amount > MAX_AMOUNT:
        raise ValidationError(f"Amount must not exceed {MAX_AMOUNT:,}.")
    if amount.as_tuple().exponent < -2:
        raise ValidationError("Amount can have at most 2 decimal places.")
    return amount.quantize(Decimal("0.01"))


def validate_category(value) -> str:
    """Return a normalised (lower-case) category name, 1-30 chars."""
    category = " ".join(str(value).split()).lower()
    if not _CATEGORY_RE.match(category):
        raise ValidationError(
            "Category must be 1-30 characters: letters, numbers, spaces, '-' or '_', "
            "and must start with a letter or number."
        )
    return category


def validate_description(value) -> str:
    """Return a trimmed description of at most 100 characters (may be empty)."""
    description = " ".join(str(value or "").split())
    if len(description) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(
            f"Description must be at most {MAX_DESCRIPTION_LENGTH} characters "
            f"(got {len(description)})."
        )
    return description


def validate_date(value, allow_future: bool = False) -> date:
    """Parse a YYYY-MM-DD string into a date."""
    try:
        parsed = datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(
            f"'{value}' is not a valid date. Use the format YYYY-MM-DD."
        ) from None
    if not allow_future and parsed > date.today():
        raise ValidationError("Date cannot be in the future.")
    return parsed


def validate_filter_date(value) -> date:
    """Like validate_date, but future dates are fine (used for --from/--to)."""
    return validate_date(value, allow_future=True)


def validate_month(value) -> str:
    """Validate a YYYY-MM string and return it unchanged."""
    text = str(value).strip()
    try:
        datetime.strptime(text, "%Y-%m")
    except ValueError:
        raise ValidationError(
            f"'{value}' is not a valid month. Use the format YYYY-MM."
        ) from None
    return text


def validate_expense_id(value) -> int:
    """Return a positive integer ID."""
    try:
        expense_id = int(str(value).strip())
    except ValueError:
        raise ValidationError(f"'{value}' is not a valid expense ID.") from None
    if expense_id < 1:
        raise ValidationError("Expense ID must be a positive number.")
    return expense_id
