"""Command-line contract for KilnFit."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from kilnfit import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the stable public argument parser."""
    parser = argparse.ArgumentParser(
        prog="kilnfit",
        description="Plan conservative pottery kiln loads and firing calendars.",
    )
    parser.add_argument("--version", action="version", version=f"kilnfit {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    plan = subparsers.add_parser("plan", help="create a candidate kiln-load packet")
    plan.add_argument("--kiln", type=Path, required=True, help="kiln JSON profile")
    plan.add_argument("--wares", type=Path, required=True, help="ware queue CSV")
    plan.add_argument("--out", type=Path, required=True, help="output directory")
    plan.add_argument(
        "--replace",
        action="store_true",
        help="replace only known KilnFit-generated files",
    )

    validate = subparsers.add_parser("validate", help="validate a generated plan receipt")
    validate.add_argument("plan", type=Path, help="path to plan.json")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a documented process exit code."""
    parser = build_parser()
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        parser.print_usage(sys.stderr)
        return 2

    try:
        args = parser.parse_args(arguments)
    except SystemExit as error:
        return int(error.code or 0)

    if args.command in {"plan", "validate"}:
        parser.error(f"{args.command} is not implemented yet")
    return 2
