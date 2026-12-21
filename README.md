# KilnFit

[![CI](https://github.com/KanadeK/kilnfit/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/kilnfit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/kilnfit)](https://github.com/KanadeK/kilnfit/releases)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

Turn a pottery studio's kiln profile and ware queue into conservative candidate
loads, shelf maps, post choices, estimated energy costs, and a firing calendar.
KilnFit is an offline Python CLI with no runtime dependencies.

> **Safety boundary:** KilnFit does not control a kiln and does not certify a
> loading plan. A qualified operator must check every placement against the
> kiln manual, studio rules, stability, glaze behavior, and airflow.

```text
kiln JSON + ware CSV
        ↓
bounded input validation → deterministic shelf/load planning
        ↓
independent receipt validation → JSON + CSV + SVG + HTML + ICS packet
```

The committed example expands 46 pieces across two firing programs. It produces
three valid candidate loads with every unit accounted for.

![Example KilnFit shelf map showing twelve mugs, one bowl, and a thermocouple exclusion](docs/assets/example-shelf.svg)

## Why this exists

Open-source kiln projects largely focus on controllers, firing profiles, or
glaze chemistry. KilnFit covers a different job: translating a queue of physical
wares into reviewable shelf placements and a multi-load schedule. The
[research and novelty record](docs/research.md) lists the compared projects and
the limits of that conclusion. GitHub attention cannot be guaranteed; the bet is
that an inspectable before/after artifact is useful to an underserved studio
workflow.

## Quick start

Python 3.11 or newer is required.

### Windows PowerShell

```powershell
git clone https://github.com/KanadeK/kilnfit.git
cd kilnfit
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\kilnfit.exe plan --kiln examples\community-kiln.json --wares examples\studio-queue.csv --out build\demo
.\.venv\Scripts\kilnfit.exe validate build\demo\plan.json
start build\demo\index.html
```

### macOS / Linux

```bash
git clone https://github.com/KanadeK/kilnfit.git
cd kilnfit
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/kilnfit plan --kiln examples/community-kiln.json --wares examples/studio-queue.csv --out build/demo
.venv/bin/kilnfit validate build/demo/plan.json
open build/demo/index.html  # use xdg-open on Linux
```

Expected terminal summary:

```text
planned: 46 requested, 46 placed, 0 unplaced, 3 loads
valid: 46 placed, 0 unplaced, 3 loads
```

## What the packet contains

| File | Purpose |
| --- | --- |
| `index.html` | Printable load overview and links to every shelf map |
| `load-XXX-shelf-XX.svg` | Dimensionally scaled shelf, exclusions, IDs, and post height |
| `plan.json` | Versioned, self-contained receipt used by `kilnfit validate` |
| `placements.csv` | One row per placed unit |
| `unplaced.csv` | Stable reason for every unit the planner could not place |
| `schedule.ics` | One calendar event per kiln load |

Inputs are documented by the working
[`community-kiln.json`](examples/community-kiln.json) and
[`studio-queue.csv`](examples/studio-queue.csv) examples. Coordinates are
shelf-centered millimeters. Supported footprints are circles and axis-aligned
rectangles; rectangles may opt into 90-degree rotation. Compatibility is
declared by the studio, never inferred.

## CLI contract

```text
kilnfit plan --kiln KILN.json --wares WARES.csv --out DIRECTORY [--replace]
kilnfit validate PLAN.json
kilnfit --version
```

Exit codes:

- `0`: success, and `plan` placed every unit.
- `2`: command-line, input, file, or edited-plan validation error.
- `3`: the packet was written, but some units are listed in `unplaced.csv`.
- `4`: KilnFit generated a receipt that failed its own invariants; do not use it.

`--replace` overwrites only KilnFit's known generated filenames. It never
recursively deletes the output directory and preserves unrelated operator files.

## Acceptance commands

Run these from the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy src
.\.venv\Scripts\python.exe -m pytest --cov=kilnfit --cov-report=term-missing --cov-fail-under=90
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe -m twine check dist\*
.\.venv\Scripts\kilnfit.exe plan --kiln examples\community-kiln.json --wares examples\studio-queue.csv --out build\acceptance --replace
.\.venv\Scripts\kilnfit.exe validate build\acceptance\plan.json
```

If a command fails, use the symptom-to-command table in
[docs/repair.md](docs/repair.md). In particular, a broken shared Windows temp
directory can be bypassed without skipping tests by adding
`--basetemp=.pytest-tmp/local` to the pytest command.

## Planning model and limits

KilnFit uses deterministic bottom-left grid search. It respects shelf bounds,
edge and per-piece clearance, rectangular exclusions, discrete post heights,
total chamber height, firing programs, and declared incompatible groups. Loads
are scheduled sequentially from the configured start time, and costs use
`Decimal` arithmetic. The receipt retains normalized ware specifications, and
the validator recomputes geometry, inventory, load groups, deadline flags,
schedule times, and costs from those specifications.

This is a conservative heuristic, not a global packing optimum or a physical
simulation. It does not understand handles, center of mass, glaze runs, thermal
mass, airflow, witness cones, or manufacturer-specific placement rules. See
[ADR-0001](docs/decisions/0001-file-first-deterministic-planner.md) for the
tradeoff.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the focused development workflow and
[SECURITY.md](SECURITY.md) for private vulnerability reporting. Changes that add
hardware control, chemistry inference, cloud accounts, or hidden network access
are outside this project's safety boundary.

KilnFit is available under the [MITNC-1.0](LICENSE).
