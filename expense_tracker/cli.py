"""Command-line interface: argument parsing and command handlers."""

import argparse
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .exceptions import ExpenseTrackerError, ValidationError
from .reports import (
    export_csv,
    filter_expenses,
    format_money,
    format_summary,
    format_table,
    sort_expenses,
)
from .storage import ExpenseStorage
from .validators import (
    validate_amount,
    validate_category,
    validate_date,
    validate_description,
    validate_expense_id,
    validate_filter_date,
    validate_month,
)


def _argtype(validator):
    """Adapt a validator so argparse shows its message as a normal usage error."""

    def wrapper(value):
        try:
            return validator(value)
        except ValidationError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from None

    wrapper.__name__ = validator.__name__
    return wrapper


def _add_filter_args(parser):
    parser.add_argument("-c", "--category", type=_argtype(validate_category))
    parser.add_argument("-m", "--month", type=_argtype(validate_month), help="YYYY-MM")
    parser.add_argument("--from", dest="start", type=_argtype(validate_filter_date),
                        metavar="DATE", help="earliest date (YYYY-MM-DD)")
    parser.add_argument("--to", dest="end", type=_argtype(validate_filter_date),
                        metavar="DATE", help="latest date (YYYY-MM-DD)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker", description="Track and summarise your expenses."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--file", type=Path, metavar="PATH",
                        help="data file (default: ~/.expense_tracker/expenses.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="record a new expense")
    p_add.add_argument("amount", type=_argtype(validate_amount))
    p_add.add_argument("category", type=_argtype(validate_category))
    p_add.add_argument("-d", "--description", type=_argtype(validate_description), default="")
    p_add.add_argument("--date", type=_argtype(validate_date), default=date.today(),
                       help="YYYY-MM-DD (default: today)")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="list expenses")
    _add_filter_args(p_list)
    p_list.add_argument("--sort", choices=["date", "amount", "category"], default="date")
    p_list.add_argument("--desc", action="store_true", help="sort descending")
    p_list.set_defaults(func=cmd_list)

    p_del = sub.add_parser("delete", help="delete an expense by ID")
    p_del.add_argument("id", type=_argtype(validate_expense_id))
    p_del.add_argument("-y", "--yes", action="store_true", help="skip confirmation")
    p_del.set_defaults(func=cmd_delete)

    p_sum = sub.add_parser("summary", help="totals per category")
    _add_filter_args(p_sum)
    p_sum.set_defaults(func=cmd_summary)

    p_exp = sub.add_parser("export", help="export expenses to a CSV file")
    p_exp.add_argument("output", type=Path, help="destination .csv file")
    _add_filter_args(p_exp)
    p_exp.set_defaults(func=cmd_export)

    return parser


def _filtered(args, storage):
    return filter_expenses(
        storage.load(), category=args.category, month=args.month,
        start=args.start, end=args.end,
    )


def cmd_add(args, storage) -> int:
    e = storage.add(args.amount, args.category, args.description, args.date)
    print(f"Added #{e.id}: {format_money(e.amount)} on '{e.category}' ({e.date.isoformat()})")
    return 0


def cmd_list(args, storage) -> int:
    expenses = sort_expenses(_filtered(args, storage), args.sort, args.desc)
    print(format_table(expenses))
    return 0


def cmd_delete(args, storage) -> int:
    if not args.yes:
        try:
            answer = input(f"Delete expense #{args.id}? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            print("Cancelled.")
            return 0
    e = storage.delete(args.id)
    print(f"Deleted #{e.id}: {format_money(e.amount)} on '{e.category}'")
    return 0


def cmd_summary(args, storage) -> int:
    print(format_summary(_filtered(args, storage)))
    return 0


def cmd_export(args, storage) -> int:
    expenses = sort_expenses(_filtered(args, storage))
    count = export_csv(expenses, args.output)
    print(f"Exported {count} expense(s) to {args.output}")
    return 0


def main(argv=None) -> int:
    """Entry point. Returns a process exit code instead of raising."""
    args = build_parser().parse_args(argv)
    storage = ExpenseStorage(args.file)
    try:
        return args.func(args, storage)
    except ExpenseTrackerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as exc:  # last-resort safety net: no raw tracebacks for users
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 2
