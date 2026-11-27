"""Data model for a single expense."""

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .exceptions import StorageError


@dataclass(frozen=True)
class Expense:
    id: int
    amount: Decimal
    category: str
    description: str
    date: dt.date

    def to_dict(self) -> dict:
        """Serialise to JSON-safe types (Decimal and date become strings)."""
        return {
            "id": self.id,
            "amount": str(self.amount),
            "category": self.category,
            "description": self.description,
            "date": self.date.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Expense":
        """Rebuild an Expense from stored data, raising StorageError if malformed."""
        try:
            return cls(
                id=int(data["id"]),
                amount=Decimal(data["amount"]),
                category=str(data["category"]),
                description=str(data.get("description", "")),
                date=dt.date.fromisoformat(data["date"]),
            )
        except (KeyError, TypeError, ValueError, InvalidOperation, AttributeError) as exc:
            raise StorageError(f"Corrupt expense record {data!r}: {exc}") from exc
