# ADR-0001: File-first deterministic planning

## Status

Accepted

## Date

2026-08-21

## Context

Pottery studios need a reviewable bridge between a mixed ware queue and actual
kiln loading. Physical loading is safety-sensitive and contains details that a
simple software model cannot infer. The first release also needs to be easy to
try, audit, test, and integrate without an account or hosted service.

## Decision

KilnFit is a dependency-free Python CLI. It accepts versioned local JSON/CSV,
uses conservative circle/rectangle envelopes and deterministic bottom-left grid
search, and emits open JSON/CSV/SVG/HTML/ICS files. A second validation pass
recomputes physical and bookkeeping invariants from the serialized receipt.

The result is explicitly a candidate plan. Manufacturer instructions, studio
rules, and a qualified operator remain authoritative.

## Alternatives considered

### Cloud studio-management application

Rejected for v0.1 because accounts, synchronization, authorization, hosting, and
data retention do not improve the core placement proof. They would also make an
underserved workflow harder to try and audit.

### Hardware controller integration

Rejected because planning shelf occupancy does not justify controlling a
high-temperature appliance. Existing open-source projects already specialize in
controllers, and combining these responsibilities would enlarge the safety
boundary substantially.

### Optimal 3D mesh packing

Rejected because real handles, glaze behavior, stability, and airflow make a
mathematically precise mesh result misleading. Bounding envelopes are less
efficient but make the assumptions visible and validation tractable.

### Randomized or solver-backed packing

Rejected for the first release because reproducibility and explanation matter
more than squeezing out the final percentage of shelf area. The same inputs must
produce the same receipt on every supported platform.

## Consequences

- Users can diff, print, archive, and independently inspect every result.
- The runtime has no third-party dependency or hidden network behavior.
- Results are reproducible but not globally optimal.
- Users must describe conservative envelopes and compatibility constraints.
- New shapes, manual pinning, or a solver require a new versioned contract and
  evidence that they preserve the operator-review boundary.
