from __future__ import annotations

from copy import deepcopy

from roomrearm.loader import parse_room
from roomrearm.planner import compile_plan


def room_document() -> dict[str, object]:
    return {
        "schema_version": 1,
        "room": "Clockwork Study",
        "resetters": 2,
        "resources": ["master-key", "zone-study", "zone-library"],
        "initial_state": {
            "brass_key": "loose",
            "desk_safe": "open",
            "library_book": "removed",
        },
        "ready_state": {
            "brass_key": "hidden",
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
                "id": "hide-brass-key",
                "title": "Hide the brass key in the safe",
                "location": "Study desk",
                "duration_minutes": 1,
                "after": ["lock-desk-safe"],
                "resources": ["zone-study"],
                "sets": {"brass_key": "hidden"},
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


def test_dependencies_and_independent_work_are_scheduled_in_parallel() -> None:
    plan = compile_plan(parse_room(room_document()))
    schedule = {task.task_id: task for task in plan.tasks}

    assert schedule["lock-desk-safe"].start_minute == 0
    assert schedule["lock-desk-safe"].finish_minute == 2
    assert schedule["hide-brass-key"].start_minute == 2
    assert schedule["shelve-library-book"].start_minute == 0
    assert schedule["shelve-library-book"].resetter != schedule["lock-desk-safe"].resetter
    assert plan.makespan_minutes == 3


def test_exclusive_resource_prevents_overlap_across_resetters() -> None:
    document = room_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[2], dict)
    tasks[2]["resources"] = ["master-key", "zone-library"]
    document["tasks"] = tasks

    plan = compile_plan(parse_room(document))
    schedule = {task.task_id: task for task in plan.tasks}

    first = schedule["lock-desk-safe"]
    second = schedule["shelve-library-book"]
    assert first.finish_minute <= second.start_minute or second.finish_minute <= first.start_minute


def test_ties_use_task_id_then_resetter_for_stable_output() -> None:
    document = room_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    assert isinstance(tasks[1], dict)
    tasks[0].update(
        {
            "id": "z-task",
            "duration_minutes": 1,
            "after": [],
            "resources": [],
            "sets": {"desk_safe": "locked"},
        }
    )
    tasks[1].update(
        {
            "id": "a-task",
            "duration_minutes": 1,
            "after": [],
            "resources": [],
            "sets": {"brass_key": "hidden"},
        }
    )
    document["tasks"] = tasks

    first = compile_plan(parse_room(document))
    second = compile_plan(parse_room(deepcopy(document)))

    assert first == second
    scheduled = {task.task_id: task for task in first.tasks}
    assert scheduled["a-task"].resetter == 1
    assert scheduled["z-task"].resetter == 2


def test_declared_effects_close_every_ready_state() -> None:
    plan = compile_plan(parse_room(room_document()))

    assert plan.status == "ready"
    assert plan.final_state == {
        "brass_key": "hidden",
        "desk_safe": "locked",
        "library_book": "shelved",
    }
    assert all(check.is_ready for check in plan.ready_checks)
    assert plan.diagnostics == ()


def test_unresolved_state_blocks_plan_with_actionable_fix() -> None:
    document = room_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    document["tasks"] = tasks[:2]

    plan = compile_plan(parse_room(document))

    assert plan.status == "blocked"
    assert plan.final_state["library_book"] == "removed"
    assert plan.ready_checks[2].is_ready is False
    assert plan.ready_checks[2].established_by is None
    assert plan.diagnostics[0].code == "unresolved_ready_state"
    assert (
        plan.diagnostics[0].message
        == "state 'library_book' expected 'shelved' but ends as 'removed'"
    )
    assert (
        plan.diagnostics[0].fix == "add or correct one task that sets 'library_book' to 'shelved'"
    )
