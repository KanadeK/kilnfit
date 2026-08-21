"""Turn planned loads into a sequential firing calendar."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from kilnfit.models import Kiln, LoadPlan, ScheduleEntry, Ware


def build_schedule(
    kiln: Kiln,
    loads: tuple[LoadPlan, ...],
    wares: tuple[Ware, ...],
) -> tuple[ScheduleEntry, ...]:
    """Schedule loads in plan order and calculate their energy cost."""
    programs = {program.id: program for program in kiln.programs}
    due_by_unit = {
        f"{ware.id}#{number:03d}": ware.due_at
        for ware in wares
        for number in range(1, ware.quantity + 1)
    }
    current = kiln.start_at
    entries: list[ScheduleEntry] = []
    for load in loads:
        program = programs[load.program_id]
        firing_ends = current + timedelta(hours=float(program.duration_hours))
        ready = firing_ends + timedelta(hours=float(program.cooldown_hours))
        unit_ids = (
            piece.unit_id
            for shelf in load.shelves
            for piece in shelf.placements
        )
        missed = tuple(
            unit_id
            for unit_id in unit_ids
            if (due := due_by_unit[unit_id]) is not None and ready > due
        )
        entries.append(
            ScheduleEntry(
                load_index=load.index,
                program_id=load.program_id,
                starts_at=current,
                firing_ends_at=firing_ends,
                ready_at=ready,
                cost=(program.energy_kwh * kiln.cost_per_kwh).quantize(Decimal("0.01")),
                missed_deadline_units=missed,
            )
        )
        current = ready + timedelta(hours=float(kiln.turnaround_hours))
    return tuple(entries)
