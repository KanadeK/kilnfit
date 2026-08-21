# KilnFit

## Problem statement

How might we help small pottery studios turn a mixed queue of real wares into
reviewable kiln loads and a firing calendar, without connecting to kiln hardware
or pretending that simplified geometry replaces an experienced kiln operator?

## Target user and success

The primary user is a community-studio technician, teaching studio, or solo
production potter who currently uses a clipboard or spreadsheet to group work,
then reasons about shelf height and placement by hand.

The first release succeeds when a user can run one command against documented
CSV/JSON inputs and receive a complete, deterministic plan whose placements,
clearances, load membership, vertical height, and inventory counts validate.

## Recommended direction

Build a conservative, file-first planning engine. A kiln profile describes the
usable chamber, shelf, post sizes, exclusions, firing programs, time, and energy.
A ware CSV describes bounded circle or rectangle footprints, height, quantity,
program, deadline, clearance, and user-declared compatibility groups. KilnFit
groups compatible work, packs shelf layers, selects post heights, splits loads,
and emits a printable operations packet.

This is deliberately not a kiln-management SaaS or a controller. The useful
artifact is a reproducible candidate plan that a human operator can inspect,
annotate physically, and reject if real-world considerations disagree.

## Key assumptions to validate

- [x] Bounding-box/circle entry is fast enough for the committed 46-piece
      technical sample; real-studio observation remains future validation.
- [ ] Conservative packing removes meaningful clerical work. Validate by
      comparing the generated loads with a manual plan and recording corrections.
- [ ] Operators trust a transparent candidate plan more than an opaque optimum.
      Validate by exposing every placement, exclusion, rule, and unplaced reason.

## MVP scope

- One kiln profile per run; round or rectangular chamber and shelf.
- Circle and axis-aligned rectangle ware envelopes; optional 90-degree rotation.
- Multiple quantities, per-item clearance, firing program, declared group,
  declared incompatible groups, priority, and deadline.
- Deterministic shelf packing, discrete post-height choice, multi-load splitting,
  sequential scheduling, energy-cost estimates, and invariant validation.
- Versioned JSON receipt, placement/unplaced CSV, one SVG per shelf, printable
  HTML index, and ICS calendar.
- Example data large enough to require multiple loads.

## Not doing (and why)

- **No kiln control, PID, SSR, thermocouple, or start/stop commands** — a planning
  aid must not become an unqualified high-temperature control system.
- **No chemistry or safety inference** — clay/glaze compatibility is studio data,
  not something v0.1 guesses.
- **No arbitrary 3D mesh packing** — false geometric precision would obscure
  the assumptions and delay a useful, testable release.
- **No cloud account, database, or collaborative UI** — files are enough to test
  the core job and keep studio data portable.
- **No claim of optimality** — the heuristic is deterministic and explainable;
  it produces a valid candidate, not a proof of global optimum.
- **No PDF dependency in v0.1** — printable HTML/SVG works everywhere and keeps
  the runtime dependency-free.

## Open questions

- Which real studio columns should become optional templates after v0.1?
- Should a later release support manual pinned placements and non-rectangular
  conservative polygons?
- Which operator corrections are valuable enough to record as reusable rules?
