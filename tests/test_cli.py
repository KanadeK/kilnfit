from __future__ import annotations

from pathlib import Path

import pytest

from kilnfit.cli import build_parser, main

EXAMPLES = Path(__file__).parents[1] / "examples"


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


def test_plan_and_validate_example(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    output = tmp_path / "packet"

    exit_code = main(
        [
            "plan",
            "--kiln",
            str(EXAMPLES / "community-kiln.json"),
            "--wares",
            str(EXAMPLES / "studio-queue.csv"),
            "--out",
            str(output),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "46 requested, 46 placed, 0 unplaced" in captured.out
    assert (output / "plan.json").is_file()

    exit_code = main(["validate", str(output / "plan.json")])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == "valid: 46 placed, 0 unplaced, 3 loads\n"


def test_plan_reports_input_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(
        [
            "plan",
            "--kiln",
            str(tmp_path / "missing.json"),
            "--wares",
            str(EXAMPLES / "studio-queue.csv"),
            "--out",
            str(tmp_path / "packet"),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "FILE_NOT_FOUND" in captured.err


def test_plan_returns_three_when_a_unit_is_unplaced(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wares = tmp_path / "wares.csv"
    wares.write_text(
        "id,name,quantity,shape,width_mm,depth_mm,height_mm,clearance_mm,program,group,"
        "incompatible_groups,can_rotate,priority,due_at\n"
        "tall,Tall vase,1,circle,40,40,500,10,cone-6-glaze,,,false,50,\n",
        encoding="utf-8",
    )
    output = tmp_path / "packet"

    exit_code = main(
        [
            "plan",
            "--kiln",
            str(EXAMPLES / "community-kiln.json"),
            "--wares",
            str(wares),
            "--out",
            str(output),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 3
    assert "1 requested, 0 placed, 1 unplaced" in captured.out
    assert (output / "unplaced.csv").read_text(encoding="utf-8").count("NO_POST_HEIGHT") == 1


def test_validate_reports_edited_plan_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan_path = tmp_path / "plan.json"
    plan_path.write_text("{", encoding="utf-8")

    exit_code = main(["validate", str(plan_path)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "INVALID_PLAN_JSON" in captured.err
