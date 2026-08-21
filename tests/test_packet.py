from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree

import pytest

from kilnfit.input import load_inputs
from kilnfit.planner import plan_loads
from kilnfit.render import plan_document, render_packet
from kilnfit.validation import PlanValidationError, validate_plan_document, validate_plan_file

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
    kiln_path = ROOT / "examples" / "community-kiln.json"
    queue_path = tmp_path / "queue.csv"
    queue_path.write_text(
        (ROOT / "examples" / "studio-queue.csv")
        .read_text(encoding="utf-8")
        .replace("Community mug", "<script>alert(1)</script>"),
        encoding="utf-8",
    )
    inputs = load_inputs(kiln_path, queue_path)

    render_packet(inputs, plan_loads(inputs), tmp_path / "packet")

    html = (tmp_path / "packet" / "index.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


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
    placements = incompatible["loads"][0]["shelves"][0]["placements"]
    placements[1]["group"] = "metallic"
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
