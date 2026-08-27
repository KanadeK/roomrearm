# Implementation Plan: RoomRearm v0.1.0

## Overview

Build one offline vertical path: JSON room contract → validated task/state model → deterministic
parallel reset schedule → declared ready-state result → JSON and Markdown artifacts. Then prove
the same path from a clean installed release asset and GitHub CI.

## Architecture decisions

- Use a standard-library-only Python runtime for a small, portable install and low maintenance.
- Keep JSON, exit codes, and fixed output filenames as the public contract.
- Separate boundary parsing from pure planning so tests exercise real models without mocks.
- Treat declared state closure and physical execution as different claims.
- Use deterministic heuristic scheduling and document that it is not globally optimal.

## Task list

### Phase 1: contract and input boundary

- [x] Task 1: Add typed room/task models and JSON boundary parsing.
  - Acceptance: valid room parses; malformed shapes, unknown fields, limits, and unknown references fail with field paths and fixes.
  - Verify: focused parser tests fail first, then pass.
  - Files: `src/roomrearm/model.py`, `src/roomrearm/loader.py`, `tests/test_loader.py`.
- [x] Task 2: Add DAG and state-writer validation.
  - Acceptance: cycles include a concrete cycle path; multiple writers identify the state key and tasks.
  - Verify: focused validation tests fail first, then pass.
  - Files: `src/roomrearm/loader.py`, `tests/test_loader.py`.

### Checkpoint: validated contract

- [x] Parser and validation tests pass.
- [x] No production function executes or interpolates task text.

### Phase 2: planning vertical slice

- [x] Task 3: Schedule dependencies, resetters, and exclusive resources deterministically.
  - Acceptance: dependency finish times and resource non-overlap hold; repeated compilation is identical.
  - Verify: focused planner tests fail first, then pass.
  - Files: `src/roomrearm/planner.py`, `tests/test_planner.py`.
- [x] Task 4: Compute declared final state and ready/blocker diagnostics.
  - Acceptance: ready and unresolved-state cases have stable machine-readable results and actionable fixes.
  - Verify: focused planner tests fail first, then pass.
  - Files: `src/roomrearm/model.py`, `src/roomrearm/planner.py`, `tests/test_planner.py`.

### Checkpoint: core algorithm

- [x] Full unit suite passes.
- [x] Ready, blocked, and cyclic in-memory cases behave as specified.

### Phase 3: user-facing slice

- [x] Task 5: Add stable JSON/Markdown rendering.
  - Acceptance: both artifacts contain timeline, per-resetter work, and readiness evidence.
  - Verify: renderer tests assert semantic fields and deterministic complete output.
  - Files: `src/roomrearm/render.py`, `tests/test_render.py`.
- [x] Task 6: Add `validate`, `plan`, `demo`, version, and exit semantics.
  - Acceptance: success exits 0, valid blocker exits 1 with artifacts, invalid input exits 2 without traceback.
  - Verify: subprocess integration tests use the real module entry point.
  - Files: `src/roomrearm/cli.py`, `src/roomrearm/__main__.py`, `src/roomrearm/demo.py`, `tests/test_cli.py`.

### Checkpoint: end-to-end source run

- [x] Repository fixtures run from the source entry point.
- [x] Error messages include both cause and repair action.

### Phase 4: release closure

- [x] Task 7: Add examples, README, changelog, license, packaging, and release notes.
  - Acceptance: documentation contains every user-required section and commands are executable.
  - Verify: release gate exercises README quick start and all example classes.
- [x] Task 8: Add the single `scripts/check.py`, release-asset builder, lockfile, CI, and tag workflow.
  - Acceptance: format, lint, strict types, tests/coverage, examples, build, clean install, installed entry point, and assets pass locally and in CI.
  - Verify: `uv run --no-sync python scripts/check.py` prints `RoomRearm release gate: PASS`.
- [x] Task 9: Review final diff, simplify only project-owned complexity, commit, and rerun the gate.
  - Acceptance: no skipped tests, secrets, unrelated files, debug output, or stale task/spec claims.

### Checkpoint: local release ready

- [x] Working tree is clean and author is `KanadeK <121669563+KanadeK@users.noreply.github.com>`.
- [ ] Annotated `v0.1.0` points to the exact gated commit.

### Phase 5: remote proof

- [ ] Task 10: Create public `KanadeK/roomrearm`, push main/tag, and wait for CI and Release.
- [ ] Task 11: Verify Release metadata/assets, anonymous repository and Release access, remote download, clean install, and installed real example.
- [ ] Task 12: Send the evidence summary to `me` through Gmail and verify send success.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Scope drifts into live room control | High | Keep hardware, network, GUI, photos, and bookings explicitly excluded. |
| “Ready” is mistaken for physical proof | High | Name it declared readiness in data and repeat the limitation in CLI/README. |
| Greedy schedule is read as optimal | Medium | Say deterministic heuristic and expose makespan without an optimality claim. |
| GitHub CLI authentication remains invalid | High | Finish all local work first, then request only official interactive login if no authenticated publishing route exists. |
| CI differs from local | Medium | Make CI invoke the single checked-in gate on both Windows and Linux. |

## Open questions

None. Routine choices are authorized by the goal; changes to the public scope or external access
would require user direction.
