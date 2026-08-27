# RoomRearm

**Compile an escape-room's post-game state into a dependency-correct reset run sheet.**

[![CI](https://github.com/KanadeK/roomrearm/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/roomrearm/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![MIT license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Between teams, an escape-room reset can involve dozens of physical changes. A flat checklist
does not tell two resetters what can happen in parallel, which task must happen first, or whether
the written procedure actually restores every declared ready-state target.

RoomRearm takes one offline JSON contract and produces:

- a deterministic timeline that respects dependencies, staff availability, and exclusive tools
  or zones;
- one Markdown checklist per resetter;
- a machine-readable JSON plan; and
- a `ready` result or a concrete blocker explaining the missing state transition.

It is a procedure compiler, not a live room controller. It never connects to props, executes task
text, or claims that a human physically completed the reset.

## Who it is for

- escape-room owners turning tribal reset knowledge into a reviewable procedure;
- game masters coordinating a fast handoff between teams;
- designers checking dependencies and shared-key or shared-zone conflicts before opening.

## Install

Download and install the wheel from the v0.1.0 Release:

```console
python -m pip install https://github.com/KanadeK/roomrearm/releases/download/v0.1.0/roomrearm-0.1.0-py3-none-any.whl
```

RoomRearm has no runtime dependencies and requires Python 3.11 or newer. The Release also
contains a no-install `roomrearm-0.1.0.pyz`, source archive, and generated demo bundle.

## 60-second quick start

```console
roomrearm demo --out demo
```

Expected terminal result:

```text
READY Clockwork Study: 3 tasks across 2 resetters in 3 minutes
```

Open `demo/reset-plan.md` for the staff run sheet or `demo/reset-plan.json` for structured output.
The command also writes the real input as `demo/room.json`, so it is a useful starting template.

## Input and output

A room contract records observed post-game state, required ready state, and the manual tasks that
transform one into the other. This compact one-task example is complete:

```json
{
  "schema_version": 1,
  "room": "Library Lockbox",
  "resetters": 1,
  "resources": ["master-key"],
  "initial_state": {"lockbox": "open"},
  "ready_state": {"lockbox": "locked"},
  "tasks": [
    {
      "id": "lock-box",
      "title": "Close and lock the library lockbox",
      "location": "Library table",
      "duration_minutes": 1,
      "after": [],
      "resources": ["master-key"],
      "sets": {"lockbox": "locked"}
    }
  ]
}
```

Compile a saved contract:

```console
roomrearm validate room.json
roomrearm plan room.json --out compiled
```

`compiled/reset-plan.json` includes the stable schedule, final declared state, readiness checks,
and diagnostics. `compiled/reset-plan.md` contains a chronological table and a checklist for each
resetter. Output filenames are fixed; room and task text never becomes a filesystem path.

The repository examples show all three important paths:

| Example | Command | Result |
| --- | --- | --- |
| Ready | `roomrearm plan examples/clockwork-study.json --out out` | exit 0, complete artifacts |
| Incomplete | `roomrearm plan examples/missing-reset.json --out out` | exit 1, artifacts plus repair |
| Invalid | `roomrearm validate examples/dependency-cycle.json` | exit 2, cycle path plus repair |

An incomplete but valid procedure still writes both artifacts. For example, the missing-reset
fixture reports:

```text
BLOCKED Clockwork Study: 2 tasks across 2 resetters in 3 minutes
state 'brass_key' expected 'hidden' but ends as 'with players'
fix: add or correct one task that sets 'brass_key' to 'hidden'
```

## Contract and scheduling rules

- `resetters` is from 1 through 8; `tasks` contains 1 through 200 entries.
- IDs are lowercase ASCII slugs. Unknown fields and references fail quickly.
- `after` lists tasks that must finish first.
- Every declared `resource` has capacity one. Declare a room zone as a resource when two people
  must not work there simultaneously.
- Every state key has one writer at most. This makes the final-state explanation unambiguous.
- Scheduling uses deterministic serial schedule generation and stable tie-breaking. It is a
  practical heuristic, not a globally optimal solver.

The complete public contract is in [docs/spec.md](docs/spec.md).

## Commands and exit codes

```text
roomrearm validate ROOM.json
roomrearm plan ROOM.json --out OUTPUT_DIRECTORY
roomrearm demo --out OUTPUT_DIRECTORY
roomrearm --version
```

- `0`: valid input and, for `plan`, every declared ready-state target is reached.
- `1`: valid input, but at least one declared ready-state target remains unresolved.
- `2`: invalid JSON or contract, I/O error, or CLI usage error.

## Known limitations

- Readiness covers only declared state. RoomRearm cannot observe the room or prove staff execution.
- Durations are whole-minute estimates; staff travel time exists only when modeled as a task.
- Resources have capacity one; staff skills and interchangeable resource pools are not modeled.
- The deterministic heuristic does not guarantee the shortest possible reset.
- v0.1 accepts JSON only and has no photos, sign-off log, GUI, accounts, network, MQTT, or hardware
  integration.

## Troubleshooting

**`dependency cycle: A -> B -> A`**
Remove or change one `after` reference so the task graph is acyclic, then run `validate` again.

**`references unknown resource 'x'`**
Add `x` to root `resources` or remove it from the task.

**`expected 'x' but ends as 'y'` with exit 1**
The JSON is valid but incomplete. Add or correct one task whose `sets` field establishes the
reported ready value. Inspect the generated Blockers section before rerunning.

**`could not write output directory`**
Choose a writable directory path. If that path is currently a file, use a different directory.

**`invalid JSON at line ... column ...`**
Correct the JSON syntax at the reported location and save the file as UTF-8.

## Development

```console
uv sync --locked --dev
uv run --no-sync python scripts/check.py
```

The second command is the single local and CI release gate. It runs formatting, lint, strict
types, branch-covered tests, all example paths, package builds, a clean wheel installation, the
installed console entry point, and the standalone `.pyz`.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the focused contribution workflow and
[docs/research.md](docs/research.md) for the adjacent-project comparison that shaped the scope.

## License

[MIT](LICENSE) © 2026 KanadeK.
