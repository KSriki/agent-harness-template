---
name: home-repo
description: >
  Use to set up or operate from a HOME REPO — one repo that holds the team's
  shared skills, steering files, settings, and docs, and points at every other
  repo — so agents run from one place and reach the rest. Triggers on "home
  repo", "one repo that points at my other repos", "work across several repos
  from one session", "where should shared skills live across our repos", "stop
  reinstalling the skills in every repo", "set up a home repo". Covers the
  pointer convention in AGENTS.md (clone-if-missing, worktrees), what moves in
  vs stays per repo, progressive disclosure past ~20 repos, and the human-gated
  setup interview.
  Do NOT use for a single repo (the global harness already covers it),
  for the per-machine install (`SETUP.md` §0, `harness install`),
  for monorepo-vs-polyrepo as an architecture decision (`architecture-patterns`),
  or for running parallel agents inside one repo (`orchestrate-agents`).
---

# The home repo: one place to run the agent from, pointers to everywhere else

> Adapted from Matt Pocock's **Home Repo pattern** (aihero.dev,
> "The Home Repo Pattern" + video *The effortless multi-repo agent setup*,
> 2026) — the same author whose skills `grill-me`, `handoff`, and
> `writing-for-agents` are adapted from. Reimplemented in this repo's style;
> his setup prompt reshaped into the `grill-me` round format.

## When to use this

Your org has many repos (a storefront, a payments API, an admin dashboard, 20
more) and you keep asking *where do the skills, the steering files, the tooling
live so every session has them?* The three usual answers each fail on a named
axis:

| Where shared material lives | Fails because |
|---|---|
| Copied into every repo | 30 copies drift; "update the skill" is 30 PRs |
| The user's `~/.claude` | invisible, falls behind, and it's the *personal* layer — how **I** work, not how the **team** works |
| **A home repo** | — one clone, versioned, reviewed by PR, and the agent **runs from it** |

**Not this skill if:** one repo → the global harness covers it; nothing to set up. You want the machine-wide
toolkit → `SETUP.md` §0. You're deciding whether to collapse everything into a
monorepo → `architecture-patterns` (and do that if you can — a home repo is the
answer when you can't, usually for public/private or political reasons).

## How it stacks with this harness

Two layers, deliberately:

- **Per machine** (`harness install`): the *personal* toolkit —
  this harness's skills + agents reach every project through `~/.claude`.
- **Per team** (the home repo): the *shared* layer. Copy the harness's `skills/`
  and `agents/` into the home's `.claude/` once — the agent layer is **committed** into the home
  repo, so a teammate gets it with `git clone`, and updates arrive with
  `git pull`. Org-private skills (the ones you'd never publish) live **only**
  in the home repo's `.claude/skills/`. `.claude/settings.json` there is the
  team's versioned agent config.

## What goes where

| Home repo | Each child repo keeps |
|---|---|
| Shared skills + subagents (`.claude/skills`, `.claude/agents`) | its own `AGENTS.md`/`CLAUDE.md`: build, test, lint commands; its gotchas |
| `AGENTS.md` with the **pointers** (below) | its design docs, its glossary |
| Steering doc, coding standards, cross-repo glossary, ADRs that span repos | its `.claude/gate.sh` + CI — the gate stays with the code it gates |
| `.claude/settings.json` (team hooks, permissions) | its secrets (`.env`) — **never** move secrets into the home |
| Tooling that talks to the business (CLIs, a wiki, reports) | |

## The pointer convention (in the home repo's `AGENTS.md`)

```markdown
## Other repos
- Storefront (Next.js shop): `~/repos/acme/storefront` — clone `git@github.com:acme/storefront.git` if missing.
- Payments API (Go, PCI scope): `~/repos/acme/payments-api` — clone `git@github.com:acme/payments-api.git` if missing. Read its AGENTS.md before touching it.
```

Operating rules for an agent running in the home repo:

1. **Resolve the pointer**: path exists → use it; missing → `git clone` the
   named remote to the named path (the human listed it; no other remote, ever).
2. **Parallel sessions → worktrees, not clones**: `git worktree add` inside
   that repo; clean them up when the branch merges.
3. **Changes land in the child**: branch + PR in *that* repo, gated by *that*
   repo's gate. The home repo gets a commit only when home-repo files changed.
4. **Read the child's `AGENTS.md` first** — its commands and gotchas outrank
   anything the home repo says about it.
5. **Past ~20 repos → progressive disclosure**: `AGENTS.md` lists areas
   (`repos/frontend.md`, `repos/backend.md`, `repos/internal.md`); each area
   file lists its repos. The agent finds the right one by plain file-system
   navigation.

## Setting one up (human-gated — read-only until step 3 is approved)

**Hard stops:** secrets stay where they are (`.env` and friends are never read
or moved); no dependency is installed (guardrail 3); nothing is written before
the plan is approved (step 3). Facts are looked up, never asked (`grill-me`
discipline); decisions go to the human in rounds with a recommended answer.

### 1. Inventory the repos (facts, then Round 1)

```bash
find ~ -maxdepth 4 -type d -name .git \
  -not -path '*/node_modules/*' -not -path '*/.worktrees/*' 2>/dev/null \
  | sed 's#/\.git$##'
# per repo: remote, visibility, last commit
git -C <path> remote get-url origin; gh repo view --json visibility -q .visibility 2>/dev/null; git -C <path> log -1 --format=%cs
```

Round 1 (one message, numbered, each with ➡️ a recommendation):
❓ which repos the home points at (➡️ those with commits in the last 90 days)
· ❓ where the home lives (➡️ a new private repo beside the others) · ❓ personal
or shared with a team (➡️ team if ≥2 people run agents here) · ❓ which file
the harness loads at session start (➡️ `AGENTS.md` + one-line `CLAUDE.md`
import, per this harness).
**Done when** every repo found is marked in or out and the three decisions are recorded.

### 2. Inventory the shared material (facts, then Round 2)

Across the in-scope repos: `.claude/skills/`, `skills/`, `.claude/agents/`,
`AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`, steering/standards docs.
Classify each item: **shared** (same content ≥2 repos) · **duplicate** (shared,
but drifted copies — show the diff) · **repo-specific** (stays) ·
**from-harness** (comes from the harness copy in step 4; don't copy it item by item).
Round 2: ❓ per shared/duplicate item, move or keep (➡️ move shared; for
duplicates, move the newest and list what the older copies lose).
**Done when** every item has a class and a ruling.

### 3. The plan (hard stop — human approves)

Present one table — *item · current location · destination* — and a preview of
the home repo's `AGENTS.md` (the pointer block above, filled in). Iterate on
the table until the human says go. **Nothing is written before this.**

### 4. Apply

```bash
gh repo create <org>/home --private --clone && cd home
mkdir -p .claude && cp -R <harness-clone>/skills <harness-clone>/agents .claude/   # the shared layer, committed
# move shared items in; write AGENTS.md pointers; commit .claude/settings.json
# in each child: a branch that deletes its now-duplicate copies → one PR each
```

### 5. Verify (not "it ran" — it works)

Start a **new** session in the home repo and ask it to (a) list the skills it
has, (b) open one child repo via its pointer and run that repo's test command.
Both succeed → done. (a) fails → `.claude/` wiring; (b) fails → the pointer's
path or remote.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Teammate's session lacks a skill you have | it's in your `~/.claude`, not the home repo | move it into the home's `.claude/skills/` by PR |
| Two sessions clobber each other in a child repo | second clone / same checkout | worktrees, one per session |
| Agent edits a child without its commands | skipped the child's `AGENTS.md` | rule 4 — read it first |
| `AGENTS.md` is a 60-line list of repos | past the disclosure threshold | group into `repos/<area>.md` |
| A `.env` showed up in the move plan | inventory crossed into secrets | hard stop — secrets never move; remove from the plan |

## Definition of done

- [ ] Every repo inventoried and ruled in/out; every shared item classified and ruled
- [ ] Plan table + `AGENTS.md` preview **approved by the human before any write**
- [ ] Harness layer copied into the home's `.claude/` (committed), private skills only there
- [ ] Pointers follow the convention; parallel use documented as worktrees
- [ ] Child repos deduplicated by **PR**, not by direct push
- [ ] Verified from a **fresh session**: skills listed, one child reached and its tests run
