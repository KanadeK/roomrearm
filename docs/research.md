# RoomRearm project research

Research date: 2026-08-27

This is a bounded comparison of local projects and discoverable public projects. It is not a
claim that GitHub contains no similar work, and it does not predict adoption or stars.

## Local portfolio boundary

The local `D:\我的\GitHub` inventory already includes developer tools, print and media
preflight, physical-layout solvers, reusable-resource schedulers, craft tools, game utilities,
and document compilers. In particular, this project must not duplicate:

- `MeshReady`: reusable screen-pool scheduling with recovery times and due dates.
- `TeachGraph`: dependency-correct board-game teaching-guide compilation.
- `MysteryProof`: fair-play mystery solvability analysis.
- `CueProof`: backstage move-plan compilation.
- `ReapCheck`: process-tree shutdown verification.
- the previously researched `Syncuisine`: multi-dish resource scheduling.

No inspected local project targets the between-session physical reset of an escape room or
proves that a declared reset procedure reaches a declared ready state.

## Candidate comparison

Scores are 1 (weak) to 5 (strong) against the requested selection criteria. “Difference”
combines distinct user/input/core logic/output; “fit” combines v0.1 feasibility, installation,
demo clarity, and maintenance cost.

| Candidate | Domain | Real problem | Difference | 60-second demo | Fit | Decision |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| RoomRearm | Escape-room operations | 5 | 5 | 5 | 5 | Selected |
| ClampCycle | Woodworking glue-ups | 4 | 2 | 5 | 4 | Rejected: its clamp inventory and cure-time rotation is structurally too close to local `MeshReady`. |
| Darkroom Batch | Analog film processing | 4 | 3 | 4 | 3 | Rejected: `Dorkroom` already covers recipes and chemistry volumes, while trustworthy chemistry rules add safety and data maintenance. |
| Handbell assignment | Music arranging | 4 | 1 | 4 | 2 | Rejected: `vibebells` already accepts MIDI/MusicXML and assigns bells to players with swap optimization. |

RoomRearm wins because the input is a room-specific physical reset contract, the core logic
combines dependency/resource scheduling with declared-state closure, and the output is a
per-resetter run sheet plus a machine-readable readiness result. That differs from a generic
checklist, a live room controller, and the existing local scheduling/teaching projects.

The exact GitHub repository-name search for `roomrearm` returned no repository on the research
date. This is name availability evidence, not a global originality claim.

## Closest public projects and concrete differences

The README of each GitHub project below was read, not inferred from a search snippet.

| Project | What its README says it does | Difference from RoomRearm |
| --- | --- | --- |
| [playfultechnology/node-redscape](https://github.com/playfultechnology/node-redscape) | Extends Node-RED with escape-room flows, a game-master dashboard, timers, hints, remote solve/reset controls, and hardware/media integrations. | RoomRearm is an offline pre-session compiler for manual physical tasks. It has no Node-RED, MQTT, device control, timer, hint, or live dashboard. |
| [ubilab-escape/operator](https://github.com/ubilab-escape/operator) | Runs an operator-room server with cameras, MQTT communication, puzzle state control, and sequential/parallel game workflow execution. | RoomRearm does not run the game. It schedules the turnover work after a game and checks whether declared task effects reach a declared ready state. |
| [xcape-io/PyPropControl](https://github.com/xcape-io/PyPropControl) | Provides PyQt widgets and MQTT applet foundations for escape-room prop control panels and room plugins. | RoomRearm consumes a portable JSON reset contract and emits staff run sheets; it neither builds GUIs nor sends prop commands. |
| [xcape-io/ArduinoProps](https://github.com/xcape-io/ArduinoProps) | Supplies an Arduino/MQTT library and application protocol for connected escape-room props. | RoomRearm is hardware-agnostic and explicitly cannot assert or actuate physical state. It models declared human actions and exclusive reset resources. |
| [twistedroomescapes/EscapeRoomController](https://github.com/twistedroomescapes/EscapeRoomController) | Distributes a Windows Escape Room Controller application with an installer and a configured games directory. | RoomRearm is a cross-platform CLI and data format, not an installed live-control application or game-content host. |

Two adjacent products sharpen the boundary:

- [Escape Room Reset Checklist](https://apps.apple.com/fi/app/escape-room-reset-checklist/id6792998366)
  is a photo-guided checklist runner with timers, double-checks, sign-off, incident reporting,
  and history. RoomRearm instead compiles and audits the procedure before execution: dependency
  order, exclusive-resource conflicts, parallel assignment, and final declared-state coverage.
- [braintree/runbook](https://github.com/braintree/runbook) incrementally automates executable
  system-operation runbooks. RoomRearm never executes task instructions and has an escape-room
  readiness-state contract rather than a general remote-command DSL.

## Evidence that the problem is real

- The Escape Room Reset Checklist product describes 30–50 physical changes between bookings
  and the cost of a single missed step.
- Public operator guidance recommends a written reset checklist covering every prop position,
  combination, and electronic state, with a 15–25 minute reset window for typical rooms.
- Public facilitator guides include explicit “reset the room” sections and room-reset checklists.

RoomRearm addresses the preparation gap: a flat checklist can omit a final state, serialize work
that two people could safely split, or place a dependent action before its prerequisite.

## v0.1 product boundary

Included:

- JSON room contracts with task dependencies, durations, exclusive resources, declared effects,
  post-game state, and ready-state targets.
- deterministic parallel assignment to numbered resetters.
- cycle, unknown-reference, ambiguous-state-writer, and unresolved-ready-state diagnostics.
- stable JSON and Markdown outputs.

Excluded:

- live puzzle or door control, MQTT, cameras, timers, bookings, accounts, photos, signatures,
  incident tracking, cloud sync, and mobile UI.
- claims that a generated schedule is globally shortest or that physical work was performed.
- domain safety approval; operators remain responsible for emergency exits, lock policy, and
  physical inspection.
