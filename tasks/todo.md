# KilnFit v0.1.0 release checklist

## Discovery and contract

- [x] Inventory prior/local projects and exclude repeated developer-tool ideas.
- [x] Compare direct open-source and commercial kiln-planning neighbors.
- [x] Record the opportunity hypothesis, safety boundary, and no-star guarantee.
- [x] Define versioned input/output and CLI contracts before implementation.

## Working product

- [x] Initialize the Git repository and installable Python package.
- [x] Parse bounded JSON/CSV into typed immutable records.
- [x] Place circle/rectangle wares with clearance, exclusions, and rotation.
- [x] Split by program and declared incompatibility; select real post heights.
- [x] Schedule loads and calculate Decimal energy-cost estimates.
- [x] Render JSON, two CSVs, SVG shelf maps, printable HTML, and ICS.
- [x] Independently validate geometry, inventory, compatibility, times, and costs.
- [x] Expose `plan`, `validate`, `--replace`, version, and documented exit codes.

## Evidence and packaging

- [x] Commit a 46-unit, two-program example that produces three valid loads.
- [x] Preserve unrelated output files during `--replace`.
- [x] Escape external markup and reject control characters at the input boundary.
- [x] Pass 33 tests and the 90% branch-aware coverage gate.
- [x] Pass Ruff formatting/lint and strict mypy.
- [x] Build wheel/sdist with Core Metadata 2.4 and pass Twine checks.
- [x] Install the wheel into a clean venv; generate and validate the real example.
- [x] Document quick start, acceptance commands, repair flow, safety, and ADR.
- [x] Add cross-platform/version CI and tag-driven GitHub Release automation.

## Public launch

- [x] Complete release-focused code/security review with no unresolved blockers.
- [x] Commit the final local gate and verify a clean worktree.
- [ ] Create and push the public GitHub repository.
- [ ] Confirm public CI succeeds on main.
- [ ] Push annotated `v0.1.0`; confirm the Release and its three assets.
- [ ] Reinstall the published wheel and reproduce the demo.
- [ ] Verify public metadata, topics, contributor identity, and security reporting.
- [ ] Send the user a Gmail notification with repository, release, CI, and commands.

## Failure rule

Stop at the first red gate, preserve its exact output, fix the root cause, rerun
the focused check, then rerun the full gate. Do not publish or send email while
any item above the public-launch notification remains unresolved.
