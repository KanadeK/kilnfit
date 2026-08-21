from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from kilnfit.input import KILN_LIMIT, InputError, load_inputs


def write_valid_inputs(tmp_path: Path) -> tuple[Path, Path]:
    kiln_path = tmp_path / "kiln.json"
    kiln_path.write_text(
        json.dumps(
            {
                "schema": "kilnfit.input.v1",
                "kiln": {
                    "id": "studio-kiln",
                    "shape": "circle",
                    "width_mm": 584,
                    "depth_mm": 584,
                    "height_mm": 685,
                },
                "shelf": {
                    "shape": "circle",
                    "width_mm": 520,
                    "depth_mm": 520,
                    "thickness_mm": 16,
                    "edge_clearance_mm": 12,
                    "vertical_clearance_mm": 12,
                    "base_clearance_mm": 35,
                    "top_clearance_mm": 35,
                    "post_heights_mm": [50, 75, 100, 125, 150, 200],
                    "grid_mm": 5,
                },
                "schedule": {
                    "start_at": "2026-09-01T08:00:00-07:00",
                    "turnaround_hours": 4,
                    "cost_per_kwh": "0.18",
                },
                "programs": [
                    {
                        "id": "cone-6-glaze",
                        "name": "Cone 6 glaze",
                        "duration_hours": 9.5,
                        "cooldown_hours": 14,
                        "energy_kwh": "42.0",
                    }
                ],
                "exclusions": [
                    {
                        "id": "thermocouple",
                        "x_mm": -40,
                        "y_mm": 220,
                        "width_mm": 80,
                        "depth_mm": 40,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    wares_path = tmp_path / "wares.csv"
    with wares_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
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
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "id": "mug",
                "name": "Studio mug",
                "quantity": 3,
                "shape": "circle",
                "width_mm": 95,
                "depth_mm": 95,
                "height_mm": 105,
                "clearance_mm": 10,
                "program": "cone-6-glaze",
                "group": "food-safe",
                "incompatible_groups": "metallic|special-test",
                "can_rotate": "false",
                "priority": 80,
                "due_at": "2026-09-04T17:00:00-07:00",
            }
        )
    return kiln_path, wares_path


def test_load_inputs_returns_typed_kiln_and_wares(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)

    inputs = load_inputs(kiln_path, wares_path)

    assert inputs.kiln.id == "studio-kiln"
    assert inputs.kiln.programs[0].id == "cone-6-glaze"
    assert inputs.kiln.exclusions[0].id == "thermocouple"
    assert inputs.wares[0].quantity == 3
    assert inputs.wares[0].incompatible_groups == ("metallic", "special-test")
    assert inputs.wares[0].due_at is not None


def test_load_inputs_rejects_unknown_program(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    text = wares_path.read_text(encoding="utf-8").replace("cone-6-glaze", "cone-10")
    wares_path.write_text(text, encoding="utf-8")

    with pytest.raises(InputError, match="UNKNOWN_PROGRAM"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_non_positive_dimensions(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    text = wares_path.read_text(encoding="utf-8").replace(",95,95,105,", ",0,95,105,")
    wares_path.write_text(text, encoding="utf-8")

    with pytest.raises(InputError, match="INVALID_POSITIVE_INTEGER"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_duplicate_ware_ids(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    lines = wares_path.read_text(encoding="utf-8").splitlines()
    wares_path.write_text("\n".join([*lines, lines[-1]]) + "\n", encoding="utf-8")

    with pytest.raises(InputError, match="DUPLICATE_WARE_ID"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_non_square_circle_envelopes(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    text = wares_path.read_text(encoding="utf-8").replace(",95,95,105,", ",95,90,105,")
    wares_path.write_text(text, encoding="utf-8")

    with pytest.raises(InputError, match="CIRCLE_REQUIRES_EQUAL_DIMENSIONS"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_out_of_contract_numbers(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    text = wares_path.read_text(encoding="utf-8").replace(",80,2026-", ",101,2026-")
    wares_path.write_text(text, encoding="utf-8")

    with pytest.raises(InputError, match="INVALID_INTEGER"):
        load_inputs(kiln_path, wares_path)

    kiln_path, wares_path = write_valid_inputs(tmp_path)
    document = json.loads(kiln_path.read_text(encoding="utf-8"))
    document["shelf"]["width_mm"] = 100_001
    kiln_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(InputError, match="INVALID_INTEGER"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_invalid_physical_profile_and_control_text(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    document = json.loads(kiln_path.read_text(encoding="utf-8"))
    document["shelf"]["width_mm"] = 600
    document["shelf"]["depth_mm"] = 600
    kiln_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(InputError, match="SHELF_EXCEEDS_CHAMBER"):
        load_inputs(kiln_path, wares_path)

    kiln_path, wares_path = write_valid_inputs(tmp_path)
    document = json.loads(kiln_path.read_text(encoding="utf-8"))
    document["programs"][0]["name"] = "unsafe\ncalendar text"
    kiln_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(InputError, match="INVALID_TEXT"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_malformed_oversized_and_non_utf8_json(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    kiln_path.write_text("{", encoding="utf-8")
    with pytest.raises(InputError, match="INVALID_JSON"):
        load_inputs(kiln_path, wares_path)

    kiln_path.write_text(" " * (KILN_LIMIT + 1), encoding="utf-8")
    with pytest.raises(InputError, match="FILE_TOO_LARGE"):
        load_inputs(kiln_path, wares_path)

    kiln_path.write_bytes(b"\xff")
    with pytest.raises(InputError, match="INVALID_UTF8"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_requires_offset_timestamp_and_exact_csv_header(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    document = json.loads(kiln_path.read_text(encoding="utf-8"))
    document["schedule"]["start_at"] = "2026-09-01T08:00:00"
    kiln_path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(InputError, match="INVALID_TIMESTAMP"):
        load_inputs(kiln_path, wares_path)

    kiln_path, wares_path = write_valid_inputs(tmp_path)
    wares_path.write_text("wrong,header\n1,2\n", encoding="utf-8")
    with pytest.raises(InputError, match="INVALID_CSV_HEADER"):
        load_inputs(kiln_path, wares_path)


def test_load_inputs_rejects_numbers_that_cannot_be_scheduled(tmp_path: Path) -> None:
    kiln_path, wares_path = write_valid_inputs(tmp_path)
    document = json.loads(kiln_path.read_text(encoding="utf-8"))
    document["programs"][0]["duration_hours"] = "1e999"
    kiln_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(InputError, match="INVALID_NUMBER"):
        load_inputs(kiln_path, wares_path)

    kiln_path, wares_path = write_valid_inputs(tmp_path)
    document = json.loads(kiln_path.read_text(encoding="utf-8"))
    document["programs"][0]["duration_hours"] = "1000000000"
    kiln_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(InputError, match="SCHEDULE_OUT_OF_RANGE"):
        load_inputs(kiln_path, wares_path)
