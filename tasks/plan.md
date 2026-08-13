# Implementation plan: KilnFit v0.1.0

## Overview

Build the highest-risk path first: prove that bounded real inputs can become a
valid, deterministic multi-load plan. Add renderers and packaging only after the
geometry and inventory invariants hold.

## Architecture decisions

- Standard-library runtime keeps installation easy for non-developers and makes
  artifacts auditable.
- Versioned JSON/CSV contracts make the CLI scriptable and protect future users
  from undocumented schema drift.
- Deterministic grid packing is preferred over an opaque optimizer: validity,
  repeatability, and explainability matter more than claiming global optimality.
- Rendering consumes the validated receipt, not internal mutable state, so the
  validator and artifacts share a public source of truth.

## Dependency graph

```text
contracts/models
    -> bounded input parsing
        -> pure geometry
            -> load planner + invariant validator
                -> schedule/cost
                    -> JSON/CSV/SVG/HTML/ICS renderers
                        -> CLI + package + CI + release
```

## Phases and checkpoints

### Phase 1: contract and risk proof

- Task 1: Initialize repository/package and executable CLI contract.
- Task 2: Parse and validate bounded JSON/CSV inputs.
- Task 3: Implement tested geometry and deterministic shelf placement.

Checkpoint: focused tests pass; malformed input is safe; a mixed circle/rectangle
shelf validates without overlaps or exclusions.

### Phase 2: complete planning path

- Task 4: Implement program/compatibility grouping, shelves, loads, and unplaced reasons.
- Task 5: Add independent invariant validation.
- Task 6: Add schedule and exact Decimal cost allocation.

Checkpoint: realistic in-memory inventory expands, splits, schedules, and
conserves every requested unit.

### Phase 3: real deliverables

- Task 7: Render versioned JSON/CSV/SVG/HTML/ICS artifacts.
- Task 8: Commit realistic examples and CLI end-to-end/determinism tests.

Checkpoint: the documented command produces a printable, byte-reproducible
operations packet that independently validates.

### Phase 4: hardening and launch

- Task 9: Complete README, repair guide, ADR, contributor/security docs.
- Task 10: Add CI, release scripts, build/install/integrity gates.
- Task 11: Independent review, simplify, fix findings, and run the release gate.
- Task 12: Publish repository/tag/Release/assets, verify remotely, and notify by Gmail.

Checkpoint: every success criterion in `docs/spec.md` has recorded evidence.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Simplified footprints imply false safety | High | Conservative envelopes, explicit exclusions, no hardware control, conspicuous operator-review warning, no optimal/safe claim. |
| Grid search is too slow | Medium | 10k hard cap, configured grid, deterministic largest-first ordering, measured benchmark fixture, early no-fit checks. |
| Compatibility model is too weak | Medium | Treat groups and incompatibilities as user-owned data; never infer chemistry; report grouping decisions. |
| Output can contain markup injection | Medium | Escape all external strings in HTML/SVG/XML and test adversarial fixture names. |
| Project looks like another report generator | Medium | README leads with real 50-piece transformation, coordinates, multi-load result, and invariant validation—not a score or dashboard. |
| GitHub/API availability blocks launch | Medium | Complete and package locally, verify auth early, retry only safe operations, never claim release until public state is checked. |

## Open questions

None for the approved v0.1.0 boundary.
