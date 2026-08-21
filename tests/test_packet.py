from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree

import pytest

from kilnfit.input import load_inputs
from kilnfit.planner import plan_loads
from kilnfit.render import plan_document, render_packet
from kilnfit.validation import (
    PLAN_LIMIT,
    PlanValidationError,
    validate_plan_document,
    validate_plan_file,
)

ROOT = Path(__file__).parents[1]


def test_example_generates_complete_valid_operations_packet(tmp_path: Path) -> None:
    inputs = load_inputs(
        ROOT / "examples" / "community-kiln.json",
        ROOT / "examples" / "studio-queue.csv",
    )
    plan = plan_loads(inputs)

    render_packet(inputs, plan, tmp_path)

    assert plan.requested_units == 46
    assert len(plan.loads) >= 2
    assert not plan.unplaced
    assert validate_plan_file(tmp_path / "plan.json").placed_units == 46
    assert (tmp_path / "placements.csv").is_file()
    assert (tmp_path / "unplaced.csv").is_file()
    assert (tmp_path / "schedule.ics").is_file()
    assert (tmp_path / "index.html").is_file()
    shelf_maps = list(tmp_path.glob("load-*-shelf-*.svg"))
    assert shelf_maps
    assert (tmp_path / "load-001-shelf-01.svg").read_text(encoding="utf-8") == (
        ROOT / "docs" / "assets" / "example-shelf.svg"
    ).read_text(encoding="utf-8")
    svg = ElementTree.parse(shelf_maps[0]).getroot()
    assert "Operator review required" in "".join(svg.itertext())

    unrelated = tmp_path / "operator-notes.txt"
    unrelated.write_text("keep me", encoding="utf-8")
    with pytest.raises(FileExistsError, match="output already exists"):
        render_packet(inputs, plan, tmp_path)
    render_packet(inputs, plan, tmp_path, replace=True)
    assert unrelated.read_text(encoding="utf-8") == "keep me"


def test_html_escapes_external_ware_names(tmp_path: Path) -> None:
    kiln_path = tmp_path / "kiln.json"
    kiln_document = json.loads(
        (ROOT / "examples" / "community-kiln.json").read_text(encoding="utf-8")
    )
    kiln_document["kiln"]["id"] = "community,one;lab\\kiln"
    kiln_path.write_text(json.dumps(kiln_document), encoding="utf-8")
    queue_path = tmp_path / "queue.csv"
    queue_path.write_text(
        (ROOT / "examples" / "studio-queue.csv")
        .read_text(encoding="utf-8")
        .replace("Community mug", "=1+1 <script>alert(1)</script>"),
        encoding="utf-8",
    )
    inputs = load_inputs(kiln_path, queue_path)

    render_packet(inputs, plan_loads(inputs), tmp_path / "packet")

    html = (tmp_path / "packet" / "index.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    placements = (tmp_path / "packet" / "placements.csv").read_text(encoding="utf-8")
    assert "'=1+1 <script>alert(1)</script>" in placements
    calendar = (tmp_path / "packet" / "schedule.ics").read_text(encoding="utf-8")
    assert "UID:kilnfit-community\\,one\\;lab\\\\kiln-load-1@local" in calendar


def test_validator_rejects_duplicate_unit_in_edited_plan(tmp_path: Path) -> None:
    inputs = load_inputs(
        ROOT / "examples" / "community-kiln.json",
        ROOT / "examples" / "studio-queue.csv",
    )
    render_packet(inputs, plan_loads(inputs), tmp_path)
    plan_path = tmp_path / "plan.json"
    document = json.loads(plan_path.read_text(encoding="utf-8"))
    first_shelf = document["loads"][0]["shelves"][0]
    first_shelf["placements"].append(first_shelf["placements"][0])
    plan_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(PlanValidationError, match="DUPLICATE_UNIT"):
        validate_plan_file(plan_path)


def test_validator_rejects_geometry_compatibility_and_schedule_mutations() -> None:
    inputs = load_inputs(
        ROOT / "examples" / "community-kiln.json",
        ROOT / "examples" / "studio-queue.csv",
    )
    document = plan_document(inputs, plan_loads(inputs))

    outside = deepcopy(document)
    outside["loads"][0]["shelves"][0]["placements"][0]["x_mm"] = 100_000
    with pytest.raises(PlanValidationError, match="INVALID_PLACEMENT"):
        validate_plan_document(outside)

    wrong_groups = deepcopy(document)
    wrong_groups["loads"][0]["groups"] = ["fabricated"]
    with pytest.raises(PlanValidationError, match="LOAD_GROUP_MISMATCH"):
        validate_plan_document(wrong_groups)

    incompatible = deepcopy(document)
    bowl = next(ware for ware in incompatible["wares"] if ware["id"] == "bowl")
    bowl["group"] = "metallic"
    bowl["incompatible_groups"] = []
    for shelf in incompatible["loads"][0]["shelves"]:
        for piece in shelf["placements"]:
            if piece["ware_id"] == "bowl":
                piece["group"] = "metallic"
    incompatible["loads"][0]["groups"] = ["food-safe", "metallic"]
    with pytest.raises(PlanValidationError, match="INCOMPATIBLE_GROUPS"):
        validate_plan_document(incompatible)

    wrong_cost = deepcopy(document)
    wrong_cost["schedule"][0]["cost"] = "999.99"
    with pytest.raises(PlanValidationError, match="COST_MISMATCH"):
        validate_plan_document(wrong_cost)

    wrong_time = deepcopy(document)
    wrong_time["schedule"][0]["ready_at"] = "2026-09-01T08:00:00-07:00"
    with pytest.raises(PlanValidationError, match="SCHEDULE_TIME_MISMATCH"):
        validate_plan_document(wrong_time)

    wrong_summary = deepcopy(document)
    wrong_summary["summary"]["placed_units"] = 0
    with pytest.raises(PlanValidationError, match="SUMMARY_MISMATCH"):
        validate_plan_document(wrong_summary)

    wrong_piece = deepcopy(document)
    wrong_piece["loads"][0]["shelves"][0]["placements"][0]["width_mm"] = 10
    with pytest.raises(PlanValidationError, match="PIECE_INPUT_MISMATCH"):
        validate_plan_document(wrong_piece)

    wrong_unit = deepcopy(document)
    wrong_unit["loads"][0]["shelves"][0]["placements"][0]["unit_id"] = "invented#001"
    with pytest.raises(PlanValidationError, match="UNKNOWN_UNIT"):
        validate_plan_document(wrong_unit)

    wrong_deadlines = deepcopy(document)
    wrong_deadlines["schedule"][0]["missed_deadline_units"] = ["invented#001"]
    with pytest.raises(PlanValidationError, match="MISSED_DEADLINE_MISMATCH"):
        validate_plan_document(wrong_deadlines)

    oversized_inventory = deepcopy(document)
    oversized_inventory["wares"][0]["quantity"] = 10_001
    with pytest.raises(PlanValidationError, match="INVALID_WARE_INVENTORY"):
        validate_plan_document(oversized_inventory)


def test_validator_reports_missing_invalid_and_non_object_plan_files(tmp_path: Path) -> None:
    with pytest.raises(PlanValidationError, match="PLAN_NOT_FOUND"):
        validate_plan_file(tmp_path / "missing.json")

    plan_path = tmp_path / "plan.json"
    plan_path.write_text("{", encoding="utf-8")
    with pytest.raises(PlanValidationError, match="INVALID_PLAN_JSON"):
        validate_plan_file(plan_path)

    plan_path.write_text("[]", encoding="utf-8")
    with pytest.raises(PlanValidationError, match="INVALID_PLAN_STRUCTURE"):
        validate_plan_file(plan_path)

    plan_path.write_bytes(b" " * (PLAN_LIMIT + 1))
    with pytest.raises(PlanValidationError, match="PLAN_TOO_LARGE"):
        validate_plan_file(plan_path)
