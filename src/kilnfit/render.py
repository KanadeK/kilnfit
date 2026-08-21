"""Render a validated plan as a portable studio operations packet."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from html import escape
from pathlib import Path
from typing import Any

from kilnfit import __version__
from kilnfit.models import Inputs, Placement, Plan, ShelfPlan
from kilnfit.planner import load_height_mm

WARNING = (
    "Candidate plan only — a qualified kiln operator must verify every placement "
    "against the kiln manual, studio rules, stability, glaze behavior, and airflow."
)


def _csv_cell(value: str) -> str:
    return f"'{value}" if value.startswith(("=", "+", "-", "@")) else value


def _ics_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")


def plan_document(inputs: Inputs, plan: Plan) -> dict[str, Any]:
    """Return the versioned JSON-compatible receipt."""
    kiln = inputs.kiln
    placed = plan.requested_units - len(plan.unplaced)
    incompatibilities: dict[str, set[str]] = {}
    for ware in inputs.wares:
        if not ware.group:
            continue
        incompatibilities.setdefault(ware.group, set()).update(ware.incompatible_groups)
        for other in ware.incompatible_groups:
            incompatibilities.setdefault(other, set()).add(ware.group)
    return {
        "schema": plan.schema,
        "planner_version": __version__,
        "warning": WARNING,
        "kiln": {
            "id": kiln.id,
            "shape": kiln.shape,
            "width_mm": kiln.width_mm,
            "depth_mm": kiln.depth_mm,
            "height_mm": kiln.height_mm,
            "shelf_shape": kiln.shelf_shape,
            "shelf_width_mm": kiln.shelf_width_mm,
            "shelf_depth_mm": kiln.shelf_depth_mm,
            "shelf_thickness_mm": kiln.shelf_thickness_mm,
            "edge_clearance_mm": kiln.edge_clearance_mm,
            "vertical_clearance_mm": kiln.vertical_clearance_mm,
            "base_clearance_mm": kiln.base_clearance_mm,
            "top_clearance_mm": kiln.top_clearance_mm,
            "post_heights_mm": list(kiln.post_heights_mm),
            "grid_mm": kiln.grid_mm,
            "exclusions": [asdict(exclusion) for exclusion in kiln.exclusions],
            "start_at": kiln.start_at.isoformat(),
            "turnaround_hours": str(kiln.turnaround_hours),
            "cost_per_kwh": str(kiln.cost_per_kwh),
            "programs": [
                {
                    "id": program.id,
                    "name": program.name,
                    "duration_hours": str(program.duration_hours),
                    "cooldown_hours": str(program.cooldown_hours),
                    "energy_kwh": str(program.energy_kwh),
                }
                for program in kiln.programs
            ],
        },
        "compatibility": {
            "incompatible_groups": {
                group: sorted(others) for group, others in sorted(incompatibilities.items())
            }
        },
        "wares": [
            {
                "id": ware.id,
                "name": ware.name,
                "quantity": ware.quantity,
                "shape": ware.shape,
                "width_mm": ware.width_mm,
                "depth_mm": ware.depth_mm,
                "height_mm": ware.height_mm,
                "clearance_mm": ware.clearance_mm,
                "program": ware.program,
                "group": ware.group,
                "incompatible_groups": list(ware.incompatible_groups),
                "can_rotate": ware.can_rotate,
                "priority": ware.priority,
                "due_at": ware.due_at.isoformat() if ware.due_at else None,
            }
            for ware in inputs.wares
        ],
        "summary": {
            "requested_units": plan.requested_units,
            "placed_units": placed,
            "unplaced_units": len(plan.unplaced),
            "loads": len(plan.loads),
            "estimated_cost": str(sum((entry.cost for entry in plan.schedule), start=Decimal("0"))),
        },
        "loads": [
            {
                "index": load.index,
                "program_id": load.program_id,
                "groups": list(load.groups),
                "height_mm": load_height_mm(kiln, load.shelves),
                "shelves": [
                    {
                        "index": shelf.index,
                        "post_height_mm": shelf.post_height_mm,
                        "placements": [asdict(piece) for piece in shelf.placements],
                    }
                    for shelf in load.shelves
                ],
            }
            for load in plan.loads
        ],
        "schedule": [
            {
                "load_index": entry.load_index,
                "program_id": entry.program_id,
                "starts_at": entry.starts_at.isoformat(),
                "firing_ends_at": entry.firing_ends_at.isoformat(),
                "ready_at": entry.ready_at.isoformat(),
                "cost": str(entry.cost),
                "missed_deadline_units": list(entry.missed_deadline_units),
            }
            for entry in plan.schedule
        ],
        "unplaced": [asdict(item) for item in plan.unplaced],
    }


def _shelf_svg(inputs: Inputs, load_index: int, shelf: ShelfPlan) -> str:
    kiln = inputs.kiln
    width = kiln.shelf_width_mm
    depth = kiln.shelf_depth_mm
    shelf_shape = (
        f'<circle cx="{width / 2}" cy="{depth / 2}" r="{min(width, depth) / 2}" class="shelf"/>'
        if kiln.shelf_shape == "circle"
        else f'<rect x="0" y="0" width="{width}" height="{depth}" class="shelf"/>'
    )
    exclusions = "".join(
        f'<rect x="{item.x_mm + width / 2 - item.width_mm / 2}" '
        f'y="{depth / 2 - item.y_mm - item.depth_mm / 2}" width="{item.width_mm}" '
        f'height="{item.depth_mm}" class="exclusion"><title>{escape(item.id)}</title></rect>'
        for item in kiln.exclusions
    )
    pieces = "".join(_piece_svg(piece, width, depth) for piece in shelf.placements)
    title = escape(f"Load {load_index}, shelf {shelf.index}, posts {shelf.post_height_mm} mm")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {depth + 54}"
  role="img" aria-label="{title}">
<title>{title}</title>
<style>
.shelf{{fill:#f7f2e8;stroke:#403a34;stroke-width:3}}
.piece{{fill:#7eb6a4;stroke:#173f35;stroke-width:2}}
.exclusion{{fill:#e58b7b;fill-opacity:.65;stroke:#8a2f24;stroke-width:2}}
text{{font:12px sans-serif;text-anchor:middle;dominant-baseline:middle}}
.warning{{font-weight:700;fill:#8a2f24}}
</style>
{shelf_shape}{exclusions}{pieces}
<text x="{width / 2}" y="{depth + 16}">{title}</text>
<text x="{width / 2}" y="{depth + 38}" class="warning">Operator review required</text>
</svg>
"""


def _piece_svg(piece: Placement, shelf_width: int, shelf_depth: int) -> str:
    x = piece.x_mm + shelf_width / 2
    y = shelf_depth / 2 - piece.y_mm
    label = escape(piece.unit_id)
    title = escape(f"{piece.unit_id}: {piece.name}")
    if piece.shape == "circle":
        shape = f'<circle cx="{x}" cy="{y}" r="{piece.width_mm / 2}" class="piece"/>'
    else:
        shape = (
            f'<rect x="{x - piece.width_mm / 2}" y="{y - piece.depth_mm / 2}" '
            f'width="{piece.width_mm}" height="{piece.depth_mm}" rx="4" class="piece"/>'
        )
    return f'<g><title>{title}</title>{shape}<text x="{x}" y="{y}">{label}</text></g>'


def _html(inputs: Inputs, plan: Plan) -> str:
    schedule = {entry.load_index: entry for entry in plan.schedule}
    load_sections = []
    for load in plan.loads:
        entry = schedule[load.index]
        shelf_links = "".join(
            f'<li><a href="load-{load.index:03d}-shelf-{shelf.index:02d}.svg">'
            f"Shelf {shelf.index}: {len(shelf.placements)} pieces, "
            f"{shelf.post_height_mm} mm posts</a></li>"
            for shelf in load.shelves
        )
        pieces = "".join(
            f"<tr><td>{escape(piece.unit_id)}</td><td>{escape(piece.name)}</td>"
            f"<td>{shelf.index}</td><td>{piece.x_mm}, {piece.y_mm}</td></tr>"
            for shelf in load.shelves
            for piece in shelf.placements
        )
        load_sections.append(
            f"<section><h2>Load {load.index}: {escape(load.program_id)}</h2>"
            f"<p>Start: {entry.starts_at.isoformat()} · Ready: {entry.ready_at.isoformat()} · "
            f"Estimated energy cost: {entry.cost}</p><ul>{shelf_links}</ul>"
            f"<table><thead><tr><th>Unit</th><th>Name</th><th>Shelf</th><th>x, y mm</th>"
            f"</tr></thead><tbody>{pieces}</tbody></table></section>"
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KilnFit plan — {escape(inputs.kiln.id)}</title>
<style>
body{{font:16px system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#292521}}
h1,h2{{color:#173f35}}
.warning{{border-left:5px solid #b44332;background:#fff2ef;padding:1rem}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #c9c0b5;padding:.45rem;text-align:left}}
section{{margin:2rem 0;break-inside:avoid}}
@media print{{a{{color:inherit}}}}
</style></head>
<body><h1>KilnFit candidate load plan</h1>
<p class="warning"><strong>Operator review required.</strong> {escape(WARNING)}</p>
<p>{plan.requested_units} requested · {plan.requested_units - len(plan.unplaced)} placed ·
{len(plan.unplaced)} unplaced · {len(plan.loads)} loads</p>
{"".join(load_sections)}</body></html>
"""


def _ics(inputs: Inputs, plan: Plan) -> str:
    def utc(value: datetime) -> str:
        return value.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KilnFit//EN", "CALSCALE:GREGORIAN"]
    for entry in plan.schedule:
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:kilnfit-{_ics_text(inputs.kiln.id)}-load-{entry.load_index}@local",
                f"DTSTAMP:{utc(inputs.kiln.start_at)}",
                f"DTSTART:{utc(entry.starts_at)}",
                f"DTEND:{utc(entry.ready_at)}",
                f"SUMMARY:KilnFit load {entry.load_index} - {_ics_text(entry.program_id)}",
                f"DESCRIPTION:{_ics_text(WARNING)}",
                "END:VEVENT",
            ]
        )
    return "\r\n".join([*lines, "END:VCALENDAR", ""])


def render_packet(inputs: Inputs, plan: Plan, output: Path, *, replace: bool = False) -> None:
    """Write the complete operations packet to one directory."""
    output.mkdir(parents=True, exist_ok=True)
    svg_names = [
        f"load-{load.index:03d}-shelf-{shelf.index:02d}.svg"
        for load in plan.loads
        for shelf in load.shelves
    ]
    names = [
        "plan.json",
        "placements.csv",
        "unplaced.csv",
        "schedule.ics",
        "index.html",
        *svg_names,
    ]
    existing = [output / name for name in names if (output / name).exists()]
    if existing and not replace:
        raise FileExistsError(f"output already exists: {existing[0]}")

    (output / "plan.json").write_text(
        json.dumps(plan_document(inputs, plan), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    with (output / "placements.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "load",
                "shelf",
                "unit_id",
                "ware_id",
                "name",
                "x_mm",
                "y_mm",
                "width_mm",
                "depth_mm",
                "height_mm",
                "rotated",
            ]
        )
        for load in plan.loads:
            for shelf in load.shelves:
                for piece in shelf.placements:
                    writer.writerow(
                        [
                            load.index,
                            shelf.index,
                            _csv_cell(piece.unit_id),
                            _csv_cell(piece.ware_id),
                            _csv_cell(piece.name),
                            piece.x_mm,
                            piece.y_mm,
                            piece.width_mm,
                            piece.depth_mm,
                            piece.height_mm,
                            str(piece.rotated).lower(),
                        ]
                    )
    with (output / "unplaced.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["unit_id", "ware_id", "name", "reason"])
        for item in plan.unplaced:
            writer.writerow(
                [
                    _csv_cell(item.unit_id),
                    _csv_cell(item.ware_id),
                    _csv_cell(item.name),
                    item.reason,
                ]
            )
    (output / "schedule.ics").write_text(_ics(inputs, plan), encoding="utf-8", newline="")
    (output / "index.html").write_text(_html(inputs, plan), encoding="utf-8")
    for load in plan.loads:
        for shelf in load.shelves:
            name = f"load-{load.index:03d}-shelf-{shelf.index:02d}.svg"
            (output / name).write_text(_shelf_svg(inputs, load.index, shelf), encoding="utf-8")
