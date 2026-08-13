# KilnFit research and novelty record

Date: 2026-08-12 (America/Los_Angeles)

## Decision

Build **KilnFit**, an offline planning tool that turns a pottery studio's kiln
geometry and ware list into conservative candidate kiln loads, shelf diagrams,
post-height choices, costs, and a firing calendar.

This is an opportunity hypothesis, not a promise of GitHub stars. Popularity
depends on usefulness, maintenance, community trust, presentation, and timing.

## Novelty checks

The local workspace contains 141 independent Git repositories. It is already
heavily saturated with developer-oriented linters, scanners, preflight tools,
local-first workbenches, report generators, and GitHub Actions. KilnFit was
selected specifically to avoid repeating that product shape: it consumes real
studio inventory and produces an executable operations plan rather than a list
of findings.

Projects and previously discussed directions explicitly excluded include:

- OSS First Flight, README Flightcheck, Data XRay Local, JuiceBench,
  Query Quilt, ManualCare, RepoPilot SkillForge, ShipMCP,
  Repo Stratigrapher, and Worktree Conductor.
- General repository/agent governance, release tooling, privacy scanning,
  table/document validation, game-development utilities, home-sensor tools,
  evidence packets, and generic planners.

## Candidate comparison

| Candidate | Why it was rejected or selected |
| --- | --- |
| Development environment snapshot/diff | Rejected: Snagify, envdiff, onmymachine, Patholog, and whichway already occupy the space. |
| Safe archive preflight | Rejected: zmanager, extractcode, and libarchive make a new safe-extract tool highly similar. |
| Browser extension update auditor | Rejected: crxray already compares versions, permissions, files, and endpoints; CRX Audit and crx-forensics cover adjacent analysis. It also repeats the workspace's scanner/report shape. |
| Patterned/defective fabric layout | Rejected: SVGnest (2.6k stars at research time), Deepnest (1.1k), opcut, CutOptim, and commercial textile systems cover the core nesting problem, including direction and defects. |
| Kiln loading and firing planning | **Selected**: searches found kiln controllers, glaze tools, studio queues, and simple capacity calculators, but no mature open-source end-to-end implementation of ware dimensions -> shelves/posts -> load diagrams -> firing calendar. |

GitHub's authenticated repository-search API hit its rate limit during the
final exact-keyword pass. Empty API results were therefore not used as evidence.
The decision instead combines Exa results, direct-source review, a separate
market-research pass, and the local 141-repository inventory.

## Existing products and the remaining gap

- [jbruce12000/kiln-controller](https://github.com/jbruce12000/kiln-controller)
  is a well-used open-source controller with firing profiles, simulation, and
  cost estimates. It controls hardware; it does not place a list of physical
  wares on shelves or plan a studio queue.
- [PiKiln](https://github.com/RinthLabs/PiKiln),
  [PyKiln](https://github.com/RinthLabs/PyKiln), and other ESP32/Raspberry Pi
  projects also focus on PID/control and monitoring.
- [OpenGlaze](https://github.com/KyaniteLabs/openglaze) focuses on glaze
  chemistry, recipes, and firing records.
- [kilnplan](https://apps.apple.com/tr/app/kilnplan/id6761524197?l=tr) is a
  2026 commercial iPad competitor and important evidence that visual kiln-load
  planning is useful. KilnFit's wedge is open, file-based, reproducible,
  scriptable planning plus cross-load scheduling and validation.
- [CraftCalc's kiln loading optimizer](https://craftcalc.com/solutions/kiln-loading-optimizer)
  and [ClayCalc's loading calculator](https://claycalc.com/calculators/kiln-loading-calculator)
  provide estimates, but do not expose a reproducible per-piece placement
  receipt and multi-load calendar.

## User and safety evidence

- [Rain City Clay's loading guidance](https://raincityclay.com/blog/basic-kiln-maintenance-and-loading)
  recommends grouping similar heights and filling remaining space carefully.
- [L&L Kilns' official support guidance](https://hotkilns.com/support/pottery-kiln-faqs/loading-how-place-posts-when-loading-kiln)
  emphasizes correct post counts and vertical alignment.
- Community discussions describe loading and multi-person firing queues as a
  painful paper/clipboard/spreadsheet workflow. These reports motivate the
  product, but do not make community advice an engineering safety authority.

KilnFit never controls a kiln and never claims a placement is safe. The kiln
manufacturer's manual, studio rules, qualified kiln operator, observed airflow,
ware stability, glaze behavior, and physical inspection remain authoritative.

## Why this might earn attention

- The before/after is visible: a CSV becomes printable shelf maps and a calendar.
- Geometry and inventory conservation make the demo independently verifiable.
- The project serves an underserved maker/artisan audience rather than another
  generic developer workflow.
- Zero runtime dependencies, deterministic fixtures, and JSON/CSV/SVG/ICS
  outputs make it easy to try, audit, and integrate.

## Biggest assumptions

1. Studios will record simple bounding footprints and heights for enough wares
   to save more time than data entry costs.
2. Conservative circle/rectangle envelopes are useful even though real ware has
   handles, unstable centers of mass, glaze-specific risks, and airflow needs.
3. An operator values a candidate plan and printable receipt without expecting
   automated hardware control.

The example and documentation must make those limitations conspicuous.
