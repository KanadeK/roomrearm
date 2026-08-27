from __future__ import annotations

from copy import deepcopy

import pytest

from roomrearm.loader import ContractError, parse_room


def valid_document() -> dict[str, object]:
    return {
        "schema_version": 1,
        "room": "Clockwork Study",
        "resetters": 2,
        "resources": ["master-key", "zone-study"],
        "initial_state": {
            "brass_key": "loose",
            "desk_safe": "open",
        },
        "ready_state": {
            "brass_key": "hidden",
            "desk_safe": "locked",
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
        ],
    }


def test_parse_room_returns_typed_contract() -> None:
    room = parse_room(valid_document())

    assert room.name == "Clockwork Study"
    assert room.resetters == 2
    assert room.resources == ("master-key", "zone-study")
    assert room.tasks[1].after == ("lock-desk-safe",)
    assert room.tasks[0].sets == {"desk_safe": "locked"}


def test_unknown_root_field_names_the_field_and_fix() -> None:
    document = valid_document()
    document["reseters"] = 2

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "root has unknown field 'reseters'" in str(raised.value)
    assert "fix: remove it or use a documented root field" in str(raised.value)


def test_boolean_is_not_accepted_as_an_integer() -> None:
    document = valid_document()
    document["resetters"] = True

    with pytest.raises(ContractError, match=r"root\.resetters must be an integer from 1 to 8"):
        parse_room(document)


def test_task_id_must_be_a_stable_slug() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    tasks[0]["id"] = "Lock Desk Safe"
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "root.tasks[0].id must match" in str(raised.value)
    assert "fix: use 1-64 lowercase ASCII letters" in str(raised.value)


def test_ready_state_must_be_observed_in_initial_state() -> None:
    document = valid_document()
    initial_state = deepcopy(document["initial_state"])
    assert isinstance(initial_state, dict)
    del initial_state["desk_safe"]
    document["initial_state"] = initial_state

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "root.ready_state key 'desk_safe' is missing from root.initial_state" in str(
        raised.value
    )
    assert "fix: record its observed post-game value in initial_state" in str(raised.value)


def test_unknown_dependency_names_task_and_repair() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[1], dict)
    tasks[1]["after"] = ["reset-bookcase"]
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "task 'hide-brass-key' references unknown dependency 'reset-bookcase'" in str(
        raised.value
    )
    assert "fix: define that task or remove it from after" in str(raised.value)


def test_unknown_resource_names_task_and_repair() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    tasks[0]["resources"] = ["master-key", "missing-ladder"]
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "task 'lock-desk-safe' references unknown resource 'missing-ladder'" in str(raised.value)
    assert "fix: declare it in root.resources or remove the task reference" in str(raised.value)


def test_dependency_cycle_includes_a_concrete_cycle_path() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    tasks[0]["after"] = ["hide-brass-key"]
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "dependency cycle: lock-desk-safe -> hide-brass-key -> lock-desk-safe" in str(
        raised.value
    )
    assert "fix: remove or change an after reference so the task graph is acyclic" in str(
        raised.value
    )


def test_multiple_tasks_cannot_claim_the_same_state_key() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[1], dict)
    sets = deepcopy(tasks[1]["sets"])
    assert isinstance(sets, dict)
    sets["desk_safe"] = "locked"
    tasks[1]["sets"] = sets
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "state key 'desk_safe' is written by both 'lock-desk-safe' and 'hide-brass-key'" in str(
        raised.value
    )
    assert "fix: keep exactly one task responsible for that final state" in str(raised.value)


def test_display_text_must_be_single_line_for_stable_artifacts() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    tasks[0]["title"] = "Reset the safe\nthen lock it"
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "root.tasks[0].title must be a single-line string" in str(raised.value)
    assert "fix: replace line breaks with spaces" in str(raised.value)


def test_display_text_rejects_terminal_control_characters() -> None:
    document = valid_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    assert isinstance(tasks[0], dict)
    tasks[0]["title"] = "Reset the safe\u001b[2J"
    document["tasks"] = tasks

    with pytest.raises(ContractError) as raised:
        parse_room(document)

    assert "root.tasks[0].title must not contain control characters" in str(raised.value)
    assert "fix: replace tabs and terminal control characters with plain text" in str(raised.value)
