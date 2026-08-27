from __future__ import annotations

import json
from copy import deepcopy

from roomrearm.loader import parse_room
from roomrearm.planner import compile_plan
from roomrearm.render import render_json, render_markdown


def room_document() -> dict[str, object]:
    return {
        "schema_version": 1,
        "room": "Clockwork Study",
        "resetters": 2,
        "resources": ["master-key", "zone-study", "zone-library"],
        "initial_state": {
            "desk_safe": "open",
            "library_book": "removed",
        },
        "ready_state": {
            "desk_safe": "locked",
            "library_book": "shelved",
        },
        "tasks": [
            {
                "id": "lock-desk-safe",
                "title": "Reset and lock the desk safe",
                "location": "Study desk",
                "duration_minutes": 2,
                "after": [],
                "resources": ["master-key", "zone-study"],
                "sets": {"desk_safe": "locked"},
            },
            {
                "id": "shelve-library-book",
                "title": "Return the cipher book to shelf seven",
                "location": "Library",
                "duration_minutes": 3,
                "after": [],
                "resources": ["zone-library"],
                "sets": {"library_book": "shelved"},
            },
        ],
    }


def test_json_is_stable_and_machine_readable() -> None:
    plan = compile_plan(parse_room(room_document()))

    first = render_json(plan)
    second = render_json(plan)
    document = json.loads(first)

    assert first == second
    assert first.endswith("\n")
    assert document["plan_version"] == 1
    assert document["status"] == "ready"
    assert document["makespan_minutes"] == 3
    assert document["tasks"][0]["id"] == "lock-desk-safe"
    assert document["ready_checks"][0] == {
        "actual": "locked",
        "established_by": "lock-desk-safe",
        "expected": "locked",
        "is_ready": True,
        "key": "desk_safe",
    }


def test_markdown_contains_timeline_assignments_and_claim_boundary() -> None:
    plan = compile_plan(parse_room(room_document()))

    markdown = render_markdown(plan)

    assert markdown.startswith("# Reset plan: Clockwork Study\n\nStatus: **READY**")
    assert "Declared makespan: **3 minutes** across **2 resetters**." in markdown
    assert "## Timeline" in markdown
    assert "| 0 | 2 | 1 | Reset and lock the desk safe | Study desk |" in markdown
    assert "## Resetter 1" in markdown
    assert "- [ ] **0-2 min** — Reset and lock the desk safe" in markdown
    assert "## Declared readiness" in markdown
    assert "This checks only the declared model; it does not prove physical execution." in markdown
    assert markdown.endswith("\n")


def test_blocked_markdown_includes_actionable_diagnostic() -> None:
    document = room_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    document["tasks"] = tasks[:1]
    plan = compile_plan(parse_room(document))

    markdown = render_markdown(plan)

    assert "Status: **BLOCKED**" in markdown
    assert "## Blockers" in markdown
    assert "state 'library_book' expected 'shelved' but ends as 'removed'" in markdown
    assert "add or correct one task that sets 'library_book' to 'shelved'" in markdown


def test_markdown_escapes_user_text_instead_of_rendering_markup() -> None:
    document = room_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    tasks[0]["title"] = "Reset | <b>safe</b> [guide](https://example.invalid)"
    document["tasks"] = tasks
    plan = compile_plan(parse_room(document))

    markdown = render_markdown(plan)

    assert "Reset \\| &lt;b&gt;safe&lt;/b&gt;" in markdown
    assert "\\[guide\\]\\(https://example.invalid\\)" in markdown
    assert "<b>" not in markdown
    assert "[guide](https://example.invalid)" not in markdown
