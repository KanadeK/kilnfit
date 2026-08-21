from __future__ import annotations

from pathlib import Path

from kilnfit.cli import build_parser, main


def test_version_prints_package_version(capsys: object) -> None:
    exit_code = main(["--version"])

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert exit_code == 0
    assert captured.out == "kilnfit 0.1.0\n"
    assert captured.err == ""


def test_parser_accepts_complete_plan_contract() -> None:
    args = build_parser().parse_args(
        [
            "plan",
            "--kiln",
            "kiln.json",
            "--wares",
            "wares.csv",
            "--out",
            "packet",
            "--replace",
        ]
    )

    assert args.command == "plan"
    assert str(args.kiln) == "kiln.json"
    assert str(args.wares) == "wares.csv"
    assert str(args.out) == "packet"
    assert args.replace is True


def test_parser_accepts_validate_contract() -> None:
    args = build_parser().parse_args(["validate", "packet/plan.json"])

    assert args.command == "validate"
    assert args.plan == Path("packet/plan.json")


def test_missing_command_returns_usage_error(capsys: object) -> None:
    exit_code = main([])

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert exit_code == 2
    assert "usage:" in captured.err
