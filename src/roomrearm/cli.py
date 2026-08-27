"""Command-line interface for RoomRearm."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from roomrearm import __version__
from roomrearm.demo import DEMO_DOCUMENT
from roomrearm.loader import ContractError, load_room, parse_room
from roomrearm.model import Plan
from roomrearm.planner import compile_plan
from roomrearm.render import render_json, render_markdown


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="roomrearm",
        description="Compile an escape-room reset contract into a staff run sheet.",
    )
    parser.add_argument("--version", action="version", version=f"roomrearm {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate a room JSON contract")
    validate.add_argument("room", type=Path, metavar="ROOM.json")

    plan = commands.add_parser("plan", help="compile JSON and Markdown reset plans")
    plan.add_argument("room", type=Path, metavar="ROOM.json")
    plan.add_argument("--out", type=Path, required=True, metavar="DIRECTORY")

    demo = commands.add_parser("demo", help="write and compile the built-in room example")
    demo.add_argument("--out", type=Path, required=True, metavar="DIRECTORY")
    return parser


def _write_plan(output: Path, plan: Plan) -> None:
    try:
        output.mkdir(parents=True, exist_ok=True)
        (output / "reset-plan.json").write_text(render_json(plan), encoding="utf-8", newline="\n")
        (output / "reset-plan.md").write_text(render_markdown(plan), encoding="utf-8", newline="\n")
    except OSError as error:
        raise ContractError(
            f"could not write output directory {str(output)!r}: {error}",
            "choose a writable directory path and run the command again",
        ) from error


def _print_result(plan: Plan) -> int:
    print(
        f"{plan.status.upper()} {plan.room}: {len(plan.tasks)} tasks across "
        f"{plan.resetters} resetters in {plan.makespan_minutes} minutes"
    )
    for diagnostic in plan.diagnostics:
        print(diagnostic.message)
        print(f"fix: {diagnostic.fix}")
    return 0 if plan.status == "ready" else 1


def _run(arguments: argparse.Namespace) -> int:
    if arguments.command == "validate":
        room = load_room(arguments.room)
        print(f"VALID {room.name}: {len(room.tasks)} tasks, {room.resetters} resetters")
        return 0

    if arguments.command == "plan":
        plan = compile_plan(load_room(arguments.room))
        _write_plan(arguments.out, plan)
        return _print_result(plan)

    output: Path = arguments.out
    try:
        output.mkdir(parents=True, exist_ok=True)
        (output / "room.json").write_text(
            json.dumps(DEMO_DOCUMENT, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    except OSError as error:
        raise ContractError(
            f"could not write output directory {str(output)!r}: {error}",
            "choose a writable directory path and run the command again",
        ) from error
    plan = compile_plan(parse_room(DEMO_DOCUMENT))
    _write_plan(output, plan)
    return _print_result(plan)


def main(arguments: list[str] | None = None) -> int:
    """Run the CLI and return its documented process exit code."""

    try:
        return _run(_parser().parse_args(arguments))
    except ContractError as error:
        print(f"error: {error.message}", file=sys.stderr)
        print(f"fix: {error.fix}", file=sys.stderr)
        return 2
