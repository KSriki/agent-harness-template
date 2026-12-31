"""Makefile: `make install` / `make dry-run` wrap init.py's global flags, so a new
machine is one command. Runs the real targets against a temp config dir."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(shutil.which("make") is None, reason="no make")


def make(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["make", "-C", str(REPO), *args], capture_output=True, text=True, check=False
    )


def test_install_sets_up_links_hooks_and_imports(tmp_path):
    r = make("install", f"CONFIG_DIR={tmp_path}")
    assert r.returncode == 0, r.stdout + r.stderr
    for name in ("skills", "agents", "harness"):
        assert (tmp_path / name).is_symlink(), name
    assert (tmp_path / "settings.json").is_file()
    assert (
        "@" + str(tmp_path / "harness" / "docs/guardrails.md")
        in (tmp_path / "CLAUDE.md").read_text().splitlines()
    )


def test_install_does_not_build_a_file_from_install_sh(tmp_path):
    """make's built-in `%: %.sh` rule turns `make install` into `cp install.sh install`
    (GNU Make 3.81, even for a .PHONY target). The Makefile must cancel it."""
    stray = REPO / "install"
    stray.unlink(missing_ok=True)
    assert make("install", f"CONFIG_DIR={tmp_path}").returncode == 0
    assert not stray.exists()


def test_install_twice_changes_nothing(tmp_path):
    make("install", f"CONFIG_DIR={tmp_path}")
    before = (tmp_path / "CLAUDE.md").read_text()
    assert make("install", f"CONFIG_DIR={tmp_path}").returncode == 0
    assert (tmp_path / "CLAUDE.md").read_text() == before


def test_dry_run_writes_nothing(tmp_path):
    r = make("dry-run", f"CONFIG_DIR={tmp_path}")
    assert r.returncode == 0, r.stdout + r.stderr
    assert list(tmp_path.iterdir()) == []


def test_help_is_the_default_and_lists_targets():
    r = make()
    assert r.returncode == 0
    for target in ("install", "update", "dry-run", "check"):
        assert target in r.stdout
