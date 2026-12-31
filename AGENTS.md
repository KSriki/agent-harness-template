# AGENTS.md

<!--
  SOURCE OF TRUTH for agent context in this repo. Portable across Claude Code,
  Cursor, Copilot, etc. If a tool needs its own file (CLAUDE.md, .cursorrules),
  make it a ONE-LINE POINTER to this file. Never fork the content.

  ── THE ONE RULE FOR EDITING THIS FILE ───────────────────────────────────────
  This file is loaded on EVERY turn. Every line is paid for, every time.
  Therefore:  needed EVERY turn → belongs here.
              needed SOMETIMES  → belongs in skills/<name>/SKILL.md.
  If this file grows past ~1 screen, you have put procedure in it. Move it out.
  ─────────────────────────────────────────────────────────────────────────────

  Fill every 〈slot〉. Delete sections that don't apply — an empty heading is
  worse than no heading, because the model will try to honor it.
-->

## What this is

〈One or two sentences. What the system does and who uses it.
 e.g. "Ingest pipeline + CV inference tier for document scans. Internal API,
 consumed by the review UI and the batch reprocessor."〉

**Stack:** 〈Python 3.12 / uv · Go 1.23 · React+TS · Postgres · Redis · S3 · Docker〉
**Architecture rung:** 〈modular monolith | 3 services | …〉 — see `docs/design/`.

## Standing instructions

**The guardrails and the steering doc load machine-wide, not from this file.**
`~/.claude/CLAUDE.md` @-imports `docs/guardrails.md` and
`docs/engineering-steering-doc.md` from the install clone through the
`~/.claude/harness` link (`python3 init.py --link-global --global-claude`), so every
project on the machine gets the same, current copy and no project carries its own.
If your tool doesn't load `~/.claude/CLAUDE.md` (Cursor, Codex, …), read those two
files before your first change.

<!--
  TIERING — this is deliberate, do not "helpfully" import the others:

    ALWAYS-ON (machine-wide, via ~/.claude/CLAUDE.md):
      docs/guardrails.md                 the six guardrails. Never conditional.
      docs/engineering-steering-doc.md   HOW I WORK. Applies every turn.

    ON-DEMAND (do NOT import — they load via skills when relevant):
      docs/architecture-patterns.md      Agent-sized pattern reference
                                         → via `architecture-patterns` skill
      docs/design-doc-template.md        → via `write-design-doc` skill
      The FULL patterns KB (~1,800 lines) → opened at a cited § only when the
                                         decision is expensive/irreversible

  Importing the architecture docs would blow the context budget on material that
  is irrelevant to most turns — and dilute the rules that AREN'T.
-->

Architecture references load **on demand** via skills (see the skills table).
The rules below are what's *specific to this repo* and cannot be inferred.

**Before multi-step work, pick the smallest setup that fits the problem:** one
thread by default; a subagent for big reads with short answers; separate sessions
for independent PRs; parallel workers or a team only when you can name what fails
without them. Table: `docs/choosing-a-setup.md` (read it on demand, don't import it).

## Commands

<!-- The single highest-value section. Facts the model CANNOT guess.
     If it's wrong here, the agent will invent something worse. Keep it current. -->

| Task | Command |
|---|---|
| Install deps | 〈`uv sync`〉 |
| Run tests | 〈`uv run pytest`〉 |
| Run one test | 〈`uv run pytest path/to/test.py::test_name`〉 |
| Lint / format | 〈`uv run ruff check --fix . && uv run ruff format .`〉 |
| Typecheck | 〈`uv run mypy src/`〉 |
| Coverage | 〈`uv run pytest --cov=src --cov-report=term-missing`〉 |
| Start local stack | 〈`docker compose up -d`〉 |
| Run migrations | 〈`uv run alembic upgrade head`〉 |
| Run evals | 〈`uv run python -m evals.run --suite smoke`〉 |
| Build | 〈`docker build -t 〈svc〉 .`〉 |

**Before you claim work is done, these must pass:** 〈tests · lint · typecheck · coverage ≥ 〈N〉%〉

## Layout

```
〈src/            # app code
  api/          # HTTP layer — thin, no business logic
  domain/       # business logic — no I/O, unit-testable in isolation
  adapters/     # DB, S3, queue, external APIs
  workers/      # async consumers
tests/
  unit/         # fast, no I/O
  integration/  # real deps via docker compose
evals/          # LLM/agent evals — see skills/eval-harness
intent/         # artifact chain: <slug>.intent.md + <slug>.spec.md (grill-me / write-a-prd)
docs/design/    # design docs (template in repo root docs)
migrations/
infra/          # terraform
skills/         # agent skills — loaded on demand
agents/         # subagent definitions
docs/
  engineering-steering-doc.md    # ALWAYS-ON: how I work
  architecture-patterns.md       # on-demand: compressed pattern reference
  design-doc-template.md         # on-demand: the template
  design/                        # filled-in design docs for THIS system〉
```

## 🔒 GUARDRAILS

Always on, from `docs/guardrails.md` (loaded machine-wide; see *Standing
instructions*). They are not repeated here, so that there's one copy to keep
current. **On a hard stop: STOP, escalate to the human, wait for an explicit
decision.**

## Repo-specific rules

<!-- ONLY things that are true HERE and would surprise a competent engineer.
     Delete any line that's just generic good practice — the steering doc has it. -->

- 〈`domain/` must not import from `adapters/`. Dependency points inward.〉
- 〈Never edit `migrations/*` after merge — add a new migration.〉
- 〈All money is integer cents. No floats, ever.〉
- 〈External API calls go through `adapters/clients/` so they're mockable + budgeted.〉
- 〈Secrets come from env only. Never commit `.env`; `.env.example` is the contract.〉

## Gotchas

<!-- The tribal knowledge that costs an agent an hour to rediscover. High value.
     Add to this every time you watch an agent (or a new hire) fall in a hole. -->

- 〈Integration tests need `docker compose up -d db` first, or they hang with no error.〉
- 〈`uv run` — not bare `python`. Bare python resolves the wrong interpreter.〉
- 〈The CV model weights are git-lfs; `git lfs pull` after clone or inference silently no-ops.〉

## Definition of done

<!-- Restated here (short) because it's the rule most often skipped. -->

Code + **tests written and passing** · lint + typecheck clean · coverage not
regressed · docs/diagrams updated if behavior changed · commit is idempotent and
self-contained. **PRs do not merge on red.**

## Skills available

Skills load on demand; you do not need to read them until the task matches.

| Skill | Use when |
|---|---|
| `run-tests` | Running, debugging, or adding tests + quality gates |
| `new-service` | Adding a service/module — includes the complexity-rung check |
| `write-design-doc` | Any non-trivial change needing a design doc first |
| `eval-harness` | Building/running evals for LLM or agent components |
| `debug-research` | The bug is in a LIBRARY/API, not our code — external research |
| `secure-code-review` | **Before** accepting external code or ANY new dependency |
| `architecture-patterns` | Choosing a pattern; sync-vs-async; caching; scaling; "is this over-engineered" |
| `ci-cd` | Pipeline/deploy/promotion; cutting a release; rollback |
| `observability` | Instrumenting logs/metrics/traces; SLOs/alerts; **live incident triage** |
| `review-pr` | Opening a PR (description, blast radius) or reviewing one for correctness/design |
| `orchestrate-agents` | Ship a multi-part change with **parallel agents** in worktrees; fan-out + merge-validate |
| `grill-me` | Stress-test a plan — frontier rounds of recommended-answer questions until understanding is confirmed |
| `writing-for-agents` | Creating/editing anything an AGENT reads: skills, AGENTS.md, agent files |
| `wayfinder` | Fuzzy/oversized scope → map of DECISION tickets; re-entry for mid-build ideas |
| `write-a-prd` | Synthesize the discussion into a spec/PRD, published `ready-for-agent` |
| `prd-to-issues` | PRD → tracer-bullet tickets with blocking edges, in dependency order |
| `tdd` | Build test-FIRST: red before green, one vertical slice at a time |
| `codebase-design` | Deep-module vocabulary: interfaces, seams, design-it-twice |
| `domain-modeling` | The glossary (`CONTEXT.md`) + sparingly-used ADRs |
| `improve-codebase-architecture` | Audit existing code for deepening/refactor opportunities |
| `handoff` | Compact the session into a doc a fresh agent can resume from |
| `graphify` | STRUCTURE questions over the code graph: "how does X reach Y", blast radius, hubs |
| `evolve-harness` | Turning a repeated correction / researched practice into a **human-gated** harness change |
| `harness-help` | "Where do I add a rule / change the gate / customize X?" — routes to the file + section |
| `goldfish-review` | Fresh-context review of a WRITTEN spec/design doc before tickets: comprehension → critique → readiness, findings resolved with the human |
| `drift-report` | Check `docs/design/` (or any doc set) against the live code; divergences only → tickets |
| `home-repo` | One repo holding shared skills/steering that points at the other repos; set it up or operate from it |
| 〈`…`〉 | 〈…〉 |

## Work tracking, memory, and session close

Three stores, one job each. Don't put a fact in two of them.

| What | Where | How |
|---|---|---|
| Durable work: features, bugs, decisions, follow-ups | **GitHub Issues** (`gh`) | Labels: `needs-triage` · `needs-info` · `ready-for-agent` · `ready-for-human` · `wontfix`. Blocking edges use GitHub's native issue dependencies. The frontier is `gh issue list --search "is:open label:ready-for-agent -is:blocked"`. |
| The work graph for one run or team | **Claude Code native Tasks** (`TaskCreate` / `TaskUpdate`, `blockedBy`) | Scoped to the run. Shared across sessions only when a run sets `CLAUDE_CODE_TASK_LIST_ID`. Anything that outlives the run becomes an issue. |
| Cross-session facts ("we evaluated X: AVOID, because…") | **Claude Code auto-memory** | One file per fact, updated in place. Not for run state (`.orchestrator/`) or fleet learnings (`learnings.jsonl`). |

A decision that needs the human gets the `ready-for-human` label and a comment
with the evidence. Agents never resolve it themselves.

**Git policy (conservative by default):** don't commit, push, or open a PR unless
the current request asks. At handoff, report changed files, gate results, and
the commands you'd run next. If a push or sync is blocked, stop and report the
exact command and error.

**Session close:** file issues for remaining work · run the gate if code changed
· close or update the issues you worked · hand off (summary, validation, what's
blocked).
