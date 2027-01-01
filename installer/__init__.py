"""Install the harness onto a machine: Claude Code (links, gate hooks, the global
CLAUDE.md imports) and runtimes without @-imports (Pi), which get a generated copy.

Entry point: the ./harness script (see installer/__main__.py). Stdlib only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

from installer.ui import bold, dim, green, red, rule, yellow

REPO = Path(__file__).resolve().parent.parent


def link_global(config_dir: str | None = None, *, dry_run: bool = False) -> int:
    """Symlink THIS harness's skills/ + agents/ into the global Claude config dir,
    so every project on this machine sees them. Run once per machine; re-runnable.

        source = the directory this script lives in (the harness repo)
        target = config_dir, else $CLAUDE_CONFIG_DIR, else ~/.claude

    Directory-level symlinks on purpose: a new skill you add to the repo shows up
    everywhere automatically, no re-run needed. Per-project context (AGENTS.md)
    stays per-repo. Gate-don't-clobber: an existing real dir is never overwritten.
    """
    src = REPO
    target = Path(
        config_dir or os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")
    ).expanduser()

    rule("Link harness → global Claude config")
    print(dim(f"  source: {src}"))
    print(dim(f"  target: {target}"))
    if dry_run:
        print(yellow("  --dry-run: nothing will be written.\n"))

    # skills/ + agents/ load natively; harness → the clone root, so the global
    # CLAUDE.md can @-import docs/guardrails.md + the steering doc wherever the
    # clone lives (see install_global_claude).
    for name, s in (
        ("skills", src / "skills"),
        ("agents", src / "agents"),
        ("harness", src),
    ):
        if not s.is_dir():
            print(yellow(f"  ! {name}/ not found in {src} — skipped"))
            continue
        link = target / name
        if link.is_symlink() and os.path.realpath(str(link)) == os.path.realpath(
            str(s)
        ):
            print(f"  {green('✓')} {link}  (already linked)")
            continue
        if link.exists() or link.is_symlink():
            print(
                yellow(f"  ! {link} exists and is not a link to this repo — left as-is")
            )
            print(dim("      move it aside (or pass --config-dir) and re-run"))
            continue
        if dry_run:
            print(f"  · would link {link} → {s}")
            continue
        target.mkdir(parents=True, exist_ok=True)
        link.symlink_to(s)
        print(f"  {green('✓')} linked {link} → {s}")

    if not dry_run:
        print()
        print(
            "  "
            + bold("Restart Claude Code")
            + " (or start a new session) to load them."
        )
        print(
            dim(
                "  Available in every project now; new skills you add appear automatically."
            )
        )
        print(
            dim(
                "  Guardrails + steering load machine-wide once --global-claude adds the imports."
            )
        )
        print(
            dim("  Enforcement (opt-in): --install-hooks (machine-wide gate hooks) and")
        )
        print(dim("  --global-claude (tiny baseline CLAUDE.md). See gates/README.md."))
    return 0


def install_hooks(
    config_dir: str | None = None, *, full_gate: bool = True, dry_run: bool = False
) -> int:
    """Merge the gate hooks (gates/settings-hooks.json) into the global Claude
    settings: PreToolUse guard (pre_tool_guard.py) + PostToolUse fast + Stop full. No path is baked in: the hook command resolves the harness at
    runtime via the ~/.claude/skills symlink (created by --link-global), so the
    same settings.json works on any machine and survives moving this repo.

    The hooks fire in every project but act only where the project has opted in
    with .claude/gate.sh — global enforcement, per-project contract. Idempotent
    per hook (an existing machine gains only what it lacks); backs up settings.json.

    full_gate=False (cloud sessions) leaves out the Stop hook, and removes one an
    earlier install added: the full gate can need services a cloud session doesn't
    run, such as a database, and would fail every turn. CI runs it there.
    """
    src = REPO
    dispatch = src / "gates" / "gate-dispatch.sh"
    target = Path(
        config_dir or os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")
    ).expanduser()
    settings = target / "settings.json"

    # The command the hooks run: resolve <harness>/gates/gate-dispatch.sh from
    # the skills symlink at fire time; missing link or script → silent no-op.
    resolve = (
        'd="$(dirname "$(readlink -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"'
        ' 2>/dev/null)")/gates/gate-dispatch.sh"; [ -x "$d" ] && exec "$d" %s; exit 0'
    )

    guard = (
        'g="$(dirname "$(readlink -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"'
        ' 2>/dev/null)")/gates/pre_tool_guard.py"; [ -f "$g" ] && exec python3 "$g"; exit 0'
    )

    rule("Install gate hooks → global Claude settings")
    print(dim(f"  dispatch: resolved at runtime via {target / 'skills'} symlink"))
    print(dim(f"  settings: {settings}"))
    if not dispatch.exists():
        print(red("  gates/gate-dispatch.sh not found — is this the harness repo?"))
        return 1
    if not (target / "skills").is_symlink() and not (target / "gates").exists():
        print(
            yellow(
                f"  note: {target / 'skills'} is not a symlink yet — hooks will no-op "
                "until you run `harness install`."
            )
        )

    data: dict = {}
    if settings.exists():
        try:
            data = json.loads(settings.read_text())
        except Exception:
            print(
                red(
                    f"  {settings} is not valid JSON — fix it by hand first. Nothing written."
                )
            )
            return 1

    hooks = data.setdefault("hooks", {})

    def present(event: str, marker: str) -> bool:
        return any(
            marker in h.get("command", "")
            for e in hooks.get(event, [])
            for h in e.get("hooks", [])
        )

    wanted = [
        (
            "PreToolUse",
            "pre_tool_guard.py",
            {
                "matcher": "Bash|Edit|Write|MultiEdit|NotebookEdit",
                "hooks": [{"type": "command", "command": guard, "timeout": 10}],
            },
        ),
        (
            "PostToolUse",
            "gate-dispatch.sh",
            {
                "matcher": "Edit|Write|NotebookEdit",
                "hooks": [
                    {"type": "command", "command": resolve % "fast", "timeout": 120}
                ],
            },
        ),
        (
            "Stop",
            "gate-dispatch.sh",
            {
                "hooks": [
                    {"type": "command", "command": resolve % "full", "timeout": 600}
                ]
            },
        ),
    ]
    removed = ""
    if not full_gate:
        wanted = [w for w in wanted if w[0] != "Stop"]
        stop = hooks.get("Stop", [])
        keep = [e for e in stop if "gate-dispatch.sh" not in json.dumps(e)]
        if len(keep) != len(stop):
            removed = "removed the Stop gate"
            if keep:
                hooks["Stop"] = keep
            else:
                hooks.pop("Stop")
    missing = [(ev, entry) for ev, marker, entry in wanted if not present(ev, marker)]
    if not missing and not removed:
        print(f"  {green('✓')} gate hooks already installed — nothing to do")
        return 0
    for event, entry in missing:
        hooks.setdefault(event, []).append(entry)
    added = " · ".join([ev for ev, _ in missing] + ([removed] if removed else []))

    if dry_run:
        print(yellow(f"  --dry-run: would add {added} hook(s). Nothing written."))
        return 0

    target.mkdir(parents=True, exist_ok=True)
    if settings.exists():
        shutil.copy2(settings, settings.with_suffix(".json.bak"))
        print(dim(f"  backup → {settings.name}.bak"))
    settings.write_text(json.dumps(data, indent=2) + "\n")
    print(f"  {green('✓')} hooks installed ({added})")
    print(
        dim(
            "  They no-op until a project defines .claude/gate.sh — see gates/gate.sh.template."
        )
    )
    print("  " + bold("Restart Claude Code") + " to activate.")
    return 0


GLOBAL_IMPORTS = ("docs/guardrails.md", "docs/engineering-steering-doc.md")
# Matched by prefix, so blocks written under the old "(init.py --global-claude)"
# wording are still recognized and never appended twice.
IMPORT_MARK = "<!-- BEGIN agent-harness imports"
IMPORT_BEGIN = IMPORT_MARK + " (harness install) -->"
IMPORT_END = "<!-- END agent-harness imports -->"


def _import_block(target: Path) -> str:
    lines = [f"@{target / 'harness' / rel}" for rel in GLOBAL_IMPORTS]
    return "\n".join([IMPORT_BEGIN, *lines, IMPORT_END]) + "\n"


def install_global_claude(
    config_dir: str | None = None, *, dry_run: bool = False
) -> int:
    """Make every session on this machine load the harness's guardrails + steering.

    No global CLAUDE.md yet → copy gates/global-CLAUDE.md, then add the import
    block. One already exists → keep every line of it, back it up to
    CLAUDE.md.bak, and append the import block. The block @-imports through the
    ~/.claude/harness link (made by --link-global), so a `git pull` in the clone
    updates every project. Re-running is a no-op once the block is present."""
    src = REPO / "gates" / "global-CLAUDE.md"
    target = Path(
        config_dir or os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")
    ).expanduser()
    dest = target / "CLAUDE.md"
    block = _import_block(target)

    rule("Install global CLAUDE.md (guardrails + steering imports)")
    print(dim(f"  {dest}"))
    existing = dest.read_text() if dest.exists() else None
    if existing is not None and IMPORT_MARK in existing:
        print(f"  {green('✓')} imports already present — nothing to do")
        return 0
    if dry_run:
        print(yellow("  --dry-run: would add the import block. Nothing written."))
        print(dim("    " + block.replace("\n", "\n    ")))
        return 0
    target.mkdir(parents=True, exist_ok=True)
    if existing is None:
        dest.write_text(src.read_text().rstrip("\n") + "\n\n" + block)
        print(f"  {green('✓')} created — loads in every session on this machine.")
    else:
        shutil.copy2(dest, target / "CLAUDE.md.bak")
        sep = "" if existing.endswith("\n") else "\n"
        dest.write_text(existing + sep + "\n" + block)
        print(f"  {green('✓')} appended the import block (backup: CLAUDE.md.bak)")
    if not (target / "harness").exists():
        print(yellow("  ! ~/.claude/harness is missing — run --link-global too"))
    return 0


# ── Cloud sessions ────────────────────────────────────────────────────────────


def _link(link: Path, to: Path, *, dry_run: bool) -> bool:
    """Link `link` → `to`. An empty folder in the way is replaced; anything else
    that isn't already this link is left alone (False)."""
    if link.is_symlink() and os.path.realpath(link) == os.path.realpath(to):
        return True
    if link.is_dir() and not link.is_symlink() and not any(link.iterdir()):
        if dry_run:
            print(f"  · would replace empty {link} with a link → {to}")
            return True
        link.rmdir()
    elif link.exists() or link.is_symlink():
        print(yellow(f"  ! {link} exists and is not this harness's — left as-is"))
        return False
    if dry_run:
        print(f"  · would link {link} → {to}")
        return True
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(to)
    print(f"  {green('✓')} linked {link.name}")
    return True


def install_cloud(config_dir: str | None = None, *, dry_run: bool = False) -> int:
    """Install into a Claude Code cloud session's ~/.claude, which differs from a
    machine's in three ways: the platform keeps its own files in skills/ (so each
    skill is linked, not the folder); the hooks find gates/ beside skills/ (so
    gates/ gets its own link); and there is no Stop hook (see install_hooks)."""
    target = Path(
        config_dir or os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")
    ).expanduser()
    rule("Link harness → cloud session Claude config")
    print(dim(f"  target: {target}"))
    ok = all(
        [
            _link(target / "harness", REPO, dry_run=dry_run),
            _link(target / "agents", REPO / "agents", dry_run=dry_run),
            _link(target / "gates", REPO / "gates", dry_run=dry_run),
        ]
    )
    if not (target / "skills").is_symlink():
        _link_skills(REPO, target / "skills", dry_run=dry_run)
    rc = install_global_claude(config_dir, dry_run=dry_run)
    rc = install_hooks(config_dir, full_gate=False, dry_run=dry_run) or rc
    return rc or (0 if ok else 1)


# ── Runtime adapters (runtimes without @-imports get a generated copy) ───────

STEERING_MODES = ("core", "full")
PI_BEGIN = "<!-- BEGIN agent-harness (harness install --env=pi; edit the harness, then harness update) -->"
PI_END = "<!-- END agent-harness -->"


def _strip_frontmatter(text: str) -> str:
    """Frontmatter and HTML comments (maintainer notes, core markers) off: a
    copying runtime re-sends every byte of its rules file on every turn."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + 5 :]
    text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", text).strip("\n")


def runtime_rules(src: Path, runtime: str, steering: str) -> str:
    """Guardrails (always whole) + steering (core or full) + the runtime's own
    rules, as one block. `core` ends with a pointer so the rest stays reachable."""
    from harness_lint.validate import steering_core

    steering_doc = src / "docs" / "engineering-steering-doc.md"
    text = steering_doc.read_text()
    if steering == "full":
        steering_text = _strip_frontmatter(text)
    else:
        core = steering_core(text)
        if core is None:
            raise ValueError(f"{steering_doc}: core markers unbalanced")
        steering_text = (
            _strip_frontmatter(core)
            + f"\n\nThe rest of the steering doc (§0, §4–§9: directional docs, git,"
            f" SDLC, environments and cost, scale, stack defaults, docs, observability)"
            f" is at {steering_doc}. Read the section a task touches."
        )
    parts = [
        _strip_frontmatter((src / "docs" / "guardrails.md").read_text()),
        f"# Engineering steering ({steering})\n\n{steering_text}",
    ]
    runtime_doc = src / "docs" / "runtimes" / f"{runtime}.md"
    if runtime_doc.exists():
        parts.append(_strip_frontmatter(runtime_doc.read_text()))
    return "\n\n".join([PI_BEGIN, *parts, PI_END]) + "\n"


# Skills a fully local setup can't use: they exist to search the web.
LOCAL_EXCLUDED_SKILLS = ("debug-research",)
LOCAL_PROVIDER = "local"
DEFAULT_MODEL_URL = "http://localhost:11434/v1"  # Ollama's OpenAI-compatible API


def _link_skills(
    src: Path, skills_dir: Path, *, exclude: tuple[str, ...] = (), dry_run: bool
) -> None:
    """One link per skill (not a link to the whole folder: Pi documents scanning
    skill dirs, not following a linked skills root). Foreign dirs are left alone;
    an excluded skill's link is removed only if it is this harness's own."""
    for skill in sorted(p for p in (src / "skills").iterdir() if p.is_dir()):
        if skill.name.startswith("_"):
            continue
        link = skills_dir / skill.name
        ours = link.is_symlink() and os.path.realpath(link) == os.path.realpath(skill)
        if skill.name in exclude:
            if ours and not dry_run:
                link.unlink()
                print(f"  {green('✓')} unlinked {link.name} (needs the web)")
            elif ours:
                print(f"  · would unlink {link.name} (needs the web)")
            continue
        if ours:
            continue
        if link.exists() or link.is_symlink():
            print(yellow(f"  ! {link} exists and is not this harness's — left as-is"))
            continue
        if dry_run:
            print(f"  · would link {link} → {skill}")
            continue
        skills_dir.mkdir(parents=True, exist_ok=True)
        link.symlink_to(skill)
        print(f"  {green('✓')} linked {link.name}")


def _merge_json(path: Path, update, *, dry_run: bool) -> bool:
    """Apply `update(data)` to a JSON file, keeping every other key. Refuses to
    touch a file that doesn't parse rather than overwrite the user's config."""
    try:
        data = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError:
        print(red(f"  ! {path} is not valid JSON — left as-is; fix it and re-run"))
        return False
    new = update(json.loads(json.dumps(data)))
    if new == data:
        print(f"  {green('✓')} {path.name} already set")
    elif dry_run:
        print(f"  · would update {path.name}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(new, indent=2) + "\n")
        print(f"  {green('✓')} updated {path.name}")
    return True


def _pi_local_model(target: Path, model: str, model_url: str, *, dry_run: bool) -> bool:
    """Point Pi at a local (or self-hosted) OpenAI-compatible model server."""

    def provider(d: dict) -> dict:
        d.setdefault("providers", {})[LOCAL_PROVIDER] = {
            "baseUrl": model_url,
            "api": "openai-completions",
            "apiKey": "local",
            "models": [{"id": model}],
        }
        return d

    def defaults(d: dict) -> dict:
        d["defaultProvider"], d["defaultModel"] = LOCAL_PROVIDER, model
        return d

    return _merge_json(
        target / "models.json", provider, dry_run=dry_run
    ) and _merge_json(target / "settings.json", defaults, dry_run=dry_run)


def install_pi(
    pi_dir: str | None = None,
    *,
    steering: str = "core",
    local: bool = False,
    model: str | None = None,
    model_url: str = DEFAULT_MODEL_URL,
    dry_run: bool = False,
) -> int:
    """Install the harness into Pi (pi.dev): the rules block in AGENTS.md plus the
    skills; with `local`, also the model server and no web-only skills. The block
    is REPLACED on every run, so `harness update` carries harness changes and a
    steering switch; lines outside it are the user's and are kept."""
    if steering not in STEERING_MODES:
        print(red(f"  --steering must be one of {', '.join(STEERING_MODES)}"))
        return 2
    if local and not model:
        print(red("  --local needs --model=<id> (e.g. --model=qwen2.5-coder:7b)"))
        return 2
    src = REPO
    target = Path(
        pi_dir or os.environ.get("PI_CODING_AGENT_DIR") or (Path.home() / ".pi/agent")
    ).expanduser()
    dest = target / "AGENTS.md"
    block = runtime_rules(src, "pi", steering)

    rule(f"Install harness → Pi (steering: {steering}{', local' if local else ''})")
    print(dim(f"  {dest}"))
    existing = dest.read_text() if dest.exists() else None
    if existing is not None and PI_BEGIN in existing and PI_END in existing:
        head, rest = existing.split(PI_BEGIN, 1)
        new = head + block.rstrip("\n") + rest.split(PI_END, 1)[1]
    elif existing is not None:
        new = existing + ("" if existing.endswith("\n") else "\n") + "\n" + block
    else:
        new = block
    if new == existing:
        print(f"  {green('✓')} rules already up to date")
    elif dry_run:
        print(yellow("  --dry-run: would write the rules block. Nothing written."))
    else:
        target.mkdir(parents=True, exist_ok=True)
        if existing is not None and PI_BEGIN not in existing:
            shutil.copy2(dest, target / "AGENTS.md.bak")
            print(dim("  backup: AGENTS.md.bak"))
        dest.write_text(new)
        print(f"  {green('✓')} wrote the rules block")
    exclude = LOCAL_EXCLUDED_SKILLS if local else ()
    _link_skills(src, target / "skills", exclude=exclude, dry_run=dry_run)
    if local and not _pi_local_model(target, model, model_url, dry_run=dry_run):
        return 1
    if not dry_run:
        print("  " + bold("Restart Pi") + " to load them.")
        if local:
            print(
                dim(
                    "  Air-gapped? Start Pi with PI_OFFLINE=1 (no version or catalog checks)."
                )
            )
    return 0
