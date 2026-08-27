"""Parse and validate the untrusted RoomRearm JSON boundary."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import cast

from roomrearm.model import Room, Task

_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}\Z")
_ROOT_FIELDS = {
    "schema_version",
    "room",
    "resetters",
    "resources",
    "initial_state",
    "ready_state",
    "tasks",
}
_TASK_FIELDS = {
    "id",
    "title",
    "location",
    "duration_minutes",
    "after",
    "resources",
    "sets",
}
_MAX_INPUT_BYTES = 1_048_576


class ContractError(ValueError):
    """A user-correctable room-contract error."""

    def __init__(self, message: str, fix: str) -> None:
        self.message = message
        self.fix = fix
        super().__init__(f"{message}\nfix: {fix}")


def load_room(path: Path) -> Room:
    """Load and validate one untrusted UTF-8 JSON room file."""

    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ContractError(
            f"could not read room file {str(path)!r}: {error}",
            "choose a readable JSON file and run the command again",
        ) from error
    if len(raw) > _MAX_INPUT_BYTES:
        raise ContractError(
            f"room file is larger than {_MAX_INPUT_BYTES} bytes",
            "remove unrelated data or split the room into a supported contract",
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ContractError(
            f"room file is not valid UTF-8 at byte {error.start}",
            "save the JSON file as UTF-8 and run the command again",
        ) from error
    try:
        value: object = json.loads(text)
    except json.JSONDecodeError as error:
        raise ContractError(
            f"invalid JSON at line {error.lineno} column {error.colno}: {error.msg}",
            "correct the JSON syntax and run the command again",
        ) from error
    return parse_room(value)


def _object(value: object, path: str) -> dict[str, object]:
    if type(value) is not dict:
        raise ContractError(f"{path} must be an object", "replace it with a JSON object")
    if not all(isinstance(key, str) for key in value):
        raise ContractError(
            f"{path} contains a non-string field name",
            "use JSON string field names",
        )
    return cast(dict[str, object], value)


def _check_fields(value: dict[str, object], expected: set[str], path: str) -> None:
    unknown = sorted(value.keys() - expected)
    if unknown:
        raise ContractError(
            f"{path} has unknown field {unknown[0]!r}",
            f"remove it or use a documented {path} field",
        )
    missing = sorted(expected - value.keys())
    if missing:
        raise ContractError(
            f"{path} is missing required field {missing[0]!r}",
            f"add the documented {missing[0]!r} field",
        )


def _text(value: object, path: str, *, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ContractError(
            f"{path} must be a non-empty string of at most {maximum} characters",
            "provide a short human-readable string",
        )
    if "\n" in value or "\r" in value:
        raise ContractError(
            f"{path} must be a single-line string",
            "replace line breaks with spaces",
        )
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ContractError(
            f"{path} must not contain control characters",
            "replace tabs and terminal control characters with plain text",
        )
    return value


def _identifier(value: object, path: str) -> str:
    if not isinstance(value, str) or _ID_PATTERN.fullmatch(value) is None:
        raise ContractError(
            f"{path} must match [a-z0-9][a-z0-9._-]{{0,63}}",
            "use 1-64 lowercase ASCII letters, digits, dots, underscores, or hyphens",
        )
    return value


def _integer(value: object, path: str, *, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ContractError(
            f"{path} must be an integer from {minimum} to {maximum}",
            f"set {path.rsplit('.', 1)[-1]} to a whole number in that range",
        )
    return value


def _list(value: object, path: str) -> list[object]:
    if type(value) is not list:
        raise ContractError(f"{path} must be an array", "replace it with a JSON array")
    return cast(list[object], value)


def _identifier_list(value: object, path: str, *, maximum: int) -> tuple[str, ...]:
    items = _list(value, path)
    if len(items) > maximum:
        raise ContractError(
            f"{path} has {len(items)} entries; maximum is {maximum}",
            "remove entries that are outside the v0.1 limit",
        )
    parsed = tuple(_identifier(item, f"{path}[{index}]") for index, item in enumerate(items))
    if len(set(parsed)) != len(parsed):
        raise ContractError(f"{path} contains a duplicate ID", "keep each ID only once")
    return parsed


def _state(value: object, path: str, *, allow_empty: bool) -> dict[str, str]:
    document = _object(value, path)
    if not allow_empty and not document:
        raise ContractError(f"{path} must not be empty", "declare at least one ready-state key")
    if len(document) > 500:
        raise ContractError(
            f"{path} has {len(document)} entries; maximum is 500",
            "remove state outside the v0.1 room contract",
        )
    result: dict[str, str] = {}
    for key, raw in document.items():
        state_key = _identifier(key, f"{path} key {key!r}")
        result[state_key] = _text(raw, f"{path}.{state_key}", maximum=120)
    return result


def _task(value: object, index: int) -> Task:
    path = f"root.tasks[{index}]"
    document = _object(value, path)
    _check_fields(document, _TASK_FIELDS, path)
    return Task(
        id=_identifier(document["id"], f"{path}.id"),
        title=_text(document["title"], f"{path}.title", maximum=200),
        location=_text(document["location"], f"{path}.location", maximum=120),
        duration_minutes=_integer(
            document["duration_minutes"],
            f"{path}.duration_minutes",
            minimum=1,
            maximum=240,
        ),
        after=_identifier_list(document["after"], f"{path}.after", maximum=199),
        resources=_identifier_list(document["resources"], f"{path}.resources", maximum=64),
        sets=_state(document["sets"], f"{path}.sets", allow_empty=True),
    )


def _find_dependency_cycle(tasks: tuple[Task, ...]) -> tuple[str, ...] | None:
    dependencies = {task.id: task.after for task in tasks}
    state: dict[str, int] = {task.id: 0 for task in tasks}
    stack: list[str] = []
    stack_index: dict[str, int] = {}

    def visit(task_id: str) -> tuple[str, ...] | None:
        state[task_id] = 1
        stack_index[task_id] = len(stack)
        stack.append(task_id)
        for dependency in dependencies[task_id]:
            if state[dependency] == 0:
                cycle = visit(dependency)
                if cycle is not None:
                    return cycle
            elif state[dependency] == 1:
                return (*stack[stack_index[dependency] :], dependency)
        stack.pop()
        del stack_index[task_id]
        state[task_id] = 2
        return None

    for task in tasks:
        if state[task.id] == 0:
            cycle = visit(task.id)
            if cycle is not None:
                return cycle
    return None


def _validate_task_graph(tasks: tuple[Task, ...], resources: tuple[str, ...]) -> None:
    task_ids = {task.id for task in tasks}
    resource_ids = set(resources)
    writers: dict[str, str] = {}

    for task in tasks:
        for dependency in task.after:
            if dependency not in task_ids:
                raise ContractError(
                    f"task {task.id!r} references unknown dependency {dependency!r}",
                    "define that task or remove it from after",
                )
        for resource in task.resources:
            if resource not in resource_ids:
                raise ContractError(
                    f"task {task.id!r} references unknown resource {resource!r}",
                    "declare it in root.resources or remove the task reference",
                )
        for key in task.sets:
            previous = writers.get(key)
            if previous is not None:
                raise ContractError(
                    f"state key {key!r} is written by both {previous!r} and {task.id!r}",
                    "keep exactly one task responsible for that final state",
                )
            writers[key] = task.id

    cycle = _find_dependency_cycle(tasks)
    if cycle is not None:
        raise ContractError(
            f"dependency cycle: {' -> '.join(cycle)}",
            "remove or change an after reference so the task graph is acyclic",
        )


def parse_room(value: object) -> Room:
    """Validate a decoded JSON value and return a trusted room model."""

    document = _object(value, "root")
    _check_fields(document, _ROOT_FIELDS, "root")

    schema_version = _integer(
        document["schema_version"], "root.schema_version", minimum=1, maximum=1
    )
    resetters = _integer(document["resetters"], "root.resetters", minimum=1, maximum=8)
    resources = _identifier_list(document["resources"], "root.resources", maximum=64)
    initial_state = _state(document["initial_state"], "root.initial_state", allow_empty=True)
    ready_state = _state(document["ready_state"], "root.ready_state", allow_empty=False)

    for key in ready_state.keys() - initial_state.keys():
        raise ContractError(
            f"root.ready_state key {key!r} is missing from root.initial_state",
            "record its observed post-game value in initial_state",
        )

    raw_tasks = _list(document["tasks"], "root.tasks")
    if not 1 <= len(raw_tasks) <= 200:
        raise ContractError(
            f"root.tasks must contain from 1 to 200 tasks; found {len(raw_tasks)}",
            "add a reset task or split a larger room into supported contracts",
        )
    tasks = tuple(_task(raw, index) for index, raw in enumerate(raw_tasks))
    task_ids = [task.id for task in tasks]
    if len(set(task_ids)) != len(task_ids):
        duplicate = next(task_id for task_id in task_ids if task_ids.count(task_id) > 1)
        raise ContractError(
            f"root.tasks contains duplicate task ID {duplicate!r}",
            "give every task a unique ID",
        )

    for task in tasks:
        for key in task.sets.keys() - initial_state.keys():
            raise ContractError(
                f"task {task.id!r} sets unknown state key {key!r}",
                "record the key's observed post-game value in initial_state",
            )

    _validate_task_graph(tasks, resources)

    return Room(
        schema_version=schema_version,
        name=_text(document["room"], "root.room", maximum=100),
        resetters=resetters,
        resources=resources,
        initial_state=initial_state,
        ready_state=ready_state,
        tasks=tasks,
    )
