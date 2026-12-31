---
doc: choosing-a-setup
version: 1.0.0
updated: 2026-12-31
status: active
load: on-trigger
triggers: [which setup, should I parallelize, subagent or not, multiple sessions, agent team, multi-agent, how should I approach this]
---

# Choosing a setup: match the problem to the smallest setup that works

Most problems need **one agent in one thread**. Everything else in this harness
(subagents, worktrees, teams, sessions, the orchestrator engine) is a tool for a
specific problem shape. Pick by the shape of the problem, not by how big or
important it feels. Each step up costs tokens, setup, and *your review time*. Review
time is usually the real limit.

> **The rule:** start at the top of the table. Move down only when you can name what
> goes wrong at the row above (the Ladder of Complexity, KB §0.7, applied to agents).

## 1. Problem shape → setup

| Problem shape | Setup | Why this and not more |
|---|---|---|
| A question, an explanation, a small or reversible edit | **One thread.** No plan, no ticket | Anything more is process for its own sake |
| A change in one area you understand | **One thread + `tdd`** | One context holds it all; splitting adds merge work for nothing |
| Scope is fuzzy, or you're not sure it should exist | **One thread: `grill-me` / `wayfinder` first.** No agents | Parallel agents on a vague goal just make wrong code faster |
| You need to read a lot to get a short answer (search a codebase, research a library error, scan logs) | **One subagent** (`code-searcher`, `debug-research`, `Explore`) | Keeps the big input out of your context; only the summary comes back |
| Several independent lookups | **Parallel subagents, sent in one message** | Same as above, at the same time |
| You want a second opinion on a doc, design, or diff | **A fresh-context reviewer agent** (`design-reviewer`, `goldfish-review`, `security-reviewer`) | A reviewer that didn't see the reasoning isn't anchored by it |
| One change that splits cleanly by file ownership, and you'll merge it now | **Parallel `implementer` subagents in worktrees** (`orchestrate-agents`), 2–3 at most | Only pays when the files really don't overlap and you can review every diff |
| Several separate tasks, each ending in its own branch or PR | **Separate sessions, one per task** (`claude --worktree`, or new sessions in the desktop app) | Usually all you need. No orchestrator, no shared contract, each task reviewed on its own |
| Workers must coordinate while they work (QA opens defects, workers pick them up) | **Agent team** with a shared Task list | Climb here only when relaying messages through one lead has become the bottleneck |
| The same multi-step pipeline, run again and again, with steps you can list in advance | **A script / deterministic workflow** (`orchestrator_engine/`), with the model inside the steps that need judgment | If you can list the steps, code should own the control flow (KB §0.9.4) |
| Runs unattended (overnight, on a schedule, `/loop`) | **Scheduled task + dead-man's switch** (KB §0.9.8) and hard budget caps | Nobody is watching, so silent failure is the default |

## 2. "Is opening a few separate sessions enough?"

Usually, yes. Separate sessions, each in its own worktree, cover most "parallel" work:

- **Use separate sessions when** each task stands alone: it needs nothing from the
  others, touches different files, and ends in its own PR.
- **Use subagents instead when** you need the results *in this conversation* to
  finish the current task (research that feeds a decision, parts of one change you'll
  merge together).
- **Use a team or the orchestrator only when** the pieces depend on each other while
  they're being built, and you've seen one thread fail to keep up.

## 3. Signs you over-built it

- More time is going into the setup (prompts, contracts, merges) than into the work.
- Diffs are piling up faster than you can review them.
- Agents are re-reading the same context to stay in sync.
- You're writing instructions to coordinate agents that one agent could have done alone.

Any of these → drop a row in the table. See `agent-loop-lessons.md`: **fix the loop
before you build the factory.**

## 4. Signs you under-built it

- Your context fills with raw search results or logs → move that reading to a subagent.
- The same mistake gets past self-review twice → add a fresh-context reviewer.
- Two independent tasks keep waiting on each other in one thread → split into sessions.
- A run fails silently overnight → add the dead-man's switch.

## 5. Where the patterns live

| Pattern family (agentic design-patterns guide) | In this harness |
|---|---|
| Single-agent loops (ReAct, plan-and-execute, reflection) | The default thread; `tdd` and the gate are the reflection step |
| Workflow orchestration (chaining, routing, map-reduce) | `orchestrator_engine/`, model routing in `agents/README.md` |
| Multi-agent (supervisor, blackboard, debate) | `orchestrate-agents`, `orchestrator`, `DEFECTS.md`, decorrelated reviewers |
| Context & memory (subagent isolation, layered memory) | Subagents; auto-memory; skills that load only when needed |
| State-driven & async (durable execution, saga, lanes) | `.orchestrator/` state; lanes = one worker per worktree (KB §0.9.8) |
| Reliability & safety (HITL, circuit breakers, policy gates, heartbeats) | Guardrails, permission `ask` rules, the PreToolUse guard, subagent caps, dead-man's switch |
