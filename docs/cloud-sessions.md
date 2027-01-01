# The harness in Claude Code cloud sessions

On your own machine, `make install` links the harness into `~/.claude`. A cloud session
doesn't have your `~/.claude`, so without the script below it starts with no guardrails,
steering doc, skills, agents or hooks. The script rebuilds the same paths when a new cloud
session starts, so projects don't need their own copies.

## How the pieces fit

```mermaid
flowchart LR
    E["Cloud environment<br/>setup script"] -- "clones main" --> R["GitHub<br/>this repo"]
    E -- "links" --> C["~/.claude in the<br/>cloud session"]
    G["GitHub<br/>your project"] -- "cloned" --> S["New cloud session"]
    C -- "guardrails, steering,<br/>skills, agents, hooks" --> S
    S -- "pushes a branch,<br/>opens a PR" --> G
    G -- "runs gate.sh full" --> CI["GitHub Actions"]
```

- **Cloud session:** Claude Code running on a machine that Anthropic hosts, started from
  claude.ai/code, the desktop app or a project thread.
- **Cloud environment:** the saved settings each cloud session starts with: network access,
  variables and the setup script. One environment can serve many projects.
- **GitHub:** holds the code. The session clones your project from it and pushes branches back.
  For a private project or for pushing, connect GitHub and install the Claude GitHub App on
  the repo. This harness repo is public, so the script needs no login to clone it.

## Set it up

1. At claude.ai/code, open the environment your sessions use. In a project: **Project settings**,
   then **Environment**, then the gear beside the environment.
2. Paste the script below into **Setup script** and save.
3. Start a **new** session. Sessions that are already open don't get it.
4. Check it. Ask the new session: "Without changing anything, tell me whether the guardrails and
   steering doc are loaded, whether you have the `tdd` and `run-tests` skills, and which hooks
   are in `~/.claude/settings.json`."

## The script

```bash
#!/bin/bash
# Load KSriki/agent-harness-template in cloud sessions, with the same
# ~/.claude paths as on the Mac: harness, skills, agents, CLAUDE.md, hooks.
C="$HOME/.claude"
H="$HOME/.agent-harness"
export GIT_TERMINAL_PROMPT=0
mkdir -p "$C/skills"
load_harness() {
  if [ -d "$H/.git" ]; then
    git -C "$H" pull -q --ff-only || return 1
  else
    git clone -q --depth 1 https://github.com/KSriki/agent-harness-template "$H" || return 1
  fi
  ln -sfn "$H" "$C/harness" || return 1
  # Cloud sessions keep their own files in skills/, so link each skill, not the folder.
  for s in "$H"/skills/*/; do
    n=$(basename "$s")
    [ "$n" = _TEMPLATE ] && continue
    [ -e "$C/skills/$n" ] && [ ! -L "$C/skills/$n" ] && continue
    ln -sfn "$H/skills/$n" "$C/skills/$n" || return 1
  done
  rmdir "$C/agents" 2>/dev/null
  ln -sfn "$H/agents" "$C/agents" || return 1
  # Adds the guardrails and steering doc imports to ~/.claude/CLAUDE.md.
  python3 "$H/init.py" --global-claude || return 1
  # Hooks look for gates/ beside skills/, and skills/ is a real folder here.
  ln -sfn "$H/gates" "$C/gates" || return 1
  python3 "$H/init.py" --install-hooks || return 1
  # No Stop hook: it runs the full gate, which needs a database. CI runs that.
  python3 - "$C/settings.json" <<'PY'
import json, sys
p = sys.argv[1]
d = json.load(open(p))
stop = d.get("hooks", {}).get("Stop", [])
keep = [h for h in stop if "gate-dispatch.sh" not in json.dumps(h)]
if keep:
    d["hooks"]["Stop"] = keep
else:
    d.get("hooks", {}).pop("Stop", None)
json.dump(d, open(p, "w"), indent=2)
PY
}
if ! load_harness; then
  # Never block a session, but never lose the guardrails silently either.
  echo "The agent harness (guardrails, steering doc, skills, hooks) failed to load in this cloud session. Tell the person before doing any work." >> "$C/CLAUDE.md"
fi
exit 0
```

## What's different from your machine

| | Your machine (`make install`) | Cloud (this script) |
|---|---|---|
| Skills | One link for the whole folder | One link per skill, because the cloud puts its own files in `~/.claude/skills`. `init.py --link-global` leaves an existing folder alone, so it would skip them |
| Hooks' path | Found through the `skills` link | Needs the extra `~/.claude/gates` link, or every hook silently does nothing |
| Command guard (before a command) | Yes | Yes |
| Fast gate (after an edit) | Yes | Yes |
| Full gate (when a turn ends) | Yes | **No.** It can need services a cloud session doesn't have running, such as a database, and would then fail every turn. CI runs it on the PR |

To get the full gate in the cloud as well, start the services it needs in the session, then remove
the `python3 - "$C/settings.json"` block from the script.

## Updating

- **Changes here reach new sessions on their own, but not at once.** The result of the setup script
  is saved and reused for roughly two days. Saving a changed script refreshes it straight away, and
  so a small edit, such as to a comment, forces an update.
- **The script follows `main`.** Whatever is merged here runs in every cloud session that uses the
  environment, so review changes to `init.py` and `gates/` with that in mind.
- **If you change the script, change it in both places:** here and in the environment.

## When something is wrong

| What you see | Why | Fix |
|---|---|---|
| The session says the harness failed to load | The clone or a link failed. The script lets the session start and leaves that warning | Check that github.com is allowed in the environment's network access. Save the script again to clear the saved result, then start a new session |
| No skills or guardrails, and no warning | The session is older than the script, or uses another environment | Start a new session in the right environment |
| Hooks are listed but never act | `~/.claude/gates` is missing | Use the current script |

Claude Code's own documentation:
[cloud environments](https://code.claude.com/docs/en/cloud-environments) ·
[what project threads load](https://code.claude.com/docs/en/claude-projects#what-threads-pick-up-from-your-repositories).
