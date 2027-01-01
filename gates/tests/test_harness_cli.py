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


def stub_repo(tmp_path, exit_code=0):
    """A stand-in harness repo whose `harness` records how it was called."""
    src = tmp_path / "src"
    src.mkdir()
    stub = src / "harness"
    stub.write_text(f'#!/bin/sh\necho "$@" >> "$HOME/calls"\nexit {exit_code}\n')
    stub.chmod(0o755)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(src)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "stub"], check=True)
    script = tmp_path / "setup.sh"
    script.write_text(cli.cloud_setup_script())
    (tmp_path / "home").mkdir()
    env = {
        **os.environ,
        "HOME": str(tmp_path / "home"),
        "HARNESS_REPO": f"file://{src}",
    }
    return script, env


def run_script(script, env):
    return subprocess.run(
        ["bash", str(script)], env=env, capture_output=True, text=True
    )


def test_cloud_setup_script_clones_then_pulls_and_installs(tmp_path):
    script, env = stub_repo(tmp_path)
    for _ in range(2):  # fresh container, then a cached one
        r = run_script(script, env)
        assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "home/calls").read_text().splitlines() == ["install --cloud"] * 2
    assert not (tmp_path / "home/.claude/CLAUDE.md").exists()


def test_cloud_setup_failure_warns_but_never_blocks(tmp_path):
    """A failed install must not stop the session from starting, and must not
    lose the guardrails silently: the session is told to warn the person."""
    script, env = stub_repo(tmp_path, exit_code=1)
    r = run_script(script, env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "failed to load" in (tmp_path / "home/.claude/CLAUDE.md").read_text()


def cloud_dir(home):
    """A cloud container's ~/.claude: the platform's own file in skills/ and an
    empty agents/ folder already there."""
    c = home / "claude"
    (c / "skills/platform-skill").mkdir(parents=True)
    (c / "skills/platform-skill/SKILL.md").write_text("theirs")
    (c / "agents").mkdir()
    return c


def test_cloud_install_links_each_skill_and_gates(home):
    c = cloud_dir(home)
    assert cli.main(["install", "--cloud", f"--config-dir={c}"]) == 0
    assert (c / "skills/platform-skill/SKILL.md").read_text() == "theirs"
    assert (c / "skills/tdd").resolve() == REPO / "skills/tdd"
    assert not (c / "skills/_TEMPLATE").exists()
    assert (c / "agents").resolve() == REPO / "agents"
    assert (c / "gates").resolve() == REPO / "gates"
    assert (c / "harness").resolve() == REPO
    assert "guardrails.md" in (c / "CLAUDE.md").read_text()
    hooks = json.loads((c / "settings.json").read_text())["hooks"]
    assert set(hooks) == {"PreToolUse", "PostToolUse"}  # no full gate in the cloud


def test_cloud_hooks_find_the_gates(home):
    """The hooks locate gates/ beside the skills path at fire time. With skills/
    a real folder in the cloud, that only works through the gates link."""
    c = cloud_dir(home)
    assert cli.main(["install", "--cloud", f"--config-dir={c}"]) == 0
    hooks = json.loads((c / "settings.json").read_text())["hooks"]
    cmd = hooks["PostToolUse"][0]["hooks"][0]["command"]
    probe = cmd.replace('exec "$d" fast; exit 0', "echo found; exit 0")
    r = subprocess.run(
        ["sh", "-c", probe],
        env={**os.environ, "CLAUDE_CONFIG_DIR": str(c)},
        capture_output=True,
        text=True,
    )
    assert r.stdout.strip() == "found"


def test_cloud_install_drops_an_old_stop_gate_and_reruns_cleanly(home):
    c = cloud_dir(home)
    mine = {"hooks": [{"type": "command", "command": "echo bye"}]}
    old_gate = {"hooks": [{"type": "command", "command": "x/gate-dispatch.sh full"}]}
    (c / "settings.json").write_text(json.dumps({"hooks": {"Stop": [mine, old_gate]}}))
    assert cli.main(["install", "--cloud", f"--config-dir={c}"]) == 0
    first = (c / "settings.json").read_text()
    assert json.loads(first)["hooks"]["Stop"] == [mine]
    assert cli.main(["install", "--cloud", f"--config-dir={c}"]) == 0
    assert (c / "settings.json").read_text() == first


def test_cloud_needs_claude(home):
    assert pi(home, "--cloud") == 2 and not (home / "pi").exists()


def test_cloud_setup_command_prints_the_script(capsys):
    assert cli.main(["cloud-setup"]) == 0
    assert capsys.readouterr().out == cli.cloud_setup_script()


def test_cloud_guide_shows_the_script_harness_prints():
    """docs/cloud-sessions.md is what people paste from; it must not drift from
    `harness cloud-setup`."""
    guide = (REPO / "docs/cloud-sessions.md").read_text()
    assert f"```bash\n{cli.cloud_setup_script()}```" in guide


def test_shell_entry_point_ignores_an_installer_in_the_current_dir(home):
    """`harness` must run the installer beside the script, not one that happens
    to sit in the directory it's run from (e.g. another harness checkout)."""
    decoy = home / "work/installer"
    decoy.mkdir(parents=True)
    (decoy / "__init__.py").write_text("raise SystemExit('decoy installer ran')")
    (decoy / "__main__.py").write_text("raise SystemExit('decoy installer ran')")
    env = {**os.environ, "HARNESS_STATE": str(home / "s.json")}
    r = subprocess.run(
        [str(REPO / "harness"), "install", "--env=pi", f"--pi-dir={home / 'pi'}"],
        cwd=decoy.parent,
        env=env,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "decoy" not in r.stderr
