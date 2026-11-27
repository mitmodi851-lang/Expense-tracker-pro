"""Filtering, summarising, formatting and CSV export."""

import csv
from decimal import Decimal

from .exceptions import StorageError, ValidationError

_FORMULA_PREFIXES = ("=", "+", "-", "@")


def format_money(amount: Decimal) -> str:
    return f"{amount:,.2f}"


def filter_expenses(expenses, category=None, month=None, start=None, end=None) -> list:
    if start and end and start > end:
        raise ValidationError("--from date must not be after --to date.")
    result = []
    for e in expenses:
        if category and e.category != category:
            continue
        if month and e.date.strftime("%Y-%m") != month:
            continue
        if start and e.date < start:
            continue
        if end and e.date > end:
            continue
        result.append(e)
    return result


def sort_expenses(expenses, key="date", descending=False) -> list:
    keys = {
        "date": lambda e: (e.date, e.id),
        "amount": lambda e: (e.amount, e.id),
        "category": lambda e: (e.category, e.date, e.id),
    }
    return sorted(expenses, key=keys[key], reverse=descending)


def total_amount(expenses) -> Decimal:
    return sum((e.amount for e in expenses), Decimal("0.00"))


def totals_by_category(expenses) -> dict:
    """Return {category: total}, largest first."""
    totals = {}
    for e in expenses:
        totals[e.category] = totals.get(e.category, Decimal("0.00")) + e.amount
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def format_table(expenses) -> str:
    if not expenses:
        return "No expenses found."
    headers = ("ID", "Date", "Category", "Amount", "Description")
    rows = [
        (str(e.id), e.date.isoformat(), e.category, format_money(e.amount), e.description)
        for e in expenses
    ]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]

    def fmt(row):
        cells = [
            cell.rjust(widths[i]) if i in (0, 3) else cell.ljust(widths[i])
            for i, cell in enumerate(row)
        ]
        return "  ".join(cells).rstrip()

    lines = [fmt(headers), "  ".join("-" * w for w in widths)]
    lines += [fmt(r) for r in rows]
    lines.append("")
    lines.append(f"{len(rows)} expense(s), total: {format_money(total_amount(expenses))}")
    return "\n".join(lines)


def format_summary(expenses) -> str:
    if not expenses:
        return "No expenses found."
    totals = totals_by_category(expenses)
    grand_total = total_amount(expenses)
    name_w = max(len("Category"), *(len(c) for c in totals))
    amt_w = max(len("Total"), *(len(format_money(v)) for v in totals.values()))

    lines = [f"{'Category'.ljust(name_w)}  {'Total'.rjust(amt_w)}  Share"]
    lines.append(f"{'-' * name_w}  {'-' * amt_w}  -----")
    for category, amount in totals.items():
        pct = amount / grand_total * 100
        bar = "#" * int(pct // 5)
        lines.append(
            f"{category.ljust(name_w)}  {format_money(amount).rjust(amt_w)}  "
            f"{pct:5.1f}% {bar}"
        )
    lines.append("")
    lines.append(f"Grand total: {format_money(grand_total)}")
    return "\n".join(lines)


def _safe_cell(text: str) -> str:
    """Stop spreadsheet apps from running text such as '=SUM(...)' as a formula."""
    return "'" + text if text.startswith(_FORMULA_PREFIXES) else text


def export_csv(expenses, path) -> int:
    """Write expenses to a CSV file. Returns the number of rows written."""
    try:
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["id", "date", "category", "amount", "description"])
            for e in expenses:
                writer.writerow(
                    [e.id, e.date.isoformat(), e.category, e.amount, _safe_cell(e.description)]
                )
    except OSError as exc:
        raise StorageError(f"Cannot write {path}: {exc.strerror or exc}") from exc
    return len(expenses)
