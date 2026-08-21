from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from kilnfit.geometry import find_position, fits_shelf, overlaps
from kilnfit.models import Exclusion, Kiln, Placement, Program, Ware


def make_kiln(*, shape: str = "rectangle", exclusions: tuple[Exclusion, ...] = ()) -> Kiln:
    return Kiln(
        id="test-kiln",
        shape=shape,
        width_mm=120,
        depth_mm=100,
        height_mm=300,
        shelf_shape=shape,
        shelf_width_mm=120,
        shelf_depth_mm=100,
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
        programs=(Program("glaze", "Glaze", Decimal("8"), Decimal("12"), Decimal("30")),),
        exclusions=exclusions,
    )


def make_ware(
    *,
    shape: str = "rectangle",
    width_mm: int = 40,
    depth_mm: int = 30,
    can_rotate: bool = False,
) -> Ware:
    return Ware(
        id="piece",
        name="Piece",
        quantity=1,
        shape=shape,
        width_mm=width_mm,
        depth_mm=depth_mm,
        height_mm=40,
        clearance_mm=5,
        program="glaze",
        group="",
        incompatible_groups=(),
        can_rotate=can_rotate,
        priority=0,
        due_at=None,
    )


def test_circle_placement_must_stay_inside_round_shelf() -> None:
    kiln = make_kiln(shape="circle")
    centered = Placement.from_ware("piece#001", make_ware(shape="circle"), 0, 0)
    near_edge = Placement.from_ware("piece#001", make_ware(shape="circle"), 45, 0)

    assert fits_shelf(kiln, centered)
    assert not fits_shelf(kiln, near_edge)


def test_circle_larger_than_round_shelf_never_fits() -> None:
    kiln = make_kiln(shape="circle")
    oversized = Placement.from_ware(
        "piece#001", make_ware(shape="circle", width_mm=140, depth_mm=140), 0, 0
    )

    assert not fits_shelf(kiln, oversized)


def test_rectangles_respect_pairwise_clearance() -> None:
    ware = make_ware(width_mm=40, depth_mm=30)
    first = Placement.from_ware("piece#001", ware, 0, 0)
    too_close = Placement.from_ware("piece#002", ware, 44, 0)
    clear = Placement.from_ware("piece#002", ware, 45, 0)

    assert overlaps(first, too_close)
    assert not overlaps(first, clear)


def test_find_position_avoids_exclusion_and_existing_piece() -> None:
    kiln = make_kiln(exclusions=(Exclusion("probe", -35, -30, 20, 20),))
    ware = make_ware(width_mm=30, depth_mm=20)
    existing = (Placement.from_ware("piece#001", ware, -35, 0),)

    result = find_position(kiln, ware, existing, "piece#002")

    assert result is not None
    assert result.x_mm == -5
    assert result.y_mm == -35
    assert not overlaps(existing[0], result)


def test_find_position_rotates_rectangle_only_when_needed() -> None:
    kiln = make_kiln()
    ware = make_ware(width_mm=90, depth_mm=110, can_rotate=True)

    result = find_position(kiln, ware, (), "piece#001")

    assert result is not None
    assert result.rotated is True
    assert (result.width_mm, result.depth_mm) == (110, 90)
