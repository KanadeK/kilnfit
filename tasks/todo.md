# KilnFit v0.1.0 task list

## Task 1: Repository and CLI contract

**Acceptance criteria**

- [ ] `pyproject.toml` builds a `kilnfit` package and console script on Python 3.11+.
- [ ] `kilnfit --version`, `plan`, and `validate` parse with stable exit semantics.
- [ ] License, changelog, gitignore, and minimal README exist.

**Verification**

- [ ] Focused CLI tests fail first, then pass.
- [ ] Editable install exposes the command.

**Dependencies:** None

**Files likely touched:** `pyproject.toml`, `src/kilnfit/__init__.py`,
`src/kilnfit/cli.py`, `tests/test_cli.py`, `.gitignore`

## Task 2: Bounded input contracts

**Acceptance criteria**

- [ ] Valid JSON/CSV becomes frozen typed records with source SHA-256 hashes.
- [ ] Missing/extra/invalid/oversized/non-finite values return stable input errors.
- [ ] Quantity expansion is deterministic and capped at 10,000 units.

**Verification**

- [ ] Focused parser tests cover valid and adversarial fixtures.
- [ ] Ruff and mypy pass for the slice.

**Dependencies:** Task 1

**Files likely touched:** `src/kilnfit/models.py`, `src/kilnfit/input.py`,
`src/kilnfit/errors.py`, `tests/test_input.py`

## Task 3: Geometry and shelf placement

**Acceptance criteria**

- [ ] Circle/rectangle bounds, pairwise clearance, exclusions, and rotation work.
- [ ] Candidate search is deterministic and returns a stable no-fit reason.
- [ ] Property-style cases prove accepted placements do not overlap or leave shelves.

**Verification**

- [ ] Geometry tests fail first, then pass.
- [ ] Focused coverage includes all shape combinations.

**Dependencies:** Task 2

**Files likely touched:** `src/kilnfit/geometry.py`, `tests/test_geometry.py`

## Task 4: Loads, shelves, and compatibility

**Acceptance criteria**

- [ ] Programs never mix; declared incompatible groups never share a load.
- [ ] Post heights and total chamber height are respected while splitting loads.
- [ ] Every requested unit is placed exactly once or has a stable unplaced reason.

**Verification**

- [ ] Planner unit tests cover load splitting, rotation, height, and incompatibility.
- [ ] A 50-unit test case completes within the benchmark budget.

**Dependencies:** Task 3

**Files likely touched:** `src/kilnfit/planner.py`, `src/kilnfit/models.py`,
`tests/test_planner.py`, `tests/fixtures/planner/`

## Task 5: Independent validation

**Acceptance criteria**

- [ ] Validator rejects overlap, bounds, exclusion, vertical, program, group,
  duplicate/missing-unit, and cost/count violations.
- [ ] Validator accepts an unmodified valid plan.

**Verification**

- [ ] Each mutation has one focused failing test.

**Dependencies:** Task 4

**Files likely touched:** `src/kilnfit/validation.py`, `tests/test_validation.py`

## Task 6: Schedule and costs

**Acceptance criteria**

- [ ] Loads schedule sequentially from an offset-aware timestamp.
- [ ] Duration, cooldown, turnaround, completion, and missed deadlines are correct.
- [ ] Decimal allocations sum exactly to the configured load cost.

**Verification**

- [ ] Timezone/boundary/remainder tests pass.

**Dependencies:** Task 4

**Files likely touched:** `src/kilnfit/schedule.py`, `tests/test_schedule.py`

## Task 7: Operations packet renderers

**Acceptance criteria**

- [ ] JSON, two CSV files, ICS, HTML, and per-shelf SVGs are produced.
- [ ] External text is escaped and filenames are internally generated.
- [ ] Existing unrelated files survive `--replace`.

**Verification**

- [ ] Renderer tests parse JSON/XML/CSV/ICS and assert warning text.

**Dependencies:** Tasks 5-6

**Files likely touched:** `src/kilnfit/render.py`, `tests/test_render.py`

## Task 8: Example and end-to-end flow

**Acceptance criteria**

- [ ] Committed example has 40+ expanded units, 2+ loads, and 2+ programs.
- [ ] CLI produces and validates every artifact from the documented command.
- [ ] Two separated runs are byte-identical.

**Verification**

- [ ] E2E and determinism tests pass using real files and the console entry point.

**Dependencies:** Task 7

**Files likely touched:** `examples/community-kiln.json`,
`examples/studio-queue.csv`, `tests/test_e2e.py`, `README.md`

## Task 9: Documentation and repair path

**Acceptance criteria**

- [ ] README covers value, screenshots, quick start, acceptance, limitations, and safety.
- [ ] Repair guide maps likely symptoms to diagnostics and commands.
- [ ] ADR records dependency-free deterministic planning decision.

**Verification**

- [ ] Documentation command/link/static checks pass.

**Dependencies:** Task 8

**Files likely touched:** `README.md`, `docs/repair.md`,
`docs/decisions/0001-deterministic-file-first-planner.md`, `CONTRIBUTING.md`,
`SECURITY.md`

## Task 10: CI and release packaging

**Acceptance criteria**

- [ ] CI runs test/lint/type/build gates across supported OS/Python combinations.
- [ ] Release script builds wheel, sdist, example packet, and SHA-256 manifest.
- [ ] Clean-wheel install and package metadata checks pass.

**Verification**

- [ ] Local release gate passes before CI is trusted.

**Dependencies:** Task 9

**Files likely touched:** `.github/workflows/ci.yml`,
`.github/workflows/release.yml`, `scripts/release_check.py`,
`scripts/package_release.py`, `tests/test_release_scripts.py`

## Task 11: Review and final gate

**Acceptance criteria**

- [ ] Independent quality/security review has no unresolved high/medium findings.
- [ ] Complexity is reduced without changing the public contract.
- [ ] Full acceptance and secret/contributor checks pass from a clean state.

**Verification**

- [ ] Release-check evidence is recorded and worktree is clean.

**Dependencies:** Task 10

**Files likely touched:** finding-dependent; no scope expansion

## Task 12: Public launch and notification

**Acceptance criteria**

- [ ] Public GitHub repo, CI, annotated tag, Release, assets, checksums, topics,
  description, and contributor identity are verified.
- [ ] Downloaded release assets reproduce the documented demo and hashes.
- [ ] Gmail notification is sent only after all public checks pass.

**Verification**

- [ ] Anonymous/public URLs and release metadata return the expected commit/version.

**Dependencies:** Task 11

**Files likely touched:** none unless a verified release issue requires a patch
