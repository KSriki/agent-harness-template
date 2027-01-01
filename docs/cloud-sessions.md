# The harness in Claude Code cloud sessions

On your own machine, `harness install` links the harness into `~/.claude`. A cloud session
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

Once per claude.ai account: the script is saved in a **cloud environment** there,
and every cloud session that uses the environment runs it when it starts. You don't
paste it per session or per machine, and `harness install` can't do it for you,
because the setting lives in your account, not on your machine.

1. Copy the script with `harness cloud-setup | pbcopy` (it only prints the script), or
   from the block below. Then at claude.ai/code, on the new-session screen, click the
   environment selector (the first control under the message box; it likely says
   **Default**). Hover your environment's row and click its settings icon. No
   environment yet? **New environment**. Project threads use the environment set in the
   project's settings instead.
2. Open **Setup script**, paste it, and click **Save changes** (or **Add environment**
   for a new one).
3. Start a **new** session. Sessions that are already open don't get it.
4. Check it. Ask the new session: "Without changing anything, tell me whether the guardrails and
   steering doc are loaded, whether you have the `tdd` and `run-tests` skills, and which hooks
   are in `~/.claude/settings.json`."

## The script

```bash
#!/usr/bin/env bash
# Agent harness for Claude Code cloud sessions: paste into the cloud
# environment's setup script (printed by `harness cloud-setup`; guide:
# docs/cloud-sessions.md). Clones the harness, or pulls it in a cached
# container, then runs `harness install --cloud`. Needs git and python3.
REPO_URL="${HARNESS_REPO:-https://github.com/KSriki/agent-harness-template.git}"
DEST="$HOME/agent-harness"
export GIT_TERMINAL_PROMPT=0
load_harness() {
  if [ -d "$DEST/.git" ]; then
    git -C "$DEST" pull --quiet --ff-only || return 1
  else
    git clone --quiet --depth 1 "$REPO_URL" "$DEST" || return 1
  fi
  "$DEST/harness" install --cloud
}
if ! load_harness; then
  # Never block a session, but never lose the guardrails silently either.
  mkdir -p "$HOME/.claude"
  echo "The agent harness (guardrails, steering doc, skills, hooks) failed to load in this cloud session. Tell the person before doing any work." >> "$HOME/.claude/CLAUDE.md"
fi
exit 0
```

All the cloud-specific work is in `harness install --cloud`, the same installer your
machine uses, so it's covered by the harness's tests
(`gates/tests/test_harness_cli.py`). The script only fetches the harness and reports
a failure.

## What's different from your machine

| | Your machine (`harness install`) | Cloud (`harness install --cloud`) |
|---|---|---|
| Skills | One link for the whole folder | One link per skill, because the cloud puts its own files in `~/.claude/skills`. A link for the whole folder would be skipped there |
| Hooks' path | Found through the `skills` link | An extra `~/.claude/gates` link, or every hook silently does nothing |
| Command guard (before a command) | Yes | Yes |
| Fast gate (after an edit) | Yes | Yes |
| Full gate (when a turn ends) | Yes | **No.** It can need services a cloud session doesn't have running, such as a database, and would then fail every turn. CI runs it on the PR. A Stop gate hook from an earlier install is removed |

To get the full gate in the cloud as well, start the services it needs in the session, then
use `harness install --env=claude` in the script instead of `--cloud`, and add the
`~/.claude/gates` link yourself.

## Updating

- **Changes here reach new sessions on their own, but not at once.** The result of the setup script
  is saved and reused for roughly two days. Saving a changed script refreshes it straight away, and
  so a small edit, such as to a comment, forces an update.
- **The script follows `main`.** Whatever is merged here runs in every cloud session that uses the
  environment, so review changes to `harness`, `installer/` and `gates/` with that in mind.
- **The script itself rarely changes:** what it installs comes from `main`. If it does change
  (the CHANGELOG will say so), paste the new one from `harness cloud-setup` into the environment,
  or ask a cloud session that uses the environment to update its setup script (it shows the
  edit on a card; accepting saves it). `/remote-env` in the CLI only picks the default
  environment; it can't edit one.

## When something is wrong

| What you see | Why | Fix |
|---|---|---|
| The session says the harness failed to load | The clone or a link failed. The script lets the session start and leaves that warning | Check that github.com is allowed in the environment's network access. Save the script again to clear the saved result, then start a new session |
| No skills or guardrails, and no warning | The session is older than the script, or uses another environment | Start a new session in the right environment |
| Hooks are listed but never act | `~/.claude/gates` is missing | Use the current script (`harness cloud-setup`) |

Claude Code's own documentation:
[cloud environments](https://code.claude.com/docs/en/cloud-environments) ·
[what project threads load](https://code.claude.com/docs/en/claude-projects#what-threads-pick-up-from-your-repositories).
