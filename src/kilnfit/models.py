"""Validated domain records shared by planning and rendering."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Exclusion:
    id: str
    x_mm: int
    y_mm: int
    width_mm: int
    depth_mm: int


@dataclass(frozen=True, slots=True)
class Program:
    id: str
    name: str
    duration_hours: Decimal
    cooldown_hours: Decimal
    energy_kwh: Decimal


@dataclass(frozen=True, slots=True)
class Kiln:
    id: str
    shape: str
    width_mm: int
    depth_mm: int
    height_mm: int
    shelf_shape: str
    shelf_width_mm: int
    shelf_depth_mm: int
    shelf_thickness_mm: int
    edge_clearance_mm: int
    vertical_clearance_mm: int
    base_clearance_mm: int
    top_clearance_mm: int
    post_heights_mm: tuple[int, ...]
    grid_mm: int
    start_at: datetime
    turnaround_hours: Decimal
    cost_per_kwh: Decimal
    programs: tuple[Program, ...]
    exclusions: tuple[Exclusion, ...]


@dataclass(frozen=True, slots=True)
class Ware:
    id: str
    name: str
    quantity: int
    shape: str
    width_mm: int
    depth_mm: int
    height_mm: int
    clearance_mm: int
    program: str
    group: str
    incompatible_groups: tuple[str, ...]
    can_rotate: bool
    priority: int
    due_at: datetime | None


@dataclass(frozen=True, slots=True)
class Placement:
    unit_id: str
    ware_id: str
    name: str
    shape: str
    width_mm: int
    depth_mm: int
    height_mm: int
    clearance_mm: int
    program: str
    group: str
    x_mm: int
    y_mm: int
    rotated: bool

    @classmethod
    def from_ware(
        cls,
        unit_id: str,
        ware: Ware,
        x_mm: int,
        y_mm: int,
        *,
        rotated: bool = False,
    ) -> Placement:
        width = ware.depth_mm if rotated else ware.width_mm
        depth = ware.width_mm if rotated else ware.depth_mm
        return cls(
            unit_id=unit_id,
            ware_id=ware.id,
            name=ware.name,
            shape=ware.shape,
            width_mm=width,
            depth_mm=depth,
            height_mm=ware.height_mm,
            clearance_mm=ware.clearance_mm,
            program=ware.program,
            group=ware.group,
            x_mm=x_mm,
            y_mm=y_mm,
            rotated=rotated,
        )


@dataclass(frozen=True, slots=True)
class ShelfPlan:
    index: int
    post_height_mm: int
    placements: tuple[Placement, ...]


@dataclass(frozen=True, slots=True)
class LoadPlan:
    index: int
    program_id: str
    groups: tuple[str, ...]
    shelves: tuple[ShelfPlan, ...]


@dataclass(frozen=True, slots=True)
class Unplaced:
    unit_id: str
    ware_id: str
    name: str
    reason: str


@dataclass(frozen=True, slots=True)
class ScheduleEntry:
    load_index: int
    program_id: str
    starts_at: datetime
    firing_ends_at: datetime
    ready_at: datetime
    cost: Decimal
    missed_deadline_units: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Plan:
    schema: str
    kiln_id: str
    requested_units: int
    loads: tuple[LoadPlan, ...]
    schedule: tuple[ScheduleEntry, ...]
    unplaced: tuple[Unplaced, ...]


@dataclass(frozen=True, slots=True)
class Inputs:
    kiln: Kiln
    wares: tuple[Ware, ...]
