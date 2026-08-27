from __future__ import annotations

import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path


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


def run_cli(*arguments: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "roomrearm", *arguments],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
    )


def write_room(path: Path, document: dict[str, object]) -> None:
    path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def test_validate_reports_real_contract_summary(tmp_path: Path) -> None:
    room = tmp_path / "room.json"
    write_room(room, room_document())

    result = run_cli("validate", str(room))

    assert result.returncode == 0
    assert result.stdout == "VALID Clockwork Study: 2 tasks, 2 resetters\n"
    assert result.stderr == ""


def test_plan_writes_ready_json_and_markdown(tmp_path: Path) -> None:
    room = tmp_path / "room.json"
    output = tmp_path / "compiled"
    write_room(room, room_document())

    result = run_cli("plan", str(room), "--out", str(output))

    assert result.returncode == 0
    assert "READY Clockwork Study: 2 tasks across 2 resetters in 3 minutes" in result.stdout
    plan = json.loads((output / "reset-plan.json").read_text(encoding="utf-8"))
    assert plan["status"] == "ready"
    assert "Status: **READY**" in (output / "reset-plan.md").read_text(encoding="utf-8")
    assert result.stderr == ""


def test_valid_but_incomplete_plan_writes_blockers_and_exits_one(tmp_path: Path) -> None:
    document = room_document()
    tasks = deepcopy(document["tasks"])
    assert isinstance(tasks, list)
    document["tasks"] = tasks[:1]
    room = tmp_path / "blocked.json"
    output = tmp_path / "blocked-output"
    write_room(room, document)

    result = run_cli("plan", str(room), "--out", str(output))

    assert result.returncode == 1
    assert "BLOCKED Clockwork Study" in result.stdout
    assert "state 'library_book' expected 'shelved' but ends as 'removed'" in result.stdout
    assert "fix: add or correct one task that sets 'library_book' to 'shelved'" in result.stdout
    plan = json.loads((output / "reset-plan.json").read_text(encoding="utf-8"))
    assert plan["status"] == "blocked"
    assert (output / "reset-plan.md").is_file()
    assert result.stderr == ""


def test_invalid_json_exits_two_with_location_and_no_traceback(tmp_path: Path) -> None:
    room = tmp_path / "invalid.json"
    room.write_text('{"schema_version": 1,', encoding="utf-8")

    result = run_cli("validate", str(room))

    assert result.returncode == 2
    assert "error: invalid JSON at line 1 column" in result.stderr
    assert "fix: correct the JSON syntax and run the command again" in result.stderr
    assert "Traceback" not in result.stderr


def test_output_file_collision_exits_two_with_repair(tmp_path: Path) -> None:
    room = tmp_path / "room.json"
    output_file = tmp_path / "not-a-directory"
    write_room(room, room_document())
    output_file.write_text("keep me", encoding="utf-8")

    result = run_cli("plan", str(room), "--out", str(output_file))

    assert result.returncode == 2
    assert "error: could not write output directory" in result.stderr
    assert "fix: choose a writable directory path and run the command again" in result.stderr
    assert output_file.read_text(encoding="utf-8") == "keep me"


def test_demo_creates_a_real_input_and_compiled_plan(tmp_path: Path) -> None:
    output = tmp_path / "demo"

    result = run_cli("demo", "--out", str(output))

    assert result.returncode == 0
    assert "READY Clockwork Study" in result.stdout
    assert (output / "room.json").is_file()
    assert (output / "reset-plan.json").is_file()
    assert (output / "reset-plan.md").is_file()
    generated_room = json.loads((output / "room.json").read_text(encoding="utf-8"))
    assert generated_room["tasks"]


def test_version_uses_the_installed_entry_point_contract() -> None:
    result = run_cli("--version")

    assert result.returncode == 0
    assert result.stdout == "roomrearm 0.1.0\n"
    assert result.stderr == ""
