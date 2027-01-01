"""The `harness` command: install, update, check, cloud-setup.

    harness install [--env=claude|pi] [--steering=core|full]
                    [--local --model=ID [--model-url=URL]] [--cloud] [--dry-run]
    harness update          git pull the harness, then install with the saved flags
    harness check           run the harness repo's full gate
    harness cloud-setup     print the script to paste into a cloud environment

Flags given to `install` or `update` are saved (in $HARNESS_STATE, else
$XDG_CONFIG_HOME/agent-harness/install.json, else ~/.config/...), so the next
`harness update` needs none. A flag given again replaces its saved value.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import installer
from installer.ui import dim, green, red, yellow

ENVS = ("claude", "pi")
DEFAULTS = {
    "env": "claude",
    "steering": "core",
    "local": False,
    "cloud": False,
    "model": None,
    "model_url": installer.DEFAULT_MODEL_URL,
    "config_dir": None,
    "pi_dir": None,
}
REPO_URL = "https://github.com/KSriki/agent-harness-template.git"


def state_path() -> Path:
    if os.environ.get("HARNESS_STATE"):
        return Path(os.environ["HARNESS_STATE"])
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "agent-harness" / "install.json"


def load_state() -> dict:
    path = state_path()
    try:
        saved = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError:
        print(yellow(f"  ! {path} is not valid JSON — ignoring saved choices"))
        saved = {}
    return {k: saved[k] for k in DEFAULTS if k in saved}


def save_state(choices: dict) -> None:
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(choices, indent=2) + "\n")


def link_bin(*, dry_run: bool) -> None:
    """Put `harness` on PATH via ~/.local/bin (or $HARNESS_BIN_DIR). Never
    replaces a file that isn't already this link."""
    bin_dir = Path(os.environ.get("HARNESS_BIN_DIR") or Path.home() / ".local/bin")
    link, script = bin_dir / "harness", installer.REPO / "harness"
    if link.is_symlink() and os.path.realpath(link) == os.path.realpath(script):
        return
    if link.exists() or link.is_symlink():
        print(yellow(f"  ! {link} exists and is not this harness — left as-is"))
        return
    if dry_run:
        print(f"  · would link {link} → {script}")
        return
    bin_dir.mkdir(parents=True, exist_ok=True)
    link.symlink_to(script)
    print(f"  {green('✓')} linked {link} (the `harness` command)")
    if str(bin_dir) not in os.environ.get("PATH", "").split(os.pathsep):
        print(dim(f"  {bin_dir} is not on your PATH; add it, or run {script}"))


def install(choices: dict, *, dry_run: bool) -> int:
    if choices["env"] not in ENVS:
        print(red(f"  --env must be one of {', '.join(ENVS)}"))
        return 2
    if choices["local"] and choices["env"] != "pi":
        print(red("  --local needs --env=pi: Claude Code runs only Claude models"))
        return 2
    if choices["cloud"] and choices["env"] != "claude":
        print(
            red("  --cloud is for Claude Code cloud sessions: use it with --env=claude")
        )
        return 2
    if choices["cloud"]:
        rc = installer.install_cloud(choices["config_dir"], dry_run=dry_run)
    elif choices["env"] == "claude":
        rc = installer.link_global(choices["config_dir"], dry_run=dry_run)
        rc = installer.install_hooks(choices["config_dir"], dry_run=dry_run) or rc
        rc = (
            installer.install_global_claude(choices["config_dir"], dry_run=dry_run)
            or rc
        )
    else:
        rc = installer.install_pi(
            choices["pi_dir"],
            steering=choices["steering"],
            local=choices["local"],
            model=choices["model"],
            model_url=choices["model_url"],
            dry_run=dry_run,
        )
    if rc == 0:
        link_bin(dry_run=dry_run)
        if not dry_run:
            save_state(choices)
    return rc


def cloud_setup_script() -> str:
    """What to paste into a Claude Code cloud environment's setup script. A cloud
    container starts with an empty ~/.claude; this clones the harness and installs."""
    return f"""#!/usr/bin/env bash
# Agent harness for Claude Code cloud sessions: paste into the cloud
# environment's setup script (printed by `harness cloud-setup`; guide:
# docs/cloud-sessions.md). Clones the harness, or pulls it in a cached
# container, then runs `harness install --cloud`. Needs git and python3.
REPO_URL="${{HARNESS_REPO:-{REPO_URL}}}"
DEST="$HOME/agent-harness"
export GIT_TERMINAL_PROMPT=0
load_harness() {{
  if [ -d "$DEST/.git" ]; then
    git -C "$DEST" pull --quiet --ff-only || return 1
  else
    git clone --quiet --depth 1 "$REPO_URL" "$DEST" || return 1
  fi
  "$DEST/harness" install --cloud
}}
if ! load_harness; then
  # Never block a session, but never lose the guardrails silently either.
  mkdir -p "$HOME/.claude"
  echo "The agent harness (guardrails, steering doc, skills, hooks) failed to load in this cloud session. Tell the person before doing any work." >> "$HOME/.claude/CLAUDE.md"
fi
exit 0
"""


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="harness", description="Install and update the agent harness."
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, text in (
        ("install", "install the harness for an agent runtime"),
        ("update", "git pull the harness, then install with the saved flags"),
    ):
        s = sub.add_parser(name, help=text)
        s.add_argument("--env", help="claude (default) or pi")
        s.add_argument("--steering", help="core (default) or full; runtimes that copy")
        s.add_argument(
            "--local", action="store_true", default=None, help="pi only: local model"
        )
        s.add_argument(
            "--no-local", dest="local", action="store_false", help="undo --local"
        )
        s.add_argument(
            "--cloud",
            action="store_true",
            default=None,
            help="claude only: a cloud session's ~/.claude (no Stop hook)",
        )
        s.add_argument("--model", help="model id on the local server (with --local)")
        s.add_argument("--model-url", help=f"default {installer.DEFAULT_MODEL_URL}")
        s.add_argument("--config-dir", help="Claude config dir (default ~/.claude)")
        s.add_argument("--pi-dir", help="Pi config dir (default ~/.pi/agent)")
        s.add_argument(
            "--dry-run", action="store_true", help="show changes, write nothing"
        )
    sub.add_parser("check", help="run the harness repo's full gate")
    sub.add_parser("cloud-setup", help="print the cloud environment setup script")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.cmd == "check":
        return subprocess.call(
            ["bash", str(installer.REPO / ".claude/gate.sh"), "full"]
        )
    if args.cmd == "cloud-setup":
        sys.stdout.write(cloud_setup_script())
        return 0
    if args.cmd == "update":
        pulled = subprocess.call(
            ["git", "-C", str(installer.REPO), "pull", "--ff-only"]
        )
        if pulled != 0:
            print(red("  git pull failed — nothing installed"))
            return pulled
    given = {k: getattr(args, k) for k in DEFAULTS if getattr(args, k) is not None}
    choices = {**DEFAULTS, **load_state(), **given}
    return install(choices, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
