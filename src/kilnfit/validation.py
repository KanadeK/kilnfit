"""Validate a serialized KilnFit plan independently of the planner."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from kilnfit.geometry import is_valid_position
from kilnfit.models import Exclusion, Kiln, Placement, ShelfPlan
from kilnfit.planner import load_height_mm


class PlanValidationError(ValueError):
    """A failed public plan invariant."""


@dataclass(frozen=True, slots=True)
class ValidationSummary:
    placed_units: int
    unplaced_units: int
    loads: int


def _kiln(document: dict[str, Any]) -> Kiln:
    data = document["kiln"]
    return Kiln(
        id=data["id"],
        shape=data["shape"],
        width_mm=data["width_mm"],
        depth_mm=data["depth_mm"],
        height_mm=data["height_mm"],
        shelf_shape=data["shelf_shape"],
        shelf_width_mm=data["shelf_width_mm"],
        shelf_depth_mm=data["shelf_depth_mm"],
        shelf_thickness_mm=data["shelf_thickness_mm"],
        edge_clearance_mm=data["edge_clearance_mm"],
        vertical_clearance_mm=data["vertical_clearance_mm"],
        base_clearance_mm=data["base_clearance_mm"],
        top_clearance_mm=data["top_clearance_mm"],
        post_heights_mm=tuple(data["post_heights_mm"]),
        grid_mm=data["grid_mm"],
        start_at=datetime.fromisoformat("2000-01-01T00:00:00+00:00"),
        turnaround_hours=Decimal("0"),
        cost_per_kwh=Decimal("0"),
        programs=(),
        exclusions=tuple(Exclusion(**item) for item in data["exclusions"]),
    )


def _placement(data: dict[str, Any]) -> Placement:
    return Placement(**data)


def _validate(document: dict[str, Any]) -> ValidationSummary:
    if document["schema"] != "kilnfit.plan.v1":
        raise PlanValidationError("UNSUPPORTED_SCHEMA")
    kiln = _kiln(document)
    unit_ids: set[str] = set()
    placed_count = 0
    load_indexes: list[int] = []
    for load in document["loads"]:
        load_indexes.append(load["index"])
        shelves: list[ShelfPlan] = []
        for shelf_data in load["shelves"]:
            post_height = shelf_data["post_height_mm"]
            if post_height not in kiln.post_heights_mm:
                raise PlanValidationError("INVALID_POST_HEIGHT")
            placements: list[Placement] = []
            for piece_data in shelf_data["placements"]:
                piece = _placement(piece_data)
                if piece.unit_id in unit_ids:
                    raise PlanValidationError(f"DUPLICATE_UNIT: {piece.unit_id}")
                if piece.program != load["program_id"]:
                    raise PlanValidationError(f"PROGRAM_MISMATCH: {piece.unit_id}")
                if piece.height_mm + kiln.vertical_clearance_mm > post_height:
                    raise PlanValidationError(f"VERTICAL_CLEARANCE: {piece.unit_id}")
                if not is_valid_position(kiln, piece, placements):
                    raise PlanValidationError(f"INVALID_PLACEMENT: {piece.unit_id}")
                unit_ids.add(piece.unit_id)
                placements.append(piece)
                placed_count += 1
            shelves.append(ShelfPlan(shelf_data["index"], post_height, tuple(placements)))
        if load_height_mm(kiln, shelves) > kiln.height_mm:
            raise PlanValidationError(f"CHAMBER_HEIGHT: load {load['index']}")

    unplaced = document["unplaced"]
    for item in unplaced:
        if item["unit_id"] in unit_ids:
            raise PlanValidationError(f"DUPLICATE_UNIT: {item['unit_id']}")
        unit_ids.add(item["unit_id"])
    requested = document["summary"]["requested_units"]
    if requested != placed_count + len(unplaced):
        raise PlanValidationError("UNIT_COUNT_MISMATCH")
    if [entry["load_index"] for entry in document["schedule"]] != load_indexes:
        raise PlanValidationError("SCHEDULE_LOAD_MISMATCH")
    return ValidationSummary(placed_count, len(unplaced), len(load_indexes))


def validate_plan_document(document: Any) -> ValidationSummary:
    """Validate one untrusted decoded plan document."""
    if not isinstance(document, dict):
        raise PlanValidationError("INVALID_PLAN_STRUCTURE")
    try:
        return _validate(document)
    except (KeyError, TypeError) as error:
        raise PlanValidationError("INVALID_PLAN_STRUCTURE") from error


def validate_plan_file(path: Path) -> ValidationSummary:
    """Read and validate a plan JSON file."""
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise PlanValidationError("PLAN_NOT_FOUND") from error
    except json.JSONDecodeError as error:
        raise PlanValidationError("INVALID_PLAN_JSON") from error
    return validate_plan_document(document)
