"""Parse and validate KilnFit's external JSON and CSV inputs."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from kilnfit.models import Exclusion, Inputs, Kiln, Program, Ware

KILN_LIMIT = 1024 * 1024
WARE_LIMIT = 10 * 1024 * 1024
MAX_DIMENSION = 100_000
MAX_ID_LENGTH = 100
MAX_NUMBER = Decimal("1000000000")
WARE_COLUMNS = (
    "id",
    "name",
    "quantity",
    "shape",
    "width_mm",
    "depth_mm",
    "height_mm",
    "clearance_mm",
    "program",
    "group",
    "incompatible_groups",
    "can_rotate",
    "priority",
    "due_at",
)


class InputError(ValueError):
    """A concrete error at an external input boundary."""

    def __init__(self, code: str, message: str, location: str) -> None:
        super().__init__(f"{code} at {location}: {message}")
        self.code = code
        self.location = location


def _read_text(path: Path, limit: int) -> str:
    try:
        size = path.stat().st_size
    except FileNotFoundError as error:
        raise InputError("FILE_NOT_FOUND", "file does not exist", str(path)) from error
    if size > limit:
        raise InputError("FILE_TOO_LARGE", f"maximum is {limit} bytes", str(path))
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise InputError("INVALID_UTF8", "file must be UTF-8", str(path)) from error


def _mapping(value: Any, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError("EXPECTED_OBJECT", "expected a JSON object", location)
    return value


def _required(data: dict[str, Any], key: str, location: str) -> Any:
    try:
        return data[key]
    except KeyError as error:
        raise InputError("MISSING_FIELD", f"missing {key}", location) from error


def _text(
    value: Any,
    location: str,
    *,
    allow_empty: bool = False,
    maximum: int = 200,
) -> str:
    if not isinstance(value, str):
        raise InputError("INVALID_TEXT", "expected text", location)
    result = value.strip()
    if not allow_empty and not result:
        raise InputError("INVALID_TEXT", "must not be empty", location)
    if result and not result.isprintable():
        raise InputError("INVALID_TEXT", "control characters are not allowed", location)
    if len(result) > maximum:
        raise InputError("INVALID_TEXT", f"maximum length is {maximum}", location)
    return result


def _identifier(value: Any, location: str) -> str:
    return _text(value, location, maximum=MAX_ID_LENGTH)


def _integer(
    value: Any,
    location: str,
    *,
    minimum: int | None = 0,
    maximum: int | None = None,
) -> int:
    try:
        number = Decimal(str(value))
        integral = number.to_integral_value()
    except (InvalidOperation, ValueError) as error:
        raise InputError("INVALID_INTEGER", "expected an integer", location) from error
    if not number.is_finite() or number != integral:
        raise InputError("INVALID_INTEGER", "expected an integer", location)
    result = int(integral)
    if minimum is not None and result < minimum:
        code = "INVALID_POSITIVE_INTEGER" if minimum == 1 else "INVALID_INTEGER"
        raise InputError(code, f"must be at least {minimum}", location)
    if maximum is not None and abs(result) > maximum:
        raise InputError("INVALID_INTEGER", f"absolute value must be at most {maximum}", location)
    return result


def _decimal(
    value: Any,
    location: str,
    *,
    minimum: Decimal = Decimal("0"),
    maximum: Decimal = MAX_NUMBER,
) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise InputError("INVALID_NUMBER", "expected a number", location) from error
    if not result.is_finite() or result < minimum or result > maximum:
        raise InputError(
            "INVALID_NUMBER",
            f"must be between {minimum} and {maximum}",
            location,
        )
    return result


def _shape(value: Any, location: str) -> str:
    result = _text(value, location)
    if result not in {"circle", "rectangle"}:
        raise InputError("INVALID_SHAPE", "must be circle or rectangle", location)
    return result


def _timestamp(value: Any, location: str) -> datetime:
    text = _text(value, location)
    try:
        result = datetime.fromisoformat(text)
    except ValueError as error:
        raise InputError("INVALID_TIMESTAMP", "expected ISO-8601 timestamp", location) from error
    if result.utcoffset() is None:
        raise InputError("INVALID_TIMESTAMP", "UTC offset is required", location)
    return result


def _boolean(value: Any, location: str) -> bool:
    if value == "true":
        return True
    if value == "false":
        return False
    raise InputError("INVALID_BOOLEAN", "must be true or false", location)


def _parse_programs(value: Any) -> tuple[Program, ...]:
    if not isinstance(value, list) or not value:
        raise InputError("INVALID_PROGRAMS", "expected a non-empty list", "programs")
    programs: list[Program] = []
    seen: set[str] = set()
    for index, item in enumerate(value, start=1):
        location = f"programs[{index}]"
        data = _mapping(item, location)
        program_id = _identifier(_required(data, "id", location), f"{location}.id")
        if program_id in seen:
            raise InputError("DUPLICATE_PROGRAM_ID", program_id, f"{location}.id")
        seen.add(program_id)
        programs.append(
            Program(
                id=program_id,
                name=_text(_required(data, "name", location), f"{location}.name"),
                duration_hours=_decimal(
                    _required(data, "duration_hours", location),
                    f"{location}.duration_hours",
                ),
                cooldown_hours=_decimal(
                    _required(data, "cooldown_hours", location),
                    f"{location}.cooldown_hours",
                ),
                energy_kwh=_decimal(
                    _required(data, "energy_kwh", location), f"{location}.energy_kwh"
                ),
            )
        )
    return tuple(programs)


def _parse_kiln(path: Path) -> Kiln:
    try:
        root = _mapping(json.loads(_read_text(path, KILN_LIMIT)), "kiln JSON")
    except json.JSONDecodeError as error:
        raise InputError("INVALID_JSON", error.msg, str(path)) from error
    if root.get("schema") != "kilnfit.input.v1":
        raise InputError("UNSUPPORTED_SCHEMA", "expected kilnfit.input.v1", "schema")

    kiln = _mapping(_required(root, "kiln", "kiln JSON"), "kiln")
    shelf = _mapping(_required(root, "shelf", "kiln JSON"), "shelf")
    schedule = _mapping(_required(root, "schedule", "kiln JSON"), "schedule")
    programs = _parse_programs(_required(root, "programs", "kiln JSON"))
    exclusions_value = root.get("exclusions", [])
    if not isinstance(exclusions_value, list):
        raise InputError("INVALID_EXCLUSIONS", "expected a list", "exclusions")
    exclusions: list[Exclusion] = []
    exclusion_ids: set[str] = set()
    for index, item in enumerate(exclusions_value, start=1):
        location = f"exclusions[{index}]"
        data = _mapping(item, location)
        exclusion_id = _identifier(_required(data, "id", location), f"{location}.id")
        if exclusion_id in exclusion_ids:
            raise InputError("DUPLICATE_EXCLUSION_ID", exclusion_id, f"{location}.id")
        exclusion_ids.add(exclusion_id)
        exclusions.append(
            Exclusion(
                id=exclusion_id,
                x_mm=_integer(
                    _required(data, "x_mm", location),
                    f"{location}.x_mm",
                    minimum=None,
                    maximum=MAX_DIMENSION,
                ),
                y_mm=_integer(
                    _required(data, "y_mm", location),
                    f"{location}.y_mm",
                    minimum=None,
                    maximum=MAX_DIMENSION,
                ),
                width_mm=_integer(
                    _required(data, "width_mm", location),
                    f"{location}.width_mm",
                    minimum=1,
                    maximum=MAX_DIMENSION,
                ),
                depth_mm=_integer(
                    _required(data, "depth_mm", location),
                    f"{location}.depth_mm",
                    minimum=1,
                    maximum=MAX_DIMENSION,
                ),
            )
        )
    post_values = _required(shelf, "post_heights_mm", "shelf")
    if not isinstance(post_values, list) or not post_values:
        raise InputError("INVALID_POST_HEIGHTS", "expected a non-empty list", "shelf")
    posts = tuple(
        sorted(
            {
                _integer(
                    value,
                    "shelf.post_heights_mm",
                    minimum=1,
                    maximum=MAX_DIMENSION,
                )
                for value in post_values
            }
        )
    )
    kiln_id = _identifier(_required(kiln, "id", "kiln"), "kiln.id")
    kiln_shape = _shape(_required(kiln, "shape", "kiln"), "kiln.shape")
    kiln_width = _integer(
        _required(kiln, "width_mm", "kiln"),
        "kiln.width_mm",
        minimum=1,
        maximum=MAX_DIMENSION,
    )
    kiln_depth = _integer(
        _required(kiln, "depth_mm", "kiln"),
        "kiln.depth_mm",
        minimum=1,
        maximum=MAX_DIMENSION,
    )
    kiln_height = _integer(
        _required(kiln, "height_mm", "kiln"),
        "kiln.height_mm",
        minimum=1,
        maximum=MAX_DIMENSION,
    )
    shelf_shape = _shape(_required(shelf, "shape", "shelf"), "shelf.shape")
    shelf_width = _integer(
        _required(shelf, "width_mm", "shelf"),
        "shelf.width_mm",
        minimum=1,
        maximum=MAX_DIMENSION,
    )
    shelf_depth = _integer(
        _required(shelf, "depth_mm", "shelf"),
        "shelf.depth_mm",
        minimum=1,
        maximum=MAX_DIMENSION,
    )
    if kiln_shape == "circle" and kiln_width != kiln_depth:
        raise InputError(
            "CIRCLE_REQUIRES_EQUAL_DIMENSIONS",
            "kiln width_mm and depth_mm must match",
            "kiln",
        )
    if shelf_shape == "circle" and shelf_width != shelf_depth:
        raise InputError(
            "CIRCLE_REQUIRES_EQUAL_DIMENSIONS",
            "shelf width_mm and depth_mm must match",
            "shelf",
        )
    if shelf_width > kiln_width or shelf_depth > kiln_depth:
        raise InputError(
            "SHELF_EXCEEDS_CHAMBER",
            "shelf dimensions must fit inside the kiln chamber",
            "shelf",
        )
    return Kiln(
        id=kiln_id,
        shape=kiln_shape,
        width_mm=kiln_width,
        depth_mm=kiln_depth,
        height_mm=kiln_height,
        shelf_shape=shelf_shape,
        shelf_width_mm=shelf_width,
        shelf_depth_mm=shelf_depth,
        shelf_thickness_mm=_integer(
            _required(shelf, "thickness_mm", "shelf"),
            "shelf.thickness_mm",
            minimum=1,
            maximum=MAX_DIMENSION,
        ),
        edge_clearance_mm=_integer(
            _required(shelf, "edge_clearance_mm", "shelf"),
            "shelf.edge_clearance_mm",
            maximum=MAX_DIMENSION,
        ),
        vertical_clearance_mm=_integer(
            _required(shelf, "vertical_clearance_mm", "shelf"),
            "shelf.vertical_clearance_mm",
            maximum=MAX_DIMENSION,
        ),
        base_clearance_mm=_integer(
            _required(shelf, "base_clearance_mm", "shelf"),
            "shelf.base_clearance_mm",
            maximum=MAX_DIMENSION,
        ),
        top_clearance_mm=_integer(
            _required(shelf, "top_clearance_mm", "shelf"),
            "shelf.top_clearance_mm",
            maximum=MAX_DIMENSION,
        ),
        post_heights_mm=posts,
        grid_mm=_integer(
            _required(shelf, "grid_mm", "shelf"),
            "shelf.grid_mm",
            minimum=1,
            maximum=MAX_DIMENSION,
        ),
        start_at=_timestamp(_required(schedule, "start_at", "schedule"), "schedule.start_at"),
        turnaround_hours=_decimal(
            _required(schedule, "turnaround_hours", "schedule"), "schedule.turnaround_hours"
        ),
        cost_per_kwh=_decimal(
            _required(schedule, "cost_per_kwh", "schedule"), "schedule.cost_per_kwh"
        ),
        programs=programs,
        exclusions=tuple(exclusions),
    )


def _parse_wares(path: Path, program_ids: set[str]) -> tuple[Ware, ...]:
    reader = csv.DictReader(_read_text(path, WARE_LIMIT).splitlines())
    if tuple(reader.fieldnames or ()) != WARE_COLUMNS:
        raise InputError("INVALID_CSV_HEADER", "columns must match the documented order", str(path))
    wares: list[Ware] = []
    seen: set[str] = set()
    total = 0
    for row_number, row in enumerate(reader, start=2):
        location = f"{path}:{row_number}"
        if None in row:
            raise InputError("INVALID_CSV_ROW", "too many fields", location)
        ware_id = _identifier(row["id"], f"{location}.id")
        if ware_id in seen:
            raise InputError("DUPLICATE_WARE_ID", ware_id, f"{location}.id")
        seen.add(ware_id)
        program = _identifier(row["program"], f"{location}.program")
        if program not in program_ids:
            raise InputError("UNKNOWN_PROGRAM", program, f"{location}.program")
        quantity = _integer(row["quantity"], f"{location}.quantity", minimum=1)
        total += quantity
        if total > 10_000:
            raise InputError("TOO_MANY_UNITS", "maximum expanded quantity is 10000", location)
        due_text = _text(row["due_at"], f"{location}.due_at", allow_empty=True)
        shape = _shape(row["shape"], f"{location}.shape")
        width = _integer(row["width_mm"], f"{location}.width_mm", minimum=1, maximum=MAX_DIMENSION)
        depth = _integer(row["depth_mm"], f"{location}.depth_mm", minimum=1, maximum=MAX_DIMENSION)
        if shape == "circle" and width != depth:
            raise InputError(
                "CIRCLE_REQUIRES_EQUAL_DIMENSIONS",
                "circle width_mm and depth_mm must match",
                location,
            )
        wares.append(
            Ware(
                id=ware_id,
                name=_text(row["name"], f"{location}.name"),
                quantity=quantity,
                shape=shape,
                width_mm=width,
                depth_mm=depth,
                height_mm=_integer(
                    row["height_mm"],
                    f"{location}.height_mm",
                    minimum=1,
                    maximum=MAX_DIMENSION,
                ),
                clearance_mm=_integer(
                    row["clearance_mm"],
                    f"{location}.clearance_mm",
                    maximum=MAX_DIMENSION,
                ),
                program=program,
                group=_text(row["group"], f"{location}.group", allow_empty=True),
                incompatible_groups=tuple(
                    _text(group, f"{location}.incompatible_groups")
                    for group in row["incompatible_groups"].split("|")
                    if group.strip()
                ),
                can_rotate=_boolean(row["can_rotate"], f"{location}.can_rotate"),
                priority=_integer(row["priority"], f"{location}.priority", maximum=100),
                due_at=_timestamp(due_text, f"{location}.due_at") if due_text else None,
            )
        )
    if not wares:
        raise InputError("EMPTY_WARE_LIST", "at least one ware row is required", str(path))
    return tuple(wares)


def load_inputs(kiln_path: Path, wares_path: Path) -> Inputs:
    """Load and validate the two external input files once at the boundary."""
    kiln = _parse_kiln(kiln_path)
    wares = _parse_wares(wares_path, {program.id for program in kiln.programs})
    cycles = {
        program.id: program.duration_hours + program.cooldown_hours + kiln.turnaround_hours
        for program in kiln.programs
    }
    worst_case_hours = sum(
        (cycles[ware.program] * ware.quantity for ware in wares),
        start=Decimal("0"),
    )
    try:
        kiln.start_at + timedelta(hours=float(worst_case_hours))
    except OverflowError as error:
        raise InputError(
            "SCHEDULE_OUT_OF_RANGE",
            "the worst-case firing calendar exceeds supported dates",
            "schedule",
        ) from error
    return Inputs(kiln=kiln, wares=wares)
