"""The `harness` command: one entry point for every install, flags saved for
`harness update`, `--local` only where it can work, and the cloud setup script."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import installer  # noqa: E402
from installer import __main__ as cli  # noqa: E402


@pytest.fixture
def home(tmp_path, monkeypatch):
    """Keep every write inside tmp: state file, bin dir, Claude and Pi dirs."""
    monkeypatch.setenv("HARNESS_STATE", str(tmp_path / "state.json"))
    monkeypatch.setenv("HARNESS_BIN_DIR", str(tmp_path / "bin"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("PI_CODING_AGENT_DIR", raising=False)
    return tmp_path


def state(home):
    return json.loads((home / "state.json").read_text())


def pi(home, *flags):
    return cli.main(["install", "--env=pi", f"--pi-dir={home / 'pi'}", *flags])


def test_claude_install_links_imports_and_saves(home):
    rc = cli.main(["install", f"--config-dir={home / 'claude'}"])
    assert rc == 0
    assert (home / "claude/harness").resolve() == REPO
    assert "guardrails.md" in (home / "claude/CLAUDE.md").read_text()
    assert state(home)["env"] == "claude"
    assert (home / "bin/harness").resolve() == REPO / "harness"


def test_local_needs_pi(home):
    rc = cli.main(["install", "--local", "--model=m", f"--config-dir={home / 'c'}"])
    assert rc == 2 and not (home / "c").exists() and not (home / "state.json").exists()


def test_local_needs_a_model(home):
    assert pi(home, "--local") == 2 and not (home / "pi").exists()


def test_pi_local_sets_model_and_drops_web_skills(home):
    (home / "pi").mkdir()
    (home / "pi/models.json").write_text('{"providers": {"mine": {"baseUrl": "x"}}}')
    (home / "pi/settings.json").write_text('{"theme": "dark"}')
    assert pi(home, "--local", "--model=qwen2.5-coder:7b") == 0
    models = json.loads((home / "pi/models.json").read_text())
    assert models["providers"]["mine"] == {"baseUrl": "x"}  # user's provider kept
    local = models["providers"][installer.LOCAL_PROVIDER]
    assert local["baseUrl"] == installer.DEFAULT_MODEL_URL
    assert local["models"] == [{"id": "qwen2.5-coder:7b"}]
    settings = json.loads((home / "pi/settings.json").read_text())
    assert settings == {
        "theme": "dark",
        "defaultProvider": installer.LOCAL_PROVIDER,
        "defaultModel": "qwen2.5-coder:7b",
    }
    assert not (home / "pi/skills/debug-research").exists()
    assert (home / "pi/skills/tdd").is_symlink()


def test_invalid_model_config_is_left_alone(home):
    (home / "pi").mkdir()
    (home / "pi/models.json").write_text("{not json")
    assert pi(home, "--local", "--model=m") == 1
    assert (home / "pi/models.json").read_text() == "{not json"


def test_update_reuses_saved_flags(home, monkeypatch):
    pulls = []
    monkeypatch.setattr(cli.subprocess, "call", lambda cmd: pulls.append(cmd) or 0)
    assert pi(home, "--steering=full", "--local", "--model=m") == 0
    assert cli.main(["update"]) == 0
    assert pulls and pulls[0][-2:] == ["pull", "--ff-only"]
    assert "## 7. Language & stack defaults" in (home / "pi/AGENTS.md").read_text()
    assert state(home)["local"] is True
    # a flag given again replaces its saved value: --no-local brings the web skill back
    assert cli.main(["update", "--no-local"]) == 0
    assert (home / "pi/skills/debug-research").is_symlink()
    assert state(home)["local"] is False


def test_update_stops_when_pull_fails(home, monkeypatch):
    monkeypatch.setattr(cli.subprocess, "call", lambda cmd: 1)
    assert cli.main(["update"]) == 1
    assert not (home / "state.json").exists()


def test_dry_run_writes_nothing(home):
    assert pi(home, "--dry-run") == 0
    assert not (home / "pi").exists() and not (home / "state.json").exists()
    assert not (home / "bin").exists()


def test_foreign_bin_entry_is_left_alone(home):
    (home / "bin").mkdir()
    (home / "bin/harness").write_text("someone else's")
    assert pi(home) == 0
    assert (home / "bin/harness").read_text() == "someone else's"


def test_corrupt_state_is_ignored(home):
    (home / "state.json").write_text("{nope")
    assert pi(home) == 0 and state(home)["env"] == "pi"


def test_shell_entry_point_works_through_a_symlink(home):
    """The ~/.local/bin link must resolve back to the clone from any directory."""
    (home / "bin").mkdir()
    (home / "bin/harness").symlink_to(REPO / "harness")
    env = {**os.environ, "HARNESS_STATE": str(home / "s.json")}
    r = subprocess.run(
        [str(home / "bin/harness"), "install", "--env=pi", f"--pi-dir={home / 'pi'}"],
        cwd=home,
        env=env,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "# Pi runtime rules" in (home / "pi/AGENTS.md").read_text()


def test_cloud_setup_script_clones_then_pulls_and_installs(tmp_path):
    """Run the printed script against a stand-in harness repo whose `harness`
    records how it was called."""
    src = tmp_path / "src"
    src.mkdir()
    stub = src / "harness"
    stub.write_text('#!/bin/sh\necho "$@" >> "$HOME/calls"\n')
    stub.chmod(0o755)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(src)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "stub"], check=True)
    script = tmp_path / "setup.sh"
    script.write_text(cli.cloud_setup_script())
    env = {
        **os.environ,
        "HOME": str(tmp_path / "home"),
        "HARNESS_REPO": f"file://{src}",
    }
    (tmp_path / "home").mkdir()
    for _ in range(2):  # fresh container, then a cached one
        r = subprocess.run(
            ["bash", str(script)], env=env, capture_output=True, text=True
        )
        assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "home/calls").read_text().splitlines() == [
        "install --env=claude"
    ] * 2


def test_cloud_setup_command_prints_the_script(capsys):
    assert cli.main(["cloud-setup"]) == 0
    assert capsys.readouterr().out == cli.cloud_setup_script()
