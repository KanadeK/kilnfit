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
class Inputs:
    kiln: Kiln
    wares: tuple[Ware, ...]

