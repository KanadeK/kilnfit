"""Command-line contract for KilnFit."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from kilnfit import __version__
from kilnfit.input import InputError, load_inputs
from kilnfit.planner import plan_loads
from kilnfit.render import render_packet
from kilnfit.validation import PlanValidationError, validate_plan_file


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

    if args.command == "plan":
        try:
            inputs = load_inputs(args.kiln, args.wares)
            plan = plan_loads(inputs)
            render_packet(inputs, plan, args.out, replace=args.replace)
            validate_plan_file(args.out / "plan.json")
        except PlanValidationError as error:
            print(f"internal invariant failed: {error}", file=sys.stderr)
            return 4
        except (InputError, OSError, UnicodeError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2

        placed = plan.requested_units - len(plan.unplaced)
        print(
            f"planned: {plan.requested_units} requested, {placed} placed, "
            f"{len(plan.unplaced)} unplaced, {len(plan.loads)} loads"
        )
        print(f"packet: {args.out.resolve()}")
        return 3 if plan.unplaced else 0

    if args.command == "validate":
        try:
            summary = validate_plan_file(args.plan)
        except (PlanValidationError, OSError, UnicodeError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        print(
            f"valid: {summary.placed_units} placed, {summary.unplaced_units} unplaced, "
            f"{summary.loads} loads"
        )
        return 0

    return 2
