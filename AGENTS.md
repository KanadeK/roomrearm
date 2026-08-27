# RoomRearm contributor rules

## Stack and public contract

- Python 3.11+ with a standard-library-only runtime.
- `uv` owns lock, environments, build, and the release gate.
- Public surfaces are the JSON schema, CLI commands/exit codes, fixed artifact names, and stable
  JSON fields defined in `docs/spec.md`.

## Commands

- Sync: `uv sync --locked --dev`
- Focused tests: `uv run --no-sync pytest tests/FILE.py`
- Full release gate: `uv run --no-sync python scripts/check.py`

## Conventions

- Write a failing behavior test before production logic.
- Validate external JSON and CLI input once; internal functions trust typed models.
- Use typed dataclasses and pure functions for scheduling and state closure.
- Preserve deterministic ordering and actionable error messages.
- Keep each implementation increment small, verified, and committed.

## Boundaries

- Do not add runtime dependencies, network access, command execution, device control, accounts,
  databases, a GUI, or a second input format for v0.1.
- Do not derive filesystem paths from room/task text.
- Do not claim the heuristic schedule is optimal or that declared effects prove physical work.
- Do not skip tests, lower assertions/coverage, swallow errors, or add fallback behavior to make
  the gate green.
- Do not edit sibling repositories or treat `D:\我的\GitHub` as this repository.
