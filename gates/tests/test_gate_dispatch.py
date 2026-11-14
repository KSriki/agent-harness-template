"""gate-dispatch.sh: the gate that runs is the one owned by the EDITED file's repo.

A home-repo session (skills/home-repo) edits child repos from a cwd that is not
theirs. Resolving the gate from the hook's cwd ran the wrong gate — or none —
for exactly that workflow. Fast mode (PostToolUse Edit|Write) carries
tool_input.file_path, so the repo root comes from the file; full mode (Stop)
carries no path and keeps the cwd fallback.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

DISPATCH = Path(__file__).resolve().parents[1] / "gate-dispatch.sh"


def make_repo(root: Path, with_gate: bool = True) -> Path:
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    if with_gate:
        gate = root / ".claude" / "gate.sh"
        gate.parent.mkdir()
        gate.write_text(
            '#!/usr/bin/env bash\necho "$1 $(pwd)" >> "$(dirname "$0")/ran.log"\nexit 0\n'
        )
        gate.chmod(0o755)
    return root


def ran(root: Path) -> list[str]:
    log = root / ".claude" / "ran.log"
    return log.read_text().splitlines() if log.exists() else []


def dispatch(mode: str, payload: dict) -> subprocess.CompletedProcess:
    env = {**os.environ, "PWD": "/"}
    return subprocess.run(
        ["bash", str(DISPATCH), mode],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        env=env,
        cwd="/",
    )


@pytest.fixture
def home_and_child(tmp_path):
    home = make_repo(tmp_path / "home")
    child = make_repo(tmp_path / "repos" / "child")
    (child / "src").mkdir()
    return home, child


def test_fast_mode_runs_the_edited_files_repo_gate(home_and_child):
    home, child = home_and_child
    payload = {
        "cwd": str(home),
        "tool_input": {"file_path": str(child / "src" / "x.py")},
    }
    assert dispatch("fast", payload).returncode == 0
    assert ran(child) == [f"fast {child.resolve()}"]
    assert ran(home) == []


def test_edit_to_a_not_yet_existing_dir_still_finds_the_repo(home_and_child):
    home, child = home_and_child
    new_file = child / "src" / "pkg" / "deep" / "new.py"  # Write creates the dirs
    payload = {"cwd": str(home), "tool_input": {"file_path": str(new_file)}}
    assert dispatch("fast", payload).returncode == 0
    assert ran(child) == [f"fast {child.resolve()}"]


def test_file_in_a_repo_without_a_gate_is_a_noop_not_the_cwd_gate(tmp_path):
    home = make_repo(tmp_path / "home")
    bare = make_repo(tmp_path / "bare", with_gate=False)
    payload = {"cwd": str(home), "tool_input": {"file_path": str(bare / "a.py")}}
    assert dispatch("fast", payload).returncode == 0
    assert ran(home) == []  # the home gate would lint the wrong tree


def test_file_outside_any_repo_falls_back_to_cwd(tmp_path):
    home = make_repo(tmp_path / "home")
    loose = tmp_path / "loose"
    loose.mkdir()
    payload = {"cwd": str(home), "tool_input": {"file_path": str(loose / "notes.md")}}
    assert dispatch("fast", payload).returncode == 0
    assert ran(home) == [f"fast {home.resolve()}"]


def test_full_mode_has_no_file_and_uses_cwd(home_and_child):
    home, _ = home_and_child
    assert dispatch("full", {"cwd": str(home)}).returncode == 0
    assert ran(home) == [f"full {home.resolve()}"]


def test_relative_file_path_resolves_against_cwd(home_and_child):
    home, _ = home_and_child
    payload = {"cwd": str(home), "tool_input": {"file_path": "src/y.py"}}
    assert dispatch("fast", payload).returncode == 0
    assert ran(home) == [f"fast {home.resolve()}"]
