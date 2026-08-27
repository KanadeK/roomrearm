"""Deterministic scheduling and declared-state closure."""

from __future__ import annotations

from roomrearm.model import Diagnostic, Plan, ReadyCheck, Room, ScheduledTask, Task


def _schedule(room: Room) -> tuple[ScheduledTask, ...]:
    scheduled_by_id: dict[str, ScheduledTask] = {}
    unscheduled = {task.id for task in room.tasks}
    resetter_available = [0] * room.resetters
    resource_available = {resource: 0 for resource in room.resources}
    generated: list[ScheduledTask] = []

    while unscheduled:
        candidates: list[tuple[int, int, str, int, Task]] = []
        for task in room.tasks:
            if task.id not in unscheduled or any(
                dependency not in scheduled_by_id for dependency in task.after
            ):
                continue
            dependency_finish = max(
                (scheduled_by_id[dependency].finish_minute for dependency in task.after),
                default=0,
            )
            resource_finish = max(
                (resource_available[resource] for resource in task.resources),
                default=0,
            )
            for resetter_index, available in enumerate(resetter_available):
                start = max(dependency_finish, resource_finish, available)
                finish = start + task.duration_minutes
                candidates.append((finish, start, task.id, resetter_index + 1, task))

        finish, start, _, resetter, task = min(candidates, key=lambda candidate: candidate[:4])
        placed = ScheduledTask(
            task_id=task.id,
            title=task.title,
            location=task.location,
            resetter=resetter,
            start_minute=start,
            finish_minute=finish,
            resources=task.resources,
            after=task.after,
        )
        generated.append(placed)
        scheduled_by_id[task.id] = placed
        unscheduled.remove(task.id)
        resetter_available[resetter - 1] = finish
        for resource in task.resources:
            resource_available[resource] = finish

    return tuple(
        sorted(
            generated,
            key=lambda task: (task.start_minute, task.finish_minute, task.task_id, task.resetter),
        )
    )


def compile_plan(room: Room) -> Plan:
    """Compile a validated room contract into a schedule and readiness result."""

    schedule = _schedule(room)
    final_state = dict(room.initial_state)
    writers: dict[str, str] = {}
    for task in room.tasks:
        for key, value in task.sets.items():
            final_state[key] = value
            writers[key] = task.id

    checks = tuple(
        ReadyCheck(
            key=key,
            expected=expected,
            actual=final_state[key],
            is_ready=final_state[key] == expected,
            established_by=writers.get(key),
        )
        for key, expected in sorted(room.ready_state.items())
    )
    diagnostics = tuple(
        Diagnostic(
            code="unresolved_ready_state",
            message=f"state {check.key!r} expected {check.expected!r} but ends as {check.actual!r}",
            fix=f"add or correct one task that sets {check.key!r} to {check.expected!r}",
        )
        for check in checks
        if not check.is_ready
    )

    return Plan(
        status="blocked" if diagnostics else "ready",
        room=room.name,
        resetters=room.resetters,
        makespan_minutes=max(task.finish_minute for task in schedule),
        tasks=schedule,
        final_state=final_state,
        ready_checks=checks,
        diagnostics=diagnostics,
    )
