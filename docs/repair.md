# Repair guide

Run commands from the repository root. Preserve the input files and failed
packet while diagnosing; they are the shortest path to a reproducible issue.

| Symptom | Meaning | Repair |
| --- | --- | --- |
| `python` is older than 3.11 | Unsupported interpreter | Install Python 3.11+ and recreate `.venv`. |
| `No module named kilnfit` or `kilnfit` is not found | The `src/` package has not been installed in this environment | Run `.\.venv\Scripts\python.exe -m pip install -e ".[dev]"`, then use `.\.venv\Scripts\kilnfit.exe`. |
| `FILE_NOT_FOUND`, `INVALID_JSON`, or `INVALID_CSV_HEADER` | Input boundary rejected a path or schema | Compare the file with `examples/community-kiln.json` or `examples/studio-queue.csv`; fix the location named in the error and rerun. |
| Exit code `3` | Planning succeeded but at least one unit could not fit | Open `unplaced.csv`; adjust the named ware envelope, clearance, post inventory, kiln profile, or declared constraints. Do not assume the remaining placements are physically safe. |
| `output already exists` | A known generated file would be overwritten | Review the existing packet, then rerun with `--replace`. Unrelated files in the directory are preserved. |
| `error: ...` from `kilnfit validate` | The receipt is missing, malformed, or was edited into an invalid state | Regenerate from the original inputs. If deliberate edits are required, edit the source JSON/CSV and plan again. |
| Exit code `4` / `internal invariant failed` | KilnFit rejected its own newly generated receipt | Do not use the packet. Save both inputs and `plan.json`, run the full acceptance commands, and file a bug with the exact error. |
| Pytest reports `PermissionError` below `Temp\\pytest-of-*` on Windows | The shared OS temp root has broken ownership/ACL state | Keep every test enabled and rerun: `.\.venv\Scripts\python.exe -m pytest --basetemp=.pytest-tmp/local`. |
| Ruff, mypy, build, or Twine fails | The release gate is red | Run the single failing command, fix its cited file, then rerun the full acceptance block from README. Never disable the check. |

## Clean wheel verification

After a successful build, verify the artifact rather than the editable checkout:

```powershell
python -m venv build\wheel-check
.\build\wheel-check\Scripts\python.exe -m pip install (Get-ChildItem dist\kilnfit-*.whl | Select-Object -First 1).FullName
.\build\wheel-check\Scripts\kilnfit.exe --version
.\build\wheel-check\Scripts\kilnfit.exe plan --kiln examples\community-kiln.json --wares examples\studio-queue.csv --out build\wheel-demo
.\build\wheel-check\Scripts\kilnfit.exe validate build\wheel-demo\plan.json
```

If this fails while the editable install succeeds, inspect the wheel contents
with `python -m zipfile -l dist\kilnfit-*.whl` and correct `pyproject.toml` before
tagging a release.

## Release rollback

KilnFit has no server or database to roll back. If a release is invalid, mark
that GitHub Release as a prerelease, publish a corrected patch version, and keep
the bad tag/release visible with a warning so existing downloads remain
traceable. Users can reinstall the last known-good wheel from GitHub Releases.
