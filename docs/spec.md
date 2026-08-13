# Spec: KilnFit v0.1.0

## Objective

KilnFit is a dependency-free Python CLI that converts a kiln JSON file and ware
CSV into conservative candidate loads, shelf diagrams, post choices, costs, and
a firing calendar. It serves pottery-studio operators and must produce real,
inspectable artifacts rather than a UI shell.

It does **not** control equipment or certify safety. Every rendered artifact
must say that the plan requires operator review and the manufacturer/studio rules
remain authoritative.

## Tech stack

- CPython 3.11, 3.12, 3.13, and 3.14.
- Python standard library only at runtime.
- `hatchling>=1.27,<2` as the PEP 517 build backend.
- `pytest`, `pytest-cov`, `ruff`, `mypy`, `build`, and `twine` as development
  dependencies.
- GitHub Actions for Linux/Windows/macOS tests and release artifact checks.

The packaging layout follows the current PyPA `pyproject.toml` guidance:
https://packaging.python.org/en/latest/guides/writing-pyproject-toml/

CSV uses Python's documented `csv.DictReader`/`DictWriter` behavior:
https://docs.python.org/3/library/csv.html

Generated HTML must use `html.escape` for every external string:
https://docs.python.org/3/library/html.html#html.escape

CI follows GitHub's Python build/test guidance:
https://docs.github.com/en/actions/tutorials/build-and-test-code/python

## Commands

```powershell
# Bootstrap
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -e ".[dev]"

# Core acceptance
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=kilnfit --cov-report=term-missing --cov-fail-under=90
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy src
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe -m twine check dist\*

# Real demo
.\.venv\Scripts\kilnfit.exe plan --kiln examples\community-kiln.json --wares examples\studio-queue.csv --out build\demo
.\.venv\Scripts\kilnfit.exe validate build\demo\plan.json
```

POSIX commands use `.venv/bin/python` and `.venv/bin/kilnfit`.

## Public CLI contract

```text
kilnfit plan --kiln KILN.json --wares WARES.csv --out DIRECTORY [--replace]
kilnfit validate PLAN.json
kilnfit --version
```

Exit codes:

- `0`: command succeeded; `plan` placed every requested unit.
- `2`: command-line or input validation error.
- `3`: artifacts were produced, but one or more units are unplaced.
- `4`: an internal invariant failed; this is a bug, not user input.

`--replace` may overwrite only KilnFit's known generated filenames. It must not
delete the output directory or unrelated files.

## Input contract

### Kiln JSON (`kilnfit.input.v1`)

Required top-level fields:

```json
{
  "schema": "kilnfit.input.v1",
  "kiln": {
    "id": "community-01",
    "shape": "circle",
    "width_mm": 584,
    "depth_mm": 584,
    "height_mm": 685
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
    "grid_mm": 5
  },
  "schedule": {
    "start_at": "2026-09-01T08:00:00-07:00",
    "turnaround_hours": 4,
    "cost_per_kwh": "0.18"
  },
  "programs": [
    {
      "id": "cone-6-glaze",
      "name": "Cone 6 glaze",
      "duration_hours": 9.5,
      "cooldown_hours": 14,
      "energy_kwh": "42.0"
    }
  ],
  "exclusions": [
    {"id": "thermocouple", "x_mm": 0, "y_mm": 240, "width_mm": 80, "depth_mm": 40}
  ]
}
```

Coordinates are shelf-centered millimeters; `x` grows right and `y` grows up.
Exclusions are conservative rectangles applied to every shelf. All dimensions
must be finite and positive; IDs are unique, trimmed, and at most 100 characters.

### Ware CSV

Required columns:

```text
id,name,quantity,shape,width_mm,depth_mm,height_mm,clearance_mm,program,group,incompatible_groups,can_rotate,priority,due_at
```

- `shape`: `circle` or `rectangle`. A circle requires equal width/depth.
- `quantity`: integer 1..10000; total expanded units across the file <=10000.
- `group`: studio-defined compatibility label, or empty.
- `incompatible_groups`: `|`-separated labels. The relation is treated as
  symmetric even if declared on only one row.
- `can_rotate`: `true`/`false`; ignored for circles.
- `priority`: integer 0..100; larger is earlier within the same deadline.
- `due_at`: ISO-8601 timestamp with explicit UTC offset, or empty.

The JSON file is capped at 1 MiB and CSV at 10 MiB. Numbers must be finite,
dimensions <=100000 mm, and text fields <=200 characters.

## Output contract (`kilnfit.plan.v1`)

The output directory contains:

- `plan.json`: self-contained, versioned receipt with source SHA-256 hashes,
  normalized inputs, loads, shelves, placements, schedule, costs, unplaced units,
  planner version, warnings, and an invariant summary.
- `placements.csv`: one row per placed unit.
- `unplaced.csv`: one row per unplaced unit with stable reason code/message.
- `schedule.ics`: one VEVENT per load with deterministic UID.
- `index.html`: printable overview with embedded links to shelf SVGs.
- `load-XXX-shelf-XX.svg`: centered, dimensioned shelf map with exclusions,
  pieces, IDs, post-height label, and review warning.

JSON keys and array order are deterministic. External text is never interpreted
as HTML, shell, format string, or file path. Generated filenames derive only from
internal load/shelf indexes.

## Planning rules

1. Expand quantities into stable unit IDs (`ware-id#001`).
2. Sort by deadline (missing last), priority descending, height descending,
   footprint area descending, then unit ID.
3. Never mix programs in a load.
4. Never mix groups when either group declares the other incompatible.
5. Place units on a grid using deterministic bottom-left search. A placement
   must fit the shelf, avoid exclusions, and maintain pairwise clearance.
6. Rectangles may rotate 90 degrees only when `can_rotate=true`.
7. A shelf's post height is the smallest configured height that is at least the
   tallest placed unit plus vertical clearance.
8. A load's vertical use is base clearance + each shelf thickness + each shelf
   post height + top clearance. It must not exceed chamber height.
9. When a unit cannot fit any existing shelf/load, start a shelf or load if
   possible; otherwise emit a stable unplaced reason.
10. Schedule loads sequentially from `start_at` using program duration, cooldown,
    and turnaround. Flag deadlines missed by calculated completion time.
11. Allocate each load's energy cost equally per placed unit using `Decimal`,
    with the final unit receiving the exact rounding remainder.

No claim of optimality is made.

## Project structure

```text
src/kilnfit/            package source
  cli.py                argument parsing and stable exit semantics
  models.py             frozen validated domain records
  input.py              bounded JSON/CSV parsing and hashing
  geometry.py           pure shelf/collision predicates and placement search
  planner.py            grouping, layers, loads, and conservation
  schedule.py           deterministic timestamps and Decimal cost allocation
  render.py             JSON/CSV/SVG/HTML/ICS output
  validation.py         independent plan invariant checker
tests/                  unit and integration tests
examples/               committed realistic input fixtures and expected README flow
docs/                   research, contracts, decisions, and repair guide
tasks/                  implementation plan and checklist
scripts/                release and secret/integrity checks
```

## Code style

Pure domain functions accept validated records and return new values:

```python
def choose_post_height(required_mm: Decimal, available_mm: tuple[Decimal, ...]) -> Decimal | None:
    """Return the smallest available height that safely clears the shelf."""
    return next((height for height in available_mm if height >= required_mm), None)
```

- `snake_case` functions/variables; `PascalCase` types; stable upper-case reason
  codes in serialized output.
- Frozen dataclasses, explicit types, `Decimal` for money/dimensions stored in
  receipts, and no hidden global state.
- Boundary errors use `InputError(code, message, location)`; internal invariant
  failures use `InvariantError`.

## Testing strategy

- Unit tests: parsing, geometry predicates, circle/rectangle/exclusion cases,
  rotation, post selection, group incompatibility, scheduling, cost remainder,
  HTML escaping, and stable ordering.
- Property-style deterministic loops: generated small layouts validate no
  overlap/out-of-bounds and exact inventory conservation without third-party
  property-test dependencies.
- Integration: example input produces multiple loads and every artifact; a
  second run in a separate directory is byte-identical.
- CLI: documented exit codes, malformed/oversized input, non-empty output,
  `--replace`, unplaced behavior, and installed console script.
- Independent validator: mutate a valid plan to overlap/out-of-bounds/count
  mismatch and prove validation fails.
- Coverage gate: >=90% line coverage for `src/kilnfit`.

## Boundaries

### Always do

- Validate all external input before planning.
- Escape every external string in HTML/SVG/XML.
- Preserve deterministic ordering and record source hashes.
- Run focused tests during each slice and the full gate before commits/releases.
- Display the operator-review warning in every human-facing artifact.

### Ask first

- Add a runtime dependency, network access, cloud storage, device integration,
  or a new input schema version.
- Publish to a package index other than GitHub Releases.

### Never do

- Control, start, stop, or configure kiln hardware.
- Infer glaze/clay safety or silently relax user-declared constraints.
- Execute input content, embed it unescaped, or derive arbitrary output paths.
- Commit credentials, build output, local virtual environments, or user data.
- delete an operator's output directory recursively.

## Success criteria

1. The committed example expands at least 40 units and requires at least two
   loads across at least two firing programs.
2. All placed units pass shelf bounds, exclusion, clearance, post-height, chamber
   height, program, and compatibility validation.
3. Requested units equal placed plus unplaced units exactly.
4. Two separated demo runs are byte-identical.
5. Malformed, oversized, non-finite, traversal-like, and markup-bearing inputs
   fail safely or render escaped.
6. Unit/integration/CLI tests pass on supported platforms; coverage >=90%; Ruff,
   mypy, build, Twine, secret scan, and release integrity checks pass.
7. A clean virtual environment can install the built wheel, run the example,
   and validate the resulting plan.
8. The public GitHub repository, CI, annotated `v0.1.0` tag, Release notes,
   wheel/sdist/example bundle/checksums, and contributor identity are verified.
9. README contains exact acceptance commands and symptom-based repair steps.

## Open questions

None block v0.1.0. Future polygon/pinning/template work remains explicitly out
of scope until users validate the bounding-envelope workflow.
