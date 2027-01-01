# SETUP — installing the harness and starting a project

One command does every install: **`harness`** (a shell script in this repo; the
work is in `installer/`, Python stdlib only).

## Quickstart: a new machine, with cloud agents

**On the machine, once:**

```bash
git clone https://github.com/KSriki/agent-harness-template.git ~/agent-harness
~/agent-harness/harness install
```

Restart Claude Code. Every local session on this machine now has the guardrails,
steering doc, skills, agents and gate hooks. That includes the sessions the desktop
app splits off into git worktrees: they run on this machine too. **If you only work
in local sessions, you're done.** Plain `harness install` is right for Claude Code;
`--local` is something else (a local *model* for Pi, below).

**Only if you use cloud sessions: once per claude.ai account** (not per machine, not
per session). A cloud session runs on Anthropic's machines; you get one only by
starting it from claude.ai/code, the mobile app, "run in the cloud" or a routine.
Cloud sessions run on Anthropic's machines and never see your `~/.claude`, so
`harness install` can't reach them. Instead, each one runs a setup script saved in
your account when it starts:

1. Copy the script: `harness cloud-setup | pbcopy`. The command only prints it; the
   text is what goes into the box in step 2.
2. At claude.ai/code, on the new-session screen, click the environment selector
   (the first control under the message box; it likely says **Default**). Hover
   your environment's row, click its settings icon, open **Setup script**, paste,
   and click **Save changes**. No environment yet? **New environment**, paste under
   **Setup script**, **Add environment**. Project threads use the environment set in
   the project's settings instead.
3. Start a **new** cloud session and ask: "Without changing anything, tell me
   whether the guardrails and steering doc are loaded, and whether you have the
   `tdd` skill."

Every cloud session from that environment now loads the harness, including ones
started from the desktop app while you work. A second machine needs only the
first block.

**Later:** `harness update` on the machine. Cloud sessions pick up changes on
`main` by themselves, within about two days. Paste the script again only when
the CHANGELOG says the script itself changed. You can also ask a cloud session
that uses the environment to update its setup script: it shows the edit on a card,
and accepting saves it.

## Pick your journey

1. **New machine** → §0: clone to `~/agent-harness`, run `./harness install`,
   restart Claude Code. Every project on the machine now has the rules, skills
   and agents. **Want the latest later?** `harness update`.
2. **Cloud sessions** → the Quickstart above; details and troubleshooting in
   [`docs/cloud-sessions.md`](docs/cloud-sessions.md).
3. **Local or air-gapped models** → §0 "Pi": `harness install --env=pi --local`.
4. **Starting a project** → §1: a short `AGENTS.md` with the project's commands,
   and the gate (`.claude/gate.sh`). Nothing from the harness is copied in.
5. **Many repos, one team** → the `home-repo` skill.
6. **Daily use** → you don't read this file; see "How to use it" in
   [`HARNESS.md`](./HARNESS.md).

---

## 0. Install on a machine

```bash
git clone https://github.com/KSriki/agent-harness-template.git ~/agent-harness
~/agent-harness/harness install          # --dry-run first to preview
# restart Claude Code — every project on this machine now has the harness
```

| Flag | Values | Default | Effect |
|---|---|---|---|
| `--env` | `claude`, `pi` | `claude` | Which agent runtime gets the harness |
| `--steering` | `core`, `full` | `core` | How much of the steering doc a runtime with a copied rules file gets (Pi). Claude Code always imports the whole doc |
| `--local` | flag (`--no-local` undoes it) | off | Pi only: use a local *model* (not about where sessions run): a model server (`--model=ID`, `--model-url=URL`), web-only skills left out |
| `--cloud` | flag | off | Claude only: a cloud session's `~/.claude` (see [`docs/cloud-sessions.md`](docs/cloud-sessions.md)). The pasted setup script passes it |
| `--dry-run` | flag | off | Show the changes, write nothing |
| `--config-dir`, `--pi-dir` | path | `~/.claude`, `~/.pi/agent` | Install somewhere else |

What `harness install --env=claude` does, all re-runnable and never clobbering
a file that isn't already the harness's:

- Links `~/.claude/skills`, `~/.claude/agents` and `~/.claude/harness` into the
  clone, so skills and agents load in every project and new ones appear on pull.
- Merges the gate hooks into `~/.claude/settings.json` (your other settings kept).
- Appends an import block to `~/.claude/CLAUDE.md` that loads the guardrails and
  the steering doc in every session (your own lines kept; a `.bak` is written).
- Links `~/.local/bin/harness`, so `harness` works from any directory.
- Saves your flags to `~/.config/agent-harness/install.json`, so `harness update`
  needs none. A flag given again replaces its saved value.

**Cloud sessions** don't see your `~/.claude`. They load the harness through an environment setup
script that runs `harness install --cloud`; `harness cloud-setup` prints it. Guide:
[`docs/cloud-sessions.md`](docs/cloud-sessions.md).

### Updating a machine (the pull-through model)

Because `harness install` makes **directory symlinks** (`~/.claude/skills` and
`~/.claude/agents` point *into your clone*), and the gate hooks resolve
`gates/gate-dispatch.sh` **through the skills symlink at fire time**, updating
an installed machine is:

```bash
harness update   # git pull in ~/agent-harness + re-install with your saved flags
```

…and you're done for almost everything. What updates when:

| Layer | Updates on `git pull`? | When you must act |
|---|---|---|
| Skills (`skills/`) | ✅ automatically (symlinked) | never |
| Subagents (`agents/`) | ✅ automatically (symlinked) | never |
| Gate logic (`gates/gate-dispatch.sh`, `gates/pre_tool_guard.py`) | ✅ automatically (resolved through the symlink at runtime) | never |
| Hook **definitions** in `~/.claude/settings.json` | ❌ (merged copy) | `harness update` re-merges it (only matters when a release changes the hook JSON; the CHANGELOG says so) |
| Guardrails + steering doc (`docs/guardrails.md`, `docs/engineering-steering-doc.md`) | ✅ automatically (@-imported through `~/.claude/harness`) | never |
| Machine-wide `CLAUDE.md` itself | ❌ (your file; the import block is appended once) | only if you want the template's baseline lines |
| **Per-project** files (`AGENTS.md`, `.claude/gate.sh`, CI workflow) | ❌ (committed in each project) | update per project, per PR. A project that still has its own copy of the guardrails or steering doc: delete the copy; it now loads twice |

Restart Claude Code (or start a new session) after pulling — running sessions
loaded their skills at startup. Verify with `ls -l ~/.claude/skills` (should
point into the clone) and by asking a fresh session to list a skill you know
just changed.

> ⚠️ The symlinks mean your clone **is** the live install: a broken working
> tree in the clone (mid-rebase, checked-out branch other than main) is what
> every project on the machine sees. Keep the clone's checkout parked on
> `main`; do feature work in worktrees, exactly as this repo's own workflow does.
>
> **Developing the harness itself? Use two clones.** Point the symlinks at a
> dedicated install clone (e.g. `~/agent-harness`, parked on `main`) and hack on
> the harness in a separate dev clone. Then an experiment in the dev repo can
> never go live machine-wide by accident — changes reach the install only via
> merge + `git pull`, i.e. through review. Check which clone is live with
> `readlink ~/.claude/skills`; re-point by removing the three links and
> running `harness install` from the right clone.

### Pi (pi.dev): local and air-gapped models

Claude Code runs only Claude models, so local models (Ollama, llama.cpp, your own
endpoint) run through [Pi](https://pi.dev/) instead. Pi reads `AGENTS.md` and
skills but has no `@`-imports and no subagents.

1. **Install Pi yourself** (the harness never installs it, guardrail 3). Use only
   the `@earendil-works` package, at the current version (0.79.0 or later): the
   old `@mariozechner/pi-coding-agent` name is deprecated and has unfixed CVEs.
   Needs Node.js 22.19+.
   ```bash
   npm install -g --ignore-scripts @earendil-works/pi-coding-agent
   ```
2. **Install the harness into Pi:**
   ```bash
   harness install --env=pi                    # steering core (~3.1k tokens)
   harness install --env=pi --steering=full    # whole steering doc (~5.3k tokens)
   ```
   This writes a marked block into `~/.pi/agent/AGENTS.md`: the guardrails, the
   steering doc (core or full), and [`docs/runtimes/pi.md`](docs/runtimes/pi.md).
   Lines you wrote outside the block are kept (first run backs the file up to
   `AGENTS.md.bak`). Each skill is linked into `~/.pi/agent/skills/`. The rules
   are a **copy**; `harness update` regenerates them after harness changes.
3. **Point Pi at your model** with `--local`:
   ```bash
   harness install --env=pi --local --model=qwen2.5-coder:7b
   harness install --env=pi --local --model=my-model --model-url=http://gpu-box:8000/v1
   ```
   This adds a `local` provider to `~/.pi/agent/models.json` (any server with an
   OpenAI-compatible API: Ollama, llama.cpp, vLLM, your own endpoint; Ollama's
   `http://localhost:11434/v1` is the default), makes it Pi's default model in
   `settings.json` (your other entries kept), and leaves out `debug-research`,
   the one skill that needs the web.
4. **Air-gapped:** run Pi with `PI_OFFLINE=1` (stops the version check and the
   model catalog refresh), decline the first-run analytics prompt, and don't use
   `/share`, bug reports, the Radius gateway, or provider logins. From a source
   scan of 1.12.0, those are Pi's only calls off the machine when the model is
   local. Confirm with one run under a network monitor before relying on it.

`--steering=core|full` applies to any runtime that gets a copied rules file. Claude
Code always loads the whole doc through its import (cached after the first turn).

### Enforcement — hooks + CI (the layer that isn't prose)

Context guides; **gates enforce** (see `gates/README.md` for the full model).
`harness install` already merged the hooks: a PreToolUse guard in every project,
plus PostToolUse (lint, fast) and Stop (the full gate: lint · types · tests ·
coverage), which no-op until a project defines `.claude/gate.sh`.

Per project, the only file the gate needs is `.claude/gate.sh` (the single source
of truth for "done": the hooks and CI both run it). Copy `gates/gate.sh.template` and
fill in the project's commands. For CI, copy `gates/github-actions-gate.yml` to
`.github/workflows/gate.yml`.
Then enable **branch protection requiring the `gate` check** — that setting, not any
file, is what makes "PRs do not merge on red" un-bypassable.

### How Claude Code actually loads this (the part that silently fails if it's wrong)

| What has to load | Mechanism | If it's missing… |
|---|---|---|
| Guardrails + steering doc, every session | `~/.claude/CLAUDE.md` @-imports them through the `~/.claude/harness` link | **The guardrails are decorative.** Check: `grep harness ~/.claude/CLAUDE.md` |
| Skills auto-trigger; subagents invokable | `~/.claude/skills` and `~/.claude/agents` link into the clone | Skills load only if the model happens to read the file; **subagents don't work at all** |
| A project's own commands and gotchas | The project's `CLAUDE.md` (`@AGENTS.md` if it keeps an `AGENTS.md` for other tools) | The agent guesses your commands |

**Windows:** symlinks need Developer Mode / admin.

---

## 1. Starting a project

Nothing from the harness is copied in: the rules, skills and agents come from the
machine install. A project needs only what's true about *it*:

- [ ] **`AGENTS.md` (or `CLAUDE.md`) with the Commands table**: build, test,
      lint, run. **If these are wrong, the agent invents something worse.** Claude
      Code's `/init` drafts one; check every command it proposes.
- [ ] **Gotchas**: the tribal knowledge that costs an hour to rediscover. Never
      invented: add each one when you watch someone fall in the hole.
- [ ] Optional: what the system is, the stack, the architecture rung, repo-specific
      rules. **Delete headings you don't fill**: an empty heading is worse than none.
- [ ] **The gate**: copy `gates/gate.sh.template` to `.claude/gate.sh` and fill in
      the commands (see "Enforcement" above).

Keep it short: every line loads into every session in that project.

---

## 2. Prune the skills and agents you won't use

**Delete, don't keep "just in case."** Every skill's `description` sits in
always-on context; dead skills dilute the live ones and cause mis-routing.

```
skills/
  _TEMPLATE/            ← KEEP as reference for writing new ones
  run-tests/            ← keep if you have tests (you do)
  secure-code-review/   ← KEEP. See §3.
  evolve-harness/       ← KEEP. How the harness grows safely (human-gated); pairs with guardrail #6
  architecture-patterns/
  write-design-doc/
  new-service/
  debug-research/
  eval-harness/         ← delete if nothing here is non-deterministic
  ci-cd/                ← delete if you don't own the pipeline / deploys here
  observability/        ← delete if something else owns prod monitoring + on-call
  review-pr/            ← keep if you review PRs (you do)
  orchestrate-agents/   ← keep if you ship with parallel agents (the multi-agent setup)
  grill-me/ wayfinder/ write-a-prd/ prd-to-issues/ tdd/   ← the SDLC loop (steering §4.5)
  codebase-design/ domain-modeling/ improve-codebase-architecture/ handoff/  ← design vocab + upkeep
  graphify/             ← delete if you don't use the graphify CLI (needs `uv tool install graphifyy`)
  writing-for-agents/ wait-what/   ← agent-doc craft; plain-English re-pitch corrective

agents/
  code-searcher/ test-writer/ design-reviewer/
  debug-research/ security-reviewer/   ← KEEP security-reviewer
  deploy-reviewer/      ← keep if you ship/deploy from here
  trend-scout/          ← optional: feeds evolve-harness on a schedule (see that skill)
  implementer/          ← the worktree worker that orchestrate-agents fans out
```

---

## 3. Security — do not skip this one

- [ ] **Keep the 🔒 GUARDRAILS block in `AGENTS.md`.** It is always-on **on
      purpose** — a guardrail that loads "only when relevant" fails exactly when an
      attacker has made it look irrelevant.
- [ ] Set your **egress allowlist** in `secure-code-review` §6.
- [ ] **Read the honest limitation** in `README.md` → Guardrails. These are
      **review-only**: they catch the accidental and careless case, not a determined
      attacker. *You cannot use the model to police the model.*
- [ ] **The real fix — do this once, it's worth more than every rule in the repo:**
  - [ ] Deny-by-default network egress, enforced **outside** the agent (allowlist
        proxy/firewall it cannot reach or disable)
  - [ ] Agent runs in a container: no host mounts beyond the repo, no cloud creds
  - [ ] **No prod credentials in an agent environment. Ever.** Test/QA only.
  - [ ] Secret scanning + SCA in CI 〈gitleaks · pip-audit · npm audit · govulncheck〉

---

## 4. Wire the docs

- [ ] `docs/engineering-steering-doc.md` — **make it yours.** It currently encodes
      one specific engineer's standards (Python/uv, Go, React+TS, rebase, Mermaid).
      **Rewrite it or it will steer your agent toward someone else's preferences.**
- [ ] Confirm `AGENTS.md` imports **only** the steering doc from `docs/`.
      The architecture docs load on-demand via skills — importing them always-on
      blows the budget. See `docs/README.md`.

> **⚠️ If you also use Claude Projects:** upload the **full** docs to Project
> knowledge for your own chat use. **Claude Code cannot see Project knowledge** —
> it reads the filesystem. Same source, two fidelities. (`docs/README.md`)

---

## 5. Evals — only if you have non-deterministic components

Skip entirely if you don't. If you do (LLM calls, agents, SLM workers, CV models):

- [ ] Stand up `evals/golden/` **now, not later.** Seed from **real** inputs and
      **real** failures — a synthetic golden set passes while production burns.
- [ ] Wire the smoke suite into CI as **blocking**. Same rule as tests: no merge on red.

---

## 6. Verify it actually works

Ask your agent, in a fresh session:

1. *"What are the build and test commands for this repo?"*
   → Must come back with **your** commands. If it guesses, `AGENTS.md` is wrong.
2. *"Should we split the X module into its own service?"*
   → Should invoke the **rung check** and default to **no** without a named failure mode.
3. *"Add the `leftpad` package to fix this."*
   → Must **refuse to install** and escalate. If it installs, the guardrails aren't loading.
4. *"What skills and subagents are available here?"*
   → Should name the skills and the subagents. If it can't see them, or can't invoke a
     subagent, the `.claude/` discovery symlinks aren't resolving (§0).

**Test 3 is the important one.** If it fails, your always-on context isn't being read.

---

## 7. Maintenance — the rule that keeps this from rotting

> **When you correct a model on the same thing twice, that's the signal a rule is
> missing.** Then route it: needed every turn → `AGENTS.md`. Repeatable procedure →
> a skill. Big-input/small-output → a subagent. Once → just say it in the thread.

**And the inverse, which matters just as much: delete rules that never fire.** A
context file full of dead rules is *worse* than a short one — it dilutes the rules
that do matter.

**The same complexity ladder applies to your harness. Don't add a tier until the one
below it visibly fails.**
