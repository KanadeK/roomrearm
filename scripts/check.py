"""Run RoomRearm's complete local and CI release gate."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Sequence
from pathlib import Path
from typing import cast
from zipfile import ZipFile

ROOT = Path(__file__).parents[1]
READY = ROOT / "examples" / "clockwork-study.json"
BLOCKED = ROOT / "examples" / "missing-reset.json"
INVALID = ROOT / "examples" / "dependency-cycle.json"
ENVIRONMENT = os.environ.copy()
ENVIRONMENT["PYTHONUTF8"] = "1"
ENVIRONMENT.setdefault("UV_CACHE_DIR", str(ROOT / ".uv-cache"))


def _run(
    command: Sequence[str], *, expected: int = 0, capture: bool = False
) -> subprocess.CompletedProcess[str]:
    print(f"+ {' '.join(command)}", flush=True)
    result = subprocess.run(
        list(command),
        cwd=ROOT,
        env=ENVIRONMENT,
        check=False,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )
    if result.returncode != expected:
        if capture:
            print(result.stdout, end="", file=sys.stdout)
            print(result.stderr, end="", file=sys.stderr)
        raise SystemExit(
            f"command exited {result.returncode}; expected {expected}: {' '.join(command)}"
        )
    return result


def _check_runtime_dependencies() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    dependencies = cast(list[object], project["dependencies"])
    if dependencies:
        raise SystemExit(f"runtime dependencies must remain empty: {dependencies}")


def _executable_in(virtual_environment: Path, name: str) -> Path:
    if os.name == "nt":
        return virtual_environment / "Scripts" / f"{name}.exe"
    return virtual_environment / "bin" / name


def _python_in(virtual_environment: Path) -> Path:
    if os.name == "nt":
        return virtual_environment / "Scripts" / "python.exe"
    return virtual_environment / "bin" / "python"


def _exercise_source(temporary: Path) -> None:
    ready_output = temporary / "ready"
    blocked_output = temporary / "blocked"
    demo_output = temporary / "demo"
    python = sys.executable

    _run([python, "-m", "roomrearm", "validate", str(READY)])
    _run([python, "-m", "roomrearm", "plan", str(READY), "--out", str(ready_output)])
    ready_plan = cast(
        dict[str, object],
        json.loads((ready_output / "reset-plan.json").read_text(encoding="utf-8")),
    )
    if ready_plan["status"] != "ready":
        raise SystemExit("clockwork-study example did not compile as ready")

    _run(
        [python, "-m", "roomrearm", "plan", str(BLOCKED), "--out", str(blocked_output)],
        expected=1,
    )
    blocked_plan = cast(
        dict[str, object],
        json.loads((blocked_output / "reset-plan.json").read_text(encoding="utf-8")),
    )
    if blocked_plan["status"] != "blocked":
        raise SystemExit("missing-reset example did not remain blocked")

    _run([python, "-m", "roomrearm", "validate", str(INVALID)], expected=2)
    _run([python, "-m", "roomrearm", "demo", "--out", str(demo_output)])


def _exercise_packages(temporary: Path) -> None:
    assets = temporary / "release-assets"
    _run(
        [
            sys.executable,
            str(ROOT / "scripts" / "package_release.py"),
            "--output",
            str(assets),
        ]
    )
    expected = {
        "roomrearm-0.1.0-py3-none-any.whl",
        "roomrearm-0.1.0.pyz",
        "roomrearm-0.1.0.tar.gz",
        "roomrearm-demo-0.1.0.zip",
    }
    actual = {asset.name for asset in assets.iterdir()}
    if actual != expected:
        raise SystemExit(f"unexpected release assets: {sorted(actual)}")

    with ZipFile(assets / "roomrearm-demo-0.1.0.zip") as demo_bundle:
        if set(demo_bundle.namelist()) != {"reset-plan.json", "reset-plan.md", "room.json"}:
            raise SystemExit(f"unexpected demo bundle members: {demo_bundle.namelist()}")

    clean_environment = temporary / "clean-environment"
    _run([sys.executable, "-m", "venv", str(clean_environment)])
    clean_python = _python_in(clean_environment)
    wheel = assets / "roomrearm-0.1.0-py3-none-any.whl"
    _run([str(clean_python), "-m", "pip", "install", "--no-deps", str(wheel)])
    roomrearm = _executable_in(clean_environment, "roomrearm")
    version = _run([str(roomrearm), "--version"], capture=True)
    if version.stdout.strip() != "roomrearm 0.1.0":
        raise SystemExit(f"unexpected installed version output: {version.stdout!r}")
    installed_output = temporary / "installed-ready"
    _run([str(roomrearm), "plan", str(READY), "--out", str(installed_output)])
    installed_plan = cast(
        dict[str, object],
        json.loads((installed_output / "reset-plan.json").read_text(encoding="utf-8")),
    )
    if installed_plan["status"] != "ready":
        raise SystemExit("installed entry point did not compile the ready example")

    pyz = assets / "roomrearm-0.1.0.pyz"
    pyz_version = _run([sys.executable, str(pyz), "--version"], capture=True)
    if pyz_version.stdout.strip() != "roomrearm 0.1.0":
        raise SystemExit(f"unexpected pyz version output: {pyz_version.stdout!r}")
    pyz_output = temporary / "pyz-blocked"
    _run(
        [sys.executable, str(pyz), "plan", str(BLOCKED), "--out", str(pyz_output)],
        expected=1,
    )


def main() -> int:
    _run(["uv", "lock", "--check"])
    _run(["uv", "run", "--no-sync", "ruff", "format", "--check", "."])
    _run(["uv", "run", "--no-sync", "ruff", "check", "."])
    _run(["uv", "run", "--no-sync", "mypy", "src", "scripts"])
    _run(
        [
            "uv",
            "run",
            "--no-sync",
            "pytest",
            "--basetemp",
            str(ROOT / ".test-tmp"),
            "--cov=roomrearm",
            "--cov-branch",
            "--cov-report=term-missing",
            "--cov-fail-under=90",
        ]
    )
    _check_runtime_dependencies()
    with tempfile.TemporaryDirectory(prefix="roomrearm-check-") as directory:
        temporary = Path(directory)
        _exercise_source(temporary)
        _exercise_packages(temporary)
    print("RoomRearm release gate: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
