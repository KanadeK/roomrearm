"""Validated RoomRearm domain models."""

from __future__ import annotations

from dataclasses import dataclass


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
