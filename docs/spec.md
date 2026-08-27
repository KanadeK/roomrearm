# Spec: RoomRearm v0.1.0

## Objective

RoomRearm is an offline command-line compiler for escape-room reset procedures. A room owner or
game master supplies the post-game state, the state required before the next team enters, and
the manual tasks that transform one into the other. RoomRearm validates the contract, schedules
dependency-correct work across available resetters and exclusive resources, and writes a human
run sheet plus a stable machine-readable plan.

Success means a new user can install the wheel, run a real example in under 60 seconds, inspect
the parallel reset plan, and receive an actionable error for an invalid or incomplete procedure.

## Assumptions

1. v0.1 serves small escape rooms with 1–8 resetters and at most 200 reset tasks.
2. JSON is the only input format. YAML and spreadsheet import are out of scope.
3. Task durations are whole minutes. The schedule is deterministic but not globally optimal.
4. State values are non-empty strings. Each state key has at most one task that writes it.
5. Readiness is a proof about the declared model, not evidence that a human performed the work.
6. No task instruction is executed; all titles, locations, and effects remain data.

## Public contract

### Commands

```text
roomrearm validate ROOM.json
roomrearm plan ROOM.json --out OUTPUT_DIRECTORY
roomrearm demo --out OUTPUT_DIRECTORY
roomrearm --version
```

Exit codes:

- `0`: input is valid and, for `plan`, the declared ready state is reached.
- `1`: input is valid but the compiled plan leaves one or more ready-state targets unresolved.
- `2`: invalid JSON, invalid contract, I/O failure, or CLI usage error.

### Input schema

The root JSON object contains:

- `schema_version`: integer `1`.
- `room`: non-empty display name.
- `resetters`: integer from 1 through 8.
- `resources`: unique resource IDs. A resource has capacity one in v0.1; a location can be
  declared as a resource when two people must not work there simultaneously.
- `initial_state`: mapping from state key to the observed post-game string value.
- `ready_state`: mapping from state key to the required pre-game string value.
- `tasks`: 1–200 task objects.

Each task contains:

- `id`: unique stable ID.
- `title`: human instruction.
- `location`: human-readable location.
- `duration_minutes`: positive integer, at most 240.
- `after`: task IDs that must finish first.
- `resources`: declared exclusive resource IDs used for the task duration.
- `sets`: state keys and values this task declares it will establish.

Unknown fields are rejected so a misspelled contract field fails quickly. IDs are lowercase
ASCII slugs (`a-z`, digits, `.`, `_`, `-`) of at most 64 characters. Display strings are
non-empty, single-line, control-character-free, and bounded to keep terminal and generated
artifacts readable.

### Output contract

`plan` writes only these fixed names inside the requested output directory:

- `reset-plan.json`: schema version, status, room, resetter count, makespan, scheduled tasks,
  final state, ready-state checks, and diagnostics.
- `reset-plan.md`: summary, chronological timeline, one section per resetter, readiness checks,
  and actionable blockers when status is `blocked`.

Task ordering is stable for the same input. JSON is UTF-8, indented, key-stable, and ends with a
newline. Markdown is UTF-8 and contains no executable HTML.

## Core algorithm

1. Parse and validate the external JSON boundary.
2. Reject unknown task/resource references, dependency cycles, and multiple tasks writing the
   same state key.
3. Build the task DAG from `after` edges.
4. Use deterministic serial schedule generation. For every task whose dependencies are already
   scheduled, evaluate each resetter's earliest feasible start after dependency completion,
   resetter availability, and exclusive-resource availability. Select the candidate with the
   lexicographically smallest `(finish, start, task_id, resetter)` tuple.
5. Apply every declared task effect to a copy of `initial_state`. Compare the result with every
   `ready_state` target.
6. Emit `ready` when all targets match; otherwise emit `blocked`, list each mismatch and the
   user action (“add or correct a task that sets KEY to VALUE”), write both artifacts, and exit 1.

The scheduler is intentionally a clear heuristic. v0.1 does not claim minimum makespan.

## Tech stack

- Python 3.11+.
- Standard-library-only runtime.
- `uv` 0.11.20 for lock, environments, build, and CI setup.
- `uv_build` as the PEP 517 build backend.
- Ruff, strict mypy, pytest, pytest-cov as development dependencies.

## Commands

```text
uv sync --locked --dev
uv run --no-sync pytest
uv run --no-sync ruff format --check .
uv run --no-sync ruff check .
uv run --no-sync mypy src scripts
uv run --no-sync python scripts/check.py
```

The final command is the single local and CI release gate.

## Project structure

```text
src/roomrearm/       package, CLI, parser, planner, renderers
tests/               unit and CLI integration tests
examples/            ready, blocked, and invalid room contracts
scripts/             single gate and release-asset builder
docs/                research, specification, and release notes
tasks/               implementation plan and persistent checklist
.github/workflows/   CI and tag-triggered GitHub Release workflow
```

## Code style

Use typed dataclasses for validated internal models, pure functions for scheduling/state closure,
and boundary-specific errors. Internal functions do not repeat validation.

```python
def compile_plan(room: Room) -> Plan:
    schedule = schedule_tasks(room.tasks, room.resetters)
    final_state = apply_effects(room.initial_state, room.tasks)
    return build_plan(room, schedule, final_state)
```

## Testing strategy

- Unit tests: schema boundary, cycle diagnostics, resource exclusivity, dependency timing,
  deterministic tie-breaking, state closure, and blocked diagnostics.
- Integration tests: installed CLI success, blocked exit 1 with artifacts, invalid exit 2 without
  traceback, demo generation, and stable output.
- Release gate: format, lint, strict types, branch coverage of at least 90%, examples, build,
  release assets, clean wheel installation, installed console entry point, and README commands.
- CI: the exact gate on Ubuntu/Python 3.11 and Windows/Python 3.14.

## Threat model and boundaries

Trust boundary: the JSON file, CLI arguments, and filesystem paths are untrusted input. Assets
at risk are user files and predictable runtime. RoomRearm never evaluates task text, launches
commands, follows URLs, or derives output paths from room data. Contract size/count limits bound
the quadratic scheduling work. Errors expose field paths and fixes but no stack traces.

- Always: validate once at input, use fixed output filenames, run the full gate before commits,
  keep runtime dependencies empty, and preserve deterministic output.
- Ask first: adding runtime dependencies, network access, device control, a new input format, or
  changing the public JSON/exit-code contract.
- Never: execute task text, overwrite paths outside the explicit output directory, commit secrets,
  claim physical completion, or weaken tests to obtain a green gate.

## Success criteria

- A ready fixture produces dependency/resource-correct JSON and Markdown and exits 0.
- A valid incomplete fixture writes blockers and exits 1.
- Malformed input, unknown references, multiple writers, and cycles fail with a field-specific
  message, a user-executable fix, exit 2, and no traceback.
- The package builds, installs in a clean environment, and its installed entry point runs the
  real demo and a repository fixture.
- `scripts/check.py` passes locally and unchanged in CI.
- README documents problem, audience, install, 60-second start, I/O, limitations, and fixes.
- The remote repository, CI, tag, Release, assets, anonymous access, remote-asset installation,
  installed example, contributor identity, and Gmail notification satisfy the user Definition
  of Done before the goal is marked complete.

## Open questions

None that require user input. v0.1 intentionally postpones capacity greater than one, named
staff skills, photos/sign-off, live state, and global schedule optimization.
