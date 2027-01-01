# SETUP — instantiating this into a real repo

**Three journeys, pick yours:**

1. **New machine** → §0 "global toolkit": clone to `~/agent-harness`, then
   `make install` + restart. Done — every project sees the suite.
   **Already installed and want the latest?** → `make update` in the clone
   (`git pull`, then a re-run of the idempotent install).
2. **New / existing project** → §0 install paths, then §1 wizard (`python3 init.py`) or
   `bash install.sh <project>` → fill Commands → §3
   security → §6 verify it actually loads.
3. **Many repos, one team** → the `home-repo` skill: one repo that holds the
   shared skills + settings (via `install.sh`) and points at the rest; agents
   run from it. Stacks on §0's per-machine link, doesn't replace it.
4. **Daily use** → you don't read this file; see "How to use it" in
   [`HARNESS.md`](./HARNESS.md) — say what you want, the routing does the rest.

Work top to bottom for journey 2. Should take ~20 minutes. **Steps 1–3 are the
ones that matter; the rest is optional polish.**

---

## 0. Getting it into a project (you don't "fork" it)

You own this repo, so a GitHub fork-to-your-own-account won't work — and you don't
need one.

- **Plug-and-play (recommended — from a local clone of this harness):**
  `bash install.sh /path/to/your-project` — copies the whole agent layer in, wires
  `.claude/` for native discovery, appends the one `.gitignore` line, and **will not
  clobber an `AGENTS.md`/`CLAUDE.md` you've already filled** (`--force` to overwrite).
  It deliberately does **not** fill your project context — that's `init.py` / the SDLC
  skills. Works for a brand-new folder or an existing codebase. (macOS/Linux.)
- **New project:** mark this repo as a **Template repository** (*Settings → General →
  ✅ Template repository*), then click **"Use this template" → Create a new repository**
  for each project. One click, clean history — better than a downloaded zip (a zip is
  a snapshot with no git history).
- **Existing codebase (add the harness to code you already have):** copy the agent
  layer in — `npx degit KSriki/agent-harness-template tmp`, then copy
  `AGENTS.md CLAUDE.md docs/ skills/ agents/ init.py evals/` across (or the `cp -r` in §1).

Then open the project in Claude Code and run `python3 init.py` (§1).

### Or: your skills in EVERY project on a machine (global toolkit)

The options above put the harness *in a repo*. If instead you want your skills +
subagents available in **every** project — your personal toolkit, reproducible on a
new machine — symlink them into your global Claude config **once per machine**:

```bash
git clone <your-harness-repo> ~/agent-harness    # once per machine
cd ~/agent-harness && python3 init.py --link-global
```

- Symlinks `skills/` + `agents/` → `~/.claude/`; live in every project after you
  restart Claude Code. New skills you add to the repo appear automatically (linked,
  not copied). Override the location with `--config-dir <path>` or `$CLAUDE_CONFIG_DIR`.
- Re-runnable and safe: it won't clobber an existing real `~/.claude/skills` dir.
- **Add `--global-claude` and the guardrails + steering doc load everywhere too.** It
  links `~/.claude/harness` → this clone and appends an @-import block to
  `~/.claude/CLAUDE.md` (your own lines are kept; a `.bak` is written). Projects carry
  no copy of either file.
- Per-project context is optional. If a project wants it, run `bash install.sh <project>`
  or `python3 init.py` from the clone. Nothing in the harness requires a per-project config
  doc.

**Cloud sessions** don't see your `~/.claude`. They load the harness through an environment setup
script instead: `docs/cloud-sessions.md`.

### Updating a machine (the pull-through model)

Because `--link-global` makes **directory symlinks** (`~/.claude/skills` and
`~/.claude/agents` point *into your clone*), and the gate hooks resolve
`gates/gate-dispatch.sh` **through the skills symlink at fire time**, updating
an installed machine is:

```bash
cd ~/agent-harness && git checkout main && make update   # git pull + idempotent re-install
```

…and you're done for almost everything. What updates when:

| Layer | Updates on `git pull`? | When you must act |
|---|---|---|
| Skills (`skills/`) | ✅ automatically (symlinked) | never |
| Subagents (`agents/`) | ✅ automatically (symlinked) | never |
| Gate logic (`gates/gate-dispatch.sh`, `gates/pre_tool_guard.py`) | ✅ automatically (resolved through the symlink at runtime) | never |
| Hook **definitions** in `~/.claude/settings.json` | ❌ (merged copy) | re-run `python3 init.py --install-hooks` only when a release changes the hook JSON itself (the CHANGELOG will say so) |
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
> `readlink ~/.claude/skills`; re-point by removing the two symlinks and
> re-running `python3 init.py --link-global` from the right clone.

### Enforcement — hooks + CI (the layer that isn't prose)

Context guides; **gates enforce** (see `gates/README.md` for the full model):

```bash
python3 init.py --install-hooks     # once per machine: PreToolUse guard (every project) +
                                    # PostToolUse (lint, fast) + Stop (full gate:
                                    # lint·types·tests·coverage) — the gate hooks no-op
                                    # until a project defines .claude/gate.sh
python3 init.py --global-claude     # guardrails + steering imports in ~/.claude/CLAUDE.md (needs --link-global)
```

Per project, the only file the gate needs is `.claude/gate.sh` (the single source
of truth for "done": the hooks and CI both run it). Copy `gates/gate.sh.template` and
fill in the project's commands. For CI, copy `gates/github-actions-gate.yml` to
`.github/workflows/gate.yml`.
Then enable **branch protection requiring the `gate` check** — that setting, not any
file, is what makes "PRs do not merge on red" un-bypassable.

### How Claude Code actually loads this (the part that silently fails if it's wrong)

Claude Code auto-loads **only `CLAUDE.md`** at the repo root, and it natively
discovers skills/subagents **only under `.claude/`**. This template wires both — but
know the mechanism, because a broken wire fails *silently*:

| What has to load | Mechanism (already wired) | If it's missing… |
|---|---|---|
| `AGENTS.md` — commands, layout, **guardrails**, steering doc — into every-turn context | `CLAUDE.md` is `@AGENTS.md` (an **@import**, not a link; imports chain up to 4 hops, so the steering doc comes too) | **Nothing loads. The guardrails are decorative.** The #1 silent failure. |
| Skills auto-trigger; subagents are invokable | `.claude/skills` + `.claude/agents` are **symlinks** into the top-level `skills/`/`agents/` dirs | Skills load only if the model happens to Read the file; **subagents don't work at all** |

The canonical files stay at the **top level** (portable to Cursor/Copilot, which read
`AGENTS.md` directly). The `.claude/` symlinks are what let Claude Code's *native*
discovery see them. `init.py` (re)creates the symlinks; they're committed, survive
`cp -R` and "Use this template", and resolve on macOS/Linux.

> `_TEMPLATE` will appear as a discoverable skill — harmless (its description is
> obviously meta); delete it in a fork if you'd rather it didn't show up.
>
> **Windows:** symlinks need Developer Mode / admin. If they don't resolve, enable
> that, or replace `.claude/skills` and `.claude/agents` with real copies of the dirs.

---

## 1. Copy in, then run the wizard

```bash
# from your new repo root
cp -r /path/to/this-template/. .

python3 init.py            # interactive: detects your stack, fills AGENTS.md
python3 init.py --dry-run  # preview, writes nothing
```

`init.py` sniffs `pyproject.toml` / `package.json` / `go.mod` / `docker-compose.yml`,
**proposes** the commands, and you accept with Enter or override. It backs up to
`AGENTS.md.bak` and refuses to clobber an already-filled file without `--force`.

> **It will NOT invent your Gotchas or Repo-specific rules.** Those are the
> highest-value sections in `AGENTS.md` precisely because they're **true** — a
> wizard that fabricates plausible-sounding gotchas makes the file actively
> harmful. They're left as marked TODOs. **Fill them in as you learn them.**

Anything left over: **`grep -rn '〈' .` finds every remaining slot.**

**Do these two first — they carry most of the value:**

- [ ] **`AGENTS.md` → Commands table.** The build/test/lint/run commands for
      *this* repo. **If these are wrong, the agent invents something worse.**
      This is the single highest-leverage thing in the repo.
- [ ] **`AGENTS.md` → Gotchas.** The tribal knowledge that costs an agent (or a new
      hire) an hour to rediscover. Add to this every time you watch one fall in a hole.

Then:

- [ ] `AGENTS.md` → What this is · Stack · Architecture rung · Layout · Repo-specific rules
- [ ] **Delete sections that don't apply.** An empty heading is *worse* than no
      heading — the model will try to honor it.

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
