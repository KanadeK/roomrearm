"""Validated RoomRearm domain models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class Task:
    """One manual reset action after boundary validation."""

    id: str
    title: str
    location: str
    duration_minutes: int
    after: tuple[str, ...]
    resources: tuple[str, ...]
    sets: dict[str, str]


@dataclass(frozen=True, slots=True)
class Room:
    """A complete validated reset contract."""

    schema_version: int
    name: str
    resetters: int
    resources: tuple[str, ...]
    initial_state: dict[str, str]
    ready_state: dict[str, str]
    tasks: tuple[Task, ...]


@dataclass(frozen=True, slots=True)
class ScheduledTask:
    """One task placed on the deterministic reset timeline."""

    task_id: str
    title: str
    location: str
    resetter: int
    start_minute: int
    finish_minute: int
    resources: tuple[str, ...]
    after: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ReadyCheck:
    """The compiled result for one declared ready-state target."""

    key: str
    expected: str
    actual: str
    is_ready: bool
    established_by: str | None


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """A machine-readable blocker with a concrete repair."""

    code: str
    message: str
    fix: str


@dataclass(frozen=True, slots=True)
class Plan:
    """A compiled schedule and declared-readiness result."""

    status: Literal["ready", "blocked"]
    room: str
    resetters: int
    makespan_minutes: int
    tasks: tuple[ScheduledTask, ...]
    final_state: dict[str, str]
    ready_checks: tuple[ReadyCheck, ...]
    diagnostics: tuple[Diagnostic, ...]
