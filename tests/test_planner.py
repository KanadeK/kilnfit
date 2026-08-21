from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from kilnfit.models import Inputs, Kiln, Program, Ware
from kilnfit.planner import load_height_mm, plan_loads


def make_kiln() -> Kiln:
    return Kiln(
        id="studio",
        shape="rectangle",
        width_mm=140,
        depth_mm=120,
        height_mm=150,
        shelf_shape="rectangle",
        shelf_width_mm=140,
        shelf_depth_mm=120,
        shelf_thickness_mm=10,
        edge_clearance_mm=5,
        vertical_clearance_mm=10,
        base_clearance_mm=10,
        top_clearance_mm=10,
        post_heights_mm=(50, 75, 100),
        grid_mm=5,
        start_at=datetime.fromisoformat("2026-09-01T08:00:00-07:00"),
        turnaround_hours=Decimal("2"),
        cost_per_kwh=Decimal("0.20"),
        programs=(
            Program("glaze", "Glaze", Decimal("8"), Decimal("12"), Decimal("30")),
            Program("bisque", "Bisque", Decimal("7"), Decimal("10"), Decimal("25")),
        ),
        exclusions=(),
    )


def make_ware(
    ware_id: str,
    *,
    quantity: int = 1,
    program: str = "glaze",
    group: str = "",
    incompatible: tuple[str, ...] = (),
    height_mm: int = 40,
    priority: int = 0,
    due_at: datetime | None = None,
) -> Ware:
    return Ware(
        id=ware_id,
        name=ware_id.title(),
        quantity=quantity,
        shape="rectangle",
        width_mm=50,
        depth_mm=40,
        height_mm=height_mm,
        clearance_mm=5,
        program=program,
        group=group,
        incompatible_groups=incompatible,
        can_rotate=True,
        priority=priority,
        due_at=due_at,
    )


def test_plan_conserves_units_and_separates_programs() -> None:
    inputs = Inputs(
        kiln=make_kiln(),
        wares=(
            make_ware("mug", quantity=5, program="glaze"),
            make_ware("bowl", quantity=2, program="bisque"),
        ),
    )

    plan = plan_loads(inputs)

    placed = [
        piece.unit_id for load in plan.loads for shelf in load.shelves for piece in shelf.placements
    ]
    assert set(placed) == {
        "mug#001",
        "mug#002",
        "mug#003",
        "mug#004",
        "mug#005",
        "bowl#001",
        "bowl#002",
    }
    assert not plan.unplaced
    assert {load.program_id for load in plan.loads} == {"glaze", "bisque"}
    assert all(
        load_height_mm(inputs.kiln, load.shelves) <= inputs.kiln.height_mm for load in plan.loads
    )
    assert plan_loads(inputs) == plan


def test_plan_separates_declared_incompatible_groups() -> None:
    inputs = Inputs(
        kiln=make_kiln(),
        wares=(
            make_ware("food", group="food-safe", incompatible=("metallic",)),
            make_ware("lustre", group="metallic"),
        ),
    )

    plan = plan_loads(inputs)

    assert len(plan.loads) == 2
    assert plan.loads[0].groups == ("food-safe",)
    assert plan.loads[1].groups == ("metallic",)


def test_plan_reports_piece_too_tall_for_available_posts() -> None:
    inputs = Inputs(kiln=make_kiln(), wares=(make_ware("vase", height_mm=110),))

    plan = plan_loads(inputs)

    assert not plan.loads
    assert len(plan.unplaced) == 1
    assert plan.unplaced[0].unit_id == "vase#001"
    assert plan.unplaced[0].reason == "NO_POST_HEIGHT"


def test_plan_orders_urgent_work_before_higher_priority_without_deadline() -> None:
    inputs = Inputs(
        kiln=make_kiln(),
        wares=(
            make_ware("later", priority=100),
            make_ware(
                "urgent",
                priority=1,
                due_at=datetime.fromisoformat("2026-09-02T17:00:00-07:00"),
            ),
        ),
    )

    plan = plan_loads(inputs)

    first_piece = plan.loads[0].shelves[0].placements[0]
    assert first_piece.unit_id == "urgent#001"
