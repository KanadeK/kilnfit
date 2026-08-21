from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from kilnfit.models import Kiln, LoadPlan, Placement, Program, ShelfPlan, Ware
from kilnfit.schedule import build_schedule


def test_schedule_runs_loads_sequentially_and_marks_missed_deadline() -> None:
    start = datetime.fromisoformat("2026-09-01T08:00:00-07:00")
    programs = (
        Program("glaze", "Glaze", Decimal("8"), Decimal("12"), Decimal("30")),
        Program("bisque", "Bisque", Decimal("7"), Decimal("10"), Decimal("25")),
    )
    kiln = Kiln(
        id="studio",
        shape="rectangle",
        width_mm=100,
        depth_mm=100,
        height_mm=200,
        shelf_shape="rectangle",
        shelf_width_mm=100,
        shelf_depth_mm=100,
        shelf_thickness_mm=10,
        edge_clearance_mm=5,
        vertical_clearance_mm=10,
        base_clearance_mm=10,
        top_clearance_mm=10,
        post_heights_mm=(50,),
        grid_mm=5,
        start_at=start,
        turnaround_hours=Decimal("2"),
        cost_per_kwh=Decimal("0.20"),
        programs=programs,
        exclusions=(),
    )
    urgent = Ware(
        "urgent",
        "Urgent bowl",
        1,
        "circle",
        30,
        30,
        30,
        5,
        "glaze",
        "",
        (),
        False,
        1,
        datetime.fromisoformat("2026-09-01T20:00:00-07:00"),
    )
    later = Ware(
        "later",
        "Later mug",
        1,
        "circle",
        30,
        30,
        30,
        5,
        "bisque",
        "",
        (),
        False,
        1,
        None,
    )
    loads = (
        LoadPlan(
            1,
            "glaze",
            (),
            (ShelfPlan(1, 50, (Placement.from_ware("urgent#001", urgent, 0, 0),)),),
        ),
        LoadPlan(
            2,
            "bisque",
            (),
            (ShelfPlan(1, 50, (Placement.from_ware("later#001", later, 0, 0),)),),
        ),
    )

    schedule = build_schedule(kiln, loads, (urgent, later))

    assert schedule[0].starts_at.isoformat() == "2026-09-01T08:00:00-07:00"
    assert schedule[0].ready_at.isoformat() == "2026-09-02T04:00:00-07:00"
    assert schedule[0].cost == Decimal("6.00")
    assert schedule[0].missed_deadline_units == ("urgent#001",)
    assert schedule[1].starts_at.isoformat() == "2026-09-02T06:00:00-07:00"
    assert schedule[1].cost == Decimal("5.00")

