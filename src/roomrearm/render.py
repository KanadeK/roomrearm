"""Stable machine-readable and human-readable plan renderers."""

from __future__ import annotations

import html
import json

from roomrearm.model import Plan, ScheduledTask


def _json_document(plan: Plan) -> dict[str, object]:
    return {
        "plan_version": 1,
        "status": plan.status,
        "room": plan.room,
        "resetters": plan.resetters,
        "makespan_minutes": plan.makespan_minutes,
        "tasks": [
            {
                "id": task.task_id,
                "title": task.title,
                "location": task.location,
                "resetter": task.resetter,
                "start_minute": task.start_minute,
                "finish_minute": task.finish_minute,
                "resources": list(task.resources),
                "after": list(task.after),
            }
            for task in plan.tasks
        ],
        "final_state": plan.final_state,
        "ready_checks": [
            {
                "key": check.key,
                "expected": check.expected,
                "actual": check.actual,
                "is_ready": check.is_ready,
                "established_by": check.established_by,
            }
            for check in plan.ready_checks
        ],
        "diagnostics": [
            {
                "code": diagnostic.code,
                "message": diagnostic.message,
                "fix": diagnostic.fix,
            }
            for diagnostic in plan.diagnostics
        ],
    }


def render_json(plan: Plan) -> str:
    """Render a stable UTF-8 JSON document."""

    return json.dumps(_json_document(plan), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _markdown_text(value: str) -> str:
    escaped = html.escape(value, quote=False)
    for character in ("\\", "`", "*", "[", "]", "(", ")", "|"):
        escaped = escaped.replace(character, f"\\{character}")
    return escaped


def _ids(values: tuple[str, ...]) -> str:
    return ", ".join(f"`{value}`" for value in values) if values else "—"


def _task_line(task: ScheduledTask) -> str:
    resources = f" Resources: {_ids(task.resources)}." if task.resources else ""
    return (
        f"- [ ] **{task.start_minute}-{task.finish_minute} min** — "
        f"{_markdown_text(task.title)} (`{task.task_id}`) at "
        f"{_markdown_text(task.location)}.{resources}"
    )


def render_markdown(plan: Plan) -> str:
    """Render a portable reset run sheet without executable markup."""

    lines = [
        f"# Reset plan: {_markdown_text(plan.room)}",
        "",
        f"Status: **{plan.status.upper()}**",
        "",
        (
            f"Declared makespan: **{plan.makespan_minutes} minutes** across "
            f"**{plan.resetters} resetters**."
        ),
        "",
        "> This checks only the declared model; it does not prove physical execution.",
        "",
        "## Timeline",
        "",
        "| Start | Finish | Resetter | Task | Location | Resources | After |",
        "| ---: | ---: | ---: | --- | --- | --- | --- |",
    ]
    for task in plan.tasks:
        lines.append(
            f"| {task.start_minute} | {task.finish_minute} | {task.resetter} | "
            f"{_markdown_text(task.title)} | {_markdown_text(task.location)} | "
            f"{_ids(task.resources)} | {_ids(task.after)} |"
        )

    for resetter in range(1, plan.resetters + 1):
        lines.extend(["", f"## Resetter {resetter}", ""])
        assignments = [task for task in plan.tasks if task.resetter == resetter]
        if assignments:
            lines.extend(_task_line(task) for task in assignments)
        else:
            lines.append("- No tasks assigned.")

    lines.extend(
        [
            "",
            "## Declared readiness",
            "",
            "| State | Expected | Final | Result | Established by |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for check in plan.ready_checks:
        result = "READY" if check.is_ready else "MISMATCH"
        source = f"`{check.established_by}`" if check.established_by else "initial state"
        lines.append(
            f"| `{check.key}` | {_markdown_text(check.expected)} | "
            f"{_markdown_text(check.actual)} | **{result}** | {source} |"
        )

    if plan.diagnostics:
        lines.extend(["", "## Blockers", ""])
        for diagnostic in plan.diagnostics:
            lines.append(
                f"- `{diagnostic.code}`: {_markdown_text(diagnostic.message)} "
                f"Fix: {_markdown_text(diagnostic.fix)}."
            )

    return "\n".join(lines) + "\n"
