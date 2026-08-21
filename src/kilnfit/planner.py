"""Build conservative shelf and load plans from validated inputs."""

from __future__ import annotations

from collections.abc import Iterable

from kilnfit.geometry import find_position
from kilnfit.models import Inputs, Kiln, LoadPlan, Plan, ShelfPlan, Unplaced, Ware
from kilnfit.schedule import build_schedule


def choose_post_height(required_mm: int, available_mm: tuple[int, ...]) -> int | None:
    """Return the smallest available post height meeting the clearance."""
    return next((height for height in available_mm if height >= required_mm), None)


def load_height_mm(kiln: Kiln, shelves: Iterable[ShelfPlan]) -> int:
    """Calculate the total chamber height consumed by a load."""
    return (
        kiln.base_clearance_mm
        + kiln.top_clearance_mm
        + sum(kiln.shelf_thickness_mm + shelf.post_height_mm for shelf in shelves)
    )


def _incompatibilities(wares: tuple[Ware, ...]) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for ware in wares:
        if not ware.group:
            continue
        result.setdefault(ware.group, set()).update(ware.incompatible_groups)
        for other in ware.incompatible_groups:
            result.setdefault(other, set()).add(ware.group)
    return result


def _compatible(group: str, existing: tuple[str, ...], rules: dict[str, set[str]]) -> bool:
    return not group or all(other not in rules.get(group, set()) for other in existing)


def _add_to_load(
    kiln: Kiln,
    load: LoadPlan,
    ware: Ware,
    unit_id: str,
    rules: dict[str, set[str]],
) -> LoadPlan | None:
    if load.program_id != ware.program or not _compatible(ware.group, load.groups, rules):
        return None

    for shelf_offset, shelf in enumerate(load.shelves):
        placement = find_position(kiln, ware, shelf.placements, unit_id)
        if placement is None:
            continue
        tallest = max(placement.height_mm, *(piece.height_mm for piece in shelf.placements))
        post_height = choose_post_height(
            tallest + kiln.vertical_clearance_mm,
            kiln.post_heights_mm,
        )
        if post_height is None:
            continue
        replacement = ShelfPlan(
            index=shelf.index,
            post_height_mm=post_height,
            placements=(*shelf.placements, placement),
        )
        shelves = (*load.shelves[:shelf_offset], replacement, *load.shelves[shelf_offset + 1 :])
        if load_height_mm(kiln, shelves) <= kiln.height_mm:
            groups = tuple(sorted({*load.groups, ware.group} - {""}))
            return LoadPlan(load.index, load.program_id, groups, shelves)

    placement = find_position(kiln, ware, (), unit_id)
    post_height = choose_post_height(
        ware.height_mm + kiln.vertical_clearance_mm,
        kiln.post_heights_mm,
    )
    if placement is None or post_height is None:
        return None
    shelf = ShelfPlan(len(load.shelves) + 1, post_height, (placement,))
    shelves = (*load.shelves, shelf)
    if load_height_mm(kiln, shelves) > kiln.height_mm:
        return None
    groups = tuple(sorted({*load.groups, ware.group} - {""}))
    return LoadPlan(load.index, load.program_id, groups, shelves)


def _expanded_wares(wares: tuple[Ware, ...]) -> list[tuple[Ware, str]]:
    expanded = [
        (ware, f"{ware.id}#{number:03d}")
        for ware in wares
        for number in range(1, ware.quantity + 1)
    ]
    return sorted(
        expanded,
        key=lambda item: (
            item[0].due_at is None,
            item[0].due_at.timestamp() if item[0].due_at else 0,
            -item[0].priority,
            -item[0].height_mm,
            -(item[0].width_mm * item[0].depth_mm),
            item[1],
        ),
    )


def plan_loads(inputs: Inputs) -> Plan:
    """Create a deterministic plan in which every requested unit is accounted for."""
    loads: list[LoadPlan] = []
    unplaced: list[Unplaced] = []
    rules = _incompatibilities(inputs.wares)
    expanded = _expanded_wares(inputs.wares)

    for ware, unit_id in expanded:
        required_post = choose_post_height(
            ware.height_mm + inputs.kiln.vertical_clearance_mm,
            inputs.kiln.post_heights_mm,
        )
        if required_post is None:
            unplaced.append(Unplaced(unit_id, ware.id, ware.name, "NO_POST_HEIGHT"))
            continue
        if find_position(inputs.kiln, ware, (), unit_id) is None:
            unplaced.append(Unplaced(unit_id, ware.id, ware.name, "NO_SHELF_FIT"))
            continue

        placed = False
        for load_offset, load in enumerate(loads):
            updated = _add_to_load(inputs.kiln, load, ware, unit_id, rules)
            if updated is not None:
                loads[load_offset] = updated
                placed = True
                break
        if placed:
            continue

        empty_load = LoadPlan(len(loads) + 1, ware.program, (), ())
        new_load = _add_to_load(inputs.kiln, empty_load, ware, unit_id, rules)
        if new_load is None:
            unplaced.append(Unplaced(unit_id, ware.id, ware.name, "NO_CHAMBER_HEIGHT"))
        else:
            loads.append(new_load)

    return Plan(
        schema="kilnfit.plan.v1",
        kiln_id=inputs.kiln.id,
        requested_units=len(expanded),
        loads=tuple(loads),
        schedule=build_schedule(inputs.kiln, tuple(loads), inputs.wares),
        unplaced=tuple(unplaced),
    )
