"""Validate a serialized KilnFit plan independently of the planner."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from kilnfit.geometry import is_valid_position
from kilnfit.models import Exclusion, Kiln, Placement, Program, ShelfPlan, Ware
from kilnfit.planner import load_height_mm

PLAN_LIMIT = 16 * 1024 * 1024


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
        start_at=datetime.fromisoformat(data["start_at"]),
        turnaround_hours=Decimal(data["turnaround_hours"]),
        cost_per_kwh=Decimal(data["cost_per_kwh"]),
        programs=tuple(
            Program(
                id=item["id"],
                name=item["name"],
                duration_hours=Decimal(item["duration_hours"]),
                cooldown_hours=Decimal(item["cooldown_hours"]),
                energy_kwh=Decimal(item["energy_kwh"]),
            )
            for item in data["programs"]
        ),
        exclusions=tuple(Exclusion(**item) for item in data["exclusions"]),
    )


def _placement(data: dict[str, Any]) -> Placement:
    return Placement(**data)


def _wares(document: dict[str, Any]) -> tuple[Ware, ...]:
    return tuple(
        Ware(
            id=item["id"],
            name=item["name"],
            quantity=item["quantity"],
            shape=item["shape"],
            width_mm=item["width_mm"],
            depth_mm=item["depth_mm"],
            height_mm=item["height_mm"],
            clearance_mm=item["clearance_mm"],
            program=item["program"],
            group=item["group"],
            incompatible_groups=tuple(item["incompatible_groups"]),
            can_rotate=item["can_rotate"],
            priority=item["priority"],
            due_at=datetime.fromisoformat(item["due_at"]) if item["due_at"] else None,
        )
        for item in document["wares"]
    )


def _validate(document: dict[str, Any]) -> ValidationSummary:
    if document["schema"] != "kilnfit.plan.v1":
        raise PlanValidationError("UNSUPPORTED_SCHEMA")
    kiln = _kiln(document)
    wares = _wares(document)
    expected_units: dict[str, Ware] = {}
    expected_count = 0
    for ware in wares:
        if type(ware.can_rotate) is not bool or type(ware.quantity) is not int or ware.quantity < 1:
            raise PlanValidationError("INVALID_WARE_INVENTORY")
        expected_count += ware.quantity
        if expected_count > 10_000:
            raise PlanValidationError("INVALID_WARE_INVENTORY")
        for number in range(1, ware.quantity + 1):
            unit_id = f"{ware.id}#{number:03d}"
            if unit_id in expected_units:
                raise PlanValidationError(f"DUPLICATE_EXPECTED_UNIT: {unit_id}")
            expected_units[unit_id] = ware

    rules_data = document["compatibility"]["incompatible_groups"]
    if not isinstance(rules_data, dict) or any(
        not isinstance(group, str)
        or not isinstance(others, list)
        or any(not isinstance(other, str) for other in others)
        for group, others in rules_data.items()
    ):
        raise PlanValidationError("INVALID_COMPATIBILITY_RULES")
    computed_rules: dict[str, set[str]] = {}
    for ware in wares:
        if not ware.group:
            continue
        computed_rules.setdefault(ware.group, set()).update(ware.incompatible_groups)
        for other in ware.incompatible_groups:
            computed_rules.setdefault(other, set()).add(ware.group)
    serialized_rules = {group: sorted(others) for group, others in sorted(computed_rules.items())}
    if rules_data != serialized_rules:
        raise PlanValidationError("COMPATIBILITY_RULE_MISMATCH")
    rules = computed_rules
    unit_ids: set[str] = set()
    placed_count = 0
    load_indexes: list[int] = []
    units_by_load: dict[int, list[str]] = {}
    loads = document["loads"]
    for expected_load_index, load in enumerate(loads, start=1):
        if load["index"] != expected_load_index:
            raise PlanValidationError("INVALID_LOAD_INDEX")
        load_indexes.append(load["index"])
        units_by_load[load["index"]] = []
        shelves: list[ShelfPlan] = []
        placement_groups: list[str] = []
        for expected_shelf_index, shelf_data in enumerate(load["shelves"], start=1):
            if shelf_data["index"] != expected_shelf_index:
                raise PlanValidationError(f"INVALID_SHELF_INDEX: load {load['index']}")
            post_height = shelf_data["post_height_mm"]
            if post_height not in kiln.post_heights_mm:
                raise PlanValidationError("INVALID_POST_HEIGHT")
            placements: list[Placement] = []
            for piece_data in shelf_data["placements"]:
                piece = _placement(piece_data)
                expected = expected_units.get(piece.unit_id)
                if expected is None:
                    raise PlanValidationError(f"UNKNOWN_UNIT: {piece.unit_id}")
                expected_width = expected.depth_mm if piece.rotated else expected.width_mm
                expected_depth = expected.width_mm if piece.rotated else expected.depth_mm
                if (
                    type(piece.rotated) is not bool
                    or (piece.rotated and (not expected.can_rotate or expected.shape == "circle"))
                    or piece.ware_id != expected.id
                    or piece.name != expected.name
                    or piece.shape != expected.shape
                    or piece.width_mm != expected_width
                    or piece.depth_mm != expected_depth
                    or piece.height_mm != expected.height_mm
                    or piece.clearance_mm != expected.clearance_mm
                    or piece.program != expected.program
                    or piece.group != expected.group
                ):
                    raise PlanValidationError(f"PIECE_INPUT_MISMATCH: {piece.unit_id}")
                if piece.unit_id in unit_ids:
                    raise PlanValidationError(f"DUPLICATE_UNIT: {piece.unit_id}")
                if piece.program != load["program_id"]:
                    raise PlanValidationError(f"PROGRAM_MISMATCH: {piece.unit_id}")
                if piece.height_mm + kiln.vertical_clearance_mm > post_height:
                    raise PlanValidationError(f"VERTICAL_CLEARANCE: {piece.unit_id}")
                if not is_valid_position(kiln, piece, placements):
                    raise PlanValidationError(f"INVALID_PLACEMENT: {piece.unit_id}")
                unit_ids.add(piece.unit_id)
                units_by_load[load["index"]].append(piece.unit_id)
                placements.append(piece)
                if piece.group:
                    placement_groups.append(piece.group)
                placed_count += 1
            shelves.append(ShelfPlan(shelf_data["index"], post_height, tuple(placements)))
        groups = sorted(set(placement_groups))
        if load["groups"] != groups:
            raise PlanValidationError(f"LOAD_GROUP_MISMATCH: load {load['index']}")
        for offset, group in enumerate(placement_groups):
            for other in placement_groups[offset + 1 :]:
                if other in rules.get(group, set()) or group in rules.get(other, set()):
                    raise PlanValidationError(
                        f"INCOMPATIBLE_GROUPS: load {load['index']}: {group}, {other}"
                    )
        if load_height_mm(kiln, shelves) > kiln.height_mm:
            raise PlanValidationError(f"CHAMBER_HEIGHT: load {load['index']}")

    unplaced = document["unplaced"]
    for item in unplaced:
        expected = expected_units.get(item["unit_id"])
        if expected is None:
            raise PlanValidationError(f"UNKNOWN_UNIT: {item['unit_id']}")
        if item["ware_id"] != expected.id or item["name"] != expected.name:
            raise PlanValidationError(f"UNPLACED_INPUT_MISMATCH: {item['unit_id']}")
        if item["unit_id"] in unit_ids:
            raise PlanValidationError(f"DUPLICATE_UNIT: {item['unit_id']}")
        unit_ids.add(item["unit_id"])
    requested = document["summary"]["requested_units"]
    if requested != len(expected_units) or unit_ids != set(expected_units):
        raise PlanValidationError("INVENTORY_MISMATCH")
    if requested != placed_count + len(unplaced):
        raise PlanValidationError("UNIT_COUNT_MISMATCH")
    summary = document["summary"]
    if (
        summary["placed_units"] != placed_count
        or summary["unplaced_units"] != len(unplaced)
        or summary["loads"] != len(loads)
    ):
        raise PlanValidationError("SUMMARY_MISMATCH")

    schedule = document["schedule"]
    if [entry["load_index"] for entry in schedule] != load_indexes:
        raise PlanValidationError("SCHEDULE_LOAD_MISMATCH")
    programs = {program.id: program for program in kiln.programs}
    current = kiln.start_at
    total_cost = Decimal("0")
    for load, entry in zip(loads, schedule, strict=True):
        if entry["program_id"] != load["program_id"]:
            raise PlanValidationError(f"SCHEDULE_PROGRAM_MISMATCH: load {load['index']}")
        program = programs[load["program_id"]]
        firing_ends = current + timedelta(hours=float(program.duration_hours))
        ready = firing_ends + timedelta(hours=float(program.cooldown_hours))
        if (
            datetime.fromisoformat(entry["starts_at"]) != current
            or datetime.fromisoformat(entry["firing_ends_at"]) != firing_ends
            or datetime.fromisoformat(entry["ready_at"]) != ready
        ):
            raise PlanValidationError(f"SCHEDULE_TIME_MISMATCH: load {load['index']}")
        expected_cost = (program.energy_kwh * kiln.cost_per_kwh).quantize(Decimal("0.01"))
        if Decimal(entry["cost"]) != expected_cost:
            raise PlanValidationError(f"COST_MISMATCH: load {load['index']}")
        expected_missed = [
            unit_id
            for unit_id in units_by_load[load["index"]]
            if (due_at := expected_units[unit_id].due_at) is not None and ready > due_at
        ]
        if entry["missed_deadline_units"] != expected_missed:
            raise PlanValidationError(f"MISSED_DEADLINE_MISMATCH: load {load['index']}")
        total_cost += expected_cost
        current = ready + timedelta(hours=float(kiln.turnaround_hours))
    if Decimal(summary["estimated_cost"]) != total_cost:
        raise PlanValidationError("TOTAL_COST_MISMATCH")
    return ValidationSummary(placed_count, len(unplaced), len(load_indexes))


def validate_plan_document(document: Any) -> ValidationSummary:
    """Validate one untrusted decoded plan document."""
    if not isinstance(document, dict):
        raise PlanValidationError("INVALID_PLAN_STRUCTURE")
    try:
        return _validate(document)
    except PlanValidationError:
        raise
    except (ArithmeticError, KeyError, TypeError, ValueError) as error:
        raise PlanValidationError("INVALID_PLAN_STRUCTURE") from error


def validate_plan_file(path: Path) -> ValidationSummary:
    """Read and validate a plan JSON file."""
    try:
        if path.stat().st_size > PLAN_LIMIT:
            raise PlanValidationError("PLAN_TOO_LARGE")
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as error:
        raise PlanValidationError("PLAN_NOT_FOUND") from error
    except UnicodeDecodeError as error:
        raise PlanValidationError("INVALID_PLAN_UTF8") from error
    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise PlanValidationError("INVALID_PLAN_JSON") from error
    return validate_plan_document(document)
