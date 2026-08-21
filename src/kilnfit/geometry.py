"""Pure geometry predicates and deterministic grid placement."""

from __future__ import annotations

from collections.abc import Sequence

from kilnfit.models import Exclusion, Kiln, Placement, Ware


def fits_shelf(kiln: Kiln, piece: Placement) -> bool:
    """Return whether a piece's conservative footprint fits the usable shelf."""
    half_width = kiln.shelf_width_mm / 2
    half_depth = kiln.shelf_depth_mm / 2
    edge = kiln.edge_clearance_mm
    if kiln.shelf_shape == "rectangle":
        return (
            abs(piece.x_mm) + piece.width_mm / 2 + edge <= half_width
            and abs(piece.y_mm) + piece.depth_mm / 2 + edge <= half_depth
        )

    radius = min(half_width, half_depth) - edge
    if piece.shape == "circle":
        available_radius = radius - piece.width_mm / 2
        return (
            available_radius >= 0
            and piece.x_mm * piece.x_mm + piece.y_mm * piece.y_mm <= available_radius**2
        )
    half_piece_width = piece.width_mm / 2
    half_piece_depth = piece.depth_mm / 2
    return all(
        x * x + y * y <= radius * radius
        for x in (piece.x_mm - half_piece_width, piece.x_mm + half_piece_width)
        for y in (piece.y_mm - half_piece_depth, piece.y_mm + half_piece_depth)
    )


def _footprints_overlap(
    left_shape: str,
    left_width: int,
    left_depth: int,
    left_x: int,
    left_y: int,
    right_shape: str,
    right_width: int,
    right_depth: int,
    right_x: int,
    right_y: int,
    clearance: int,
) -> bool:
    dx = abs(left_x - right_x)
    dy = abs(left_y - right_y)
    if left_shape == right_shape == "circle":
        distance = left_width / 2 + right_width / 2 + clearance
        return dx * dx + dy * dy < distance * distance
    if left_shape == right_shape == "rectangle":
        return (
            dx < left_width / 2 + right_width / 2 + clearance
            and dy < left_depth / 2 + right_depth / 2 + clearance
        )

    if left_shape == "circle":
        circle_radius = left_width / 2
        circle_x, circle_y = left_x, left_y
        rect_width, rect_depth = right_width, right_depth
        rect_x, rect_y = right_x, right_y
    else:
        circle_radius = right_width / 2
        circle_x, circle_y = right_x, right_y
        rect_width, rect_depth = left_width, left_depth
        rect_x, rect_y = left_x, left_y
    nearest_x = max(rect_x - rect_width / 2, min(circle_x, rect_x + rect_width / 2))
    nearest_y = max(rect_y - rect_depth / 2, min(circle_y, rect_y + rect_depth / 2))
    distance = circle_radius + clearance
    return (circle_x - nearest_x) ** 2 + (circle_y - nearest_y) ** 2 < distance**2


def overlaps(left: Placement, right: Placement) -> bool:
    """Return whether two pieces violate their requested surface clearance."""
    return _footprints_overlap(
        left.shape,
        left.width_mm,
        left.depth_mm,
        left.x_mm,
        left.y_mm,
        right.shape,
        right.width_mm,
        right.depth_mm,
        right.x_mm,
        right.y_mm,
        max(left.clearance_mm, right.clearance_mm),
    )


def _hits_exclusion(piece: Placement, exclusion: Exclusion) -> bool:
    return _footprints_overlap(
        piece.shape,
        piece.width_mm,
        piece.depth_mm,
        piece.x_mm,
        piece.y_mm,
        "rectangle",
        exclusion.width_mm,
        exclusion.depth_mm,
        exclusion.x_mm,
        exclusion.y_mm,
        piece.clearance_mm,
    )


def is_valid_position(
    kiln: Kiln,
    piece: Placement,
    existing: Sequence[Placement],
) -> bool:
    """Check shelf bounds, exclusions, and previously placed footprints."""
    return (
        fits_shelf(kiln, piece)
        and not any(_hits_exclusion(piece, exclusion) for exclusion in kiln.exclusions)
        and not any(overlaps(piece, placed) for placed in existing)
    )


def find_position(
    kiln: Kiln,
    ware: Ware,
    existing: Sequence[Placement],
    unit_id: str,
) -> Placement | None:
    """Find the first valid position in deterministic bottom-left grid order."""
    orientations = (False, True) if ware.can_rotate and ware.width_mm != ware.depth_mm else (False,)
    half_width = kiln.shelf_width_mm // 2
    half_depth = kiln.shelf_depth_mm // 2
    for rotated in orientations:
        for y_mm in range(-half_depth, half_depth + 1, kiln.grid_mm):
            for x_mm in range(-half_width, half_width + 1, kiln.grid_mm):
                candidate = Placement.from_ware(
                    unit_id,
                    ware,
                    x_mm,
                    y_mm,
                    rotated=rotated,
                )
                if is_valid_position(kiln, candidate, existing):
                    return candidate
    return None
