# Contributing to KilnFit

Thank you for improving a practical studio tool. Keep changes small and attach a
test to every behavior change.

## Development setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest --basetemp=.pytest-tmp/local
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy src
```

On macOS/Linux, replace `.\.venv\Scripts\python.exe` with
`.venv/bin/python`.

## Pull requests

1. Describe the studio problem and the smallest behavior change that solves it.
2. Add a failing focused test, implement the change, then run the full gate.
3. Update README, schemas, or the changelog only when the public contract moves.
4. Include real input/output evidence for planner or renderer changes.

Do not add kiln control, PID/SSR integration, chemistry or glaze-safety
inference, telemetry, cloud accounts, or runtime network calls. Propose a new ADR
before adding a runtime dependency or changing a versioned schema.

## Reporting bugs

Include the command, exit code, Python/OS version, smallest non-sensitive input,
and the full error text. Remove customer names and studio data before attaching a
receipt. Safety-sensitive vulnerabilities belong in the private process in
[SECURITY.md](SECURITY.md), not a public issue.
