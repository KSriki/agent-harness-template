---
name: goldfish-review
description: >
  Use to review a WRITTEN design doc, spec, PRD, or implementation plan with
  fresh-context readers before tickets are cut from it — "goldfish review",
  "review this spec with fresh eyes", "is this doc ready to implement", "stress-test
  this design doc", "elephant-goldfish", "EGM review". Dispatches reviewers that
  see ONLY the document (never this transcript): comprehension → critique →
  implementation readiness, then resolves their findings in-thread with the
  human, round by round, until two clean rounds. Sits between `write-a-prd` /
  `write-design-doc` and `prd-to-issues`.
  Do NOT use to review code or a diff (`review-pr`, `security-reviewer`), to
  question whether the thing should exist (`grill-me` Round 0 / `premise-reviewer`),
  to score model outputs (`eval-harness`), or to check shipped code against a
  doc after the fact (`drift-report`).
---

# Goldfish review: fresh eyes on the document before anyone builds from it

> Adapted from Google's **Elephant-Goldfish Model**
> (<https://github.com/google/elephant-goldfish-model>, Apache-2.0; concept: Dave Rensin, 2026) — reimplemented in this repo's style on
> this repo's reviewers. No files vendored. The idea that survives on its own:
> **the session that wrote the doc cannot review it.** It holds everything the
> doc forgot to say, so it reads the doc as complete. A reader with *no* memory
> of the conversation — a goldfish — reads what is actually on the page.

## When to use this

A written artifact exists — `intent/<slug>.spec.md` from `write-a-prd`,
`docs/design/<name>.md` from `write-design-doc`, or any plan — and the next
step is to cut tickets or build from it. This session (the **elephant**: it
remembers the whole design conversation) is the author and the resolver. The
**goldfish** are subagents handed the file path and nothing else.

**Not this skill if:** the question is "should this exist?" → `grill-me` Round 0.
It's a diff → `review-pr` / `security-reviewer`. The code already shipped and
you want to know if the doc is still true → `drift-report`. A trivial,
cheap-to-reverse change → don't review the doc, build it (steering §2).

## The one rule that makes it work

> **A goldfish gets the file path and a one-line task. Never this transcript,
> never your summary of the design, never "as we discussed".** Everything a
> reviewer needs must be *in the document or linked from it* — because that is
> exactly what the implementer gets. Feeding a reviewer context the doc lacks
> hides the gap you are paying it to find.

```mermaid
flowchart LR
    DOC["target doc<br/>(spec / design doc / plan)"] --> S1["Stage 1 · comprehension-reviewer<br/>(doc ONLY, sonnet)"]
    S1 -->|Blockers| RES
    S1 -->|clean| S2["Stage 2 · design-reviewer<br/>(+ security-reviewer if trust boundary)"]
    S1 -->|clean| S3["Stage 3 · implementation-readiness-reviewer<br/>(doc + repo)"]
    S2 --> RES["resolve in THIS session (elephant):<br/>FIX · CONTEST · ESCALATE · DECLINE<br/>→ ledger → human triages"]
    S3 --> RES
    RES -->|edits applied| AGAIN{"two consecutive<br/>clean rounds?"}
    AGAIN -->|no, ≤5 rounds| S1
    AGAIN -->|yes| OUT["doc marked Reviewed →<br/>prd-to-issues / PR"]
```

**Cost shape (say it before you start):** one round ≈ 1 sonnet + 2–3 opus
subagent runs over the doc and the files it links. Typical docs converge in 2–3
rounds. A 5-round cap exists because the sixth round is a drafting problem.

## Procedure

### 0. Intake — name the target, the split, and the pack

```bash
TARGET=intent/<slug>.spec.md        # or docs/design/<name>.md, or any plan
git status --short "$TARGET"        # saved on disk — reviewers read the FILE
grep -n '^## ' "$TARGET"            # find the implementation surface
```

- **Split:** note the heading where the feature spec ends and the implementation
  plan begins (`Implementation`, `Work breakdown`, `Milestones`, `Tickets`).
  None → this is a **spec-only** review: Stage 3 reports NOT READY by
  definition, so say "spec-only, Stage 3 skipped" and run Stages 1–2.
- **Context pack:** the in-repo files the doc links (resolve relative links
  from the doc's folder; drop `#fragments`; skip URLs and anything outside the
  repo — list what you skipped). Stage 1 gets **no pack** (self-containment is
  the test); Stages 2–3 get the pack.
- **Ledger:** `<TARGET minus .md>.review.md`, beside the doc. It is the record
  of why the doc says what it says — commit it with the doc.

One line to the human: target · split line · pack contents · ledger path. Then go.

### 1. Stage 1 — comprehension (doc only)

Dispatch (the `Agent` tool, `subagent_type` = the agent's name — same for
every stage below) `comprehension-reviewer` with exactly:

```
Review for self-containment: <absolute path to TARGET>
```

Nothing else in the prompt. Write its full return — paraphrase first — to the
ledger under `## Round N · comprehension`. **Compare the paraphrase with the
intent yourself.** A wrong paraphrase is a 🔴 Blocker you add to the ledger
even if the reviewer flagged nothing. Blockers here → resolve (step 4) before
Stage 2; critique of a doc nobody can follow is noise.

### 2. Stage 2 — critique (parallel, one message)

Dispatch in a single message, each with the path + the context pack + the
feature section's line range:

- `design-reviewer` — the complexity **rung** (steering §0's ladder: is the
  chosen rung justified by a named failure of the one below?), reversibility,
  coupling, the cross-cutting constraints (security · observability · cost ·
  scale · testing), and the recorded rejected alternative. It judges against
  [`docs/architecture-patterns.md`](../../docs/architecture-patterns.md) and
  [`docs/design-doc-template.md`](../../docs/design-doc-template.md) — you
  don't need to open either to run this skill.
- `security-reviewer` — **only if** the doc crosses a trust boundary (network,
  auth, secrets, untrusted input, a new dependency). Otherwise skip and say so
  in one line.

Both are read-only verdict agents; both run in fresh context by construction.
Append each return to the ledger under `## Round N · critique`.

### 3. Stage 3 — implementation readiness (doc + repo)

Dispatch `implementation-readiness-reviewer` with the path, the pack, and the
implementation section's range. It greps every path and symbol the doc claims
exists and tests each step with *"could a worker code this now without making a
design decision?"* Append to the ledger under `## Round N · readiness`.
Stage 3 may run in the same message as Stage 2 once Stage 1 is clean.

### 4. Resolve — in THIS session, with the human

Consolidate every finding into the ledger with a stable id —
`<prefix>-r<round>-<n>`, prefix **C** comprehension · **D** design · **S**
security · **R** readiness (e.g. `R-r2-3`) — severity (🔴 Blocker · 🟡 Major · 🟢 Nit),
scope, and text. Then classify **each** one:

| Class | Means | Rule |
|---|---|---|
| **FIX** | the finding is valid | write the exact replacement text or the sentence/table to add |
| **CONTEST** | the finding is wrong | cite evidence **the reviewer could have read**: a `file:symbol` or a line of the doc. "This was intentional" is not evidence |
| **ESCALATE** | the finding is wrong, but only knowledge outside the doc and the files refutes it (a verbal decision, a team convention) | the human decides. **Do not add context to the doc that only a zero-context reviewer needs** — if a human reader needs it, it's a FIX |
| **DECLINE** | a Nit not worth the edit | record it, don't fix it |

Three hard rules: a **comprehension gap cannot be contested** (if a stranger
could not follow it, the doc is missing context); **severity never changes
without a CONTEST**; **you wrote this doc — wanting to contest is not evidence**.

Present to the human: the ledger path, the **ESCALATEs first** (they need the
human's knowledge, not just approval), then counts per class. Then **stop and
wait.** Offer exactly: *apply all FIX* · *walk me through each* · *their own
instruction*. Apply only the approved edits to `TARGET`; never edit the ledger's
findings, only their status.

### 5. Loop — re-run what the edits touched

Re-run the stage(s) whose findings you fixed (line numbers shift — reviewers
re-read the file, never a cached range). Bookkeeping across rounds:

- **Settled** = CONTESTed, DECLINEd, or recorded as accepted risk. A later
  reviewer raising the same scope + issue does **not** re-open it.
- **Fixed is not settled.** The same issue at the same scope raised again means
  the fix failed or a later edit undid it → re-open.
- **Not run ≠ zero findings.** A reviewer that errors or returns nothing is
  retried once, then recorded `not run`; that round is not clean.
- **Clean round** = every reviewer ran and no *unsettled* 🔴/🟡 remains.
- **Converged** = **two consecutive** clean rounds (fresh readers sample
  differently; one clean round proves little).
- **Cap** = 5 rounds. **Churn** = a new finding at the scope of an applied fix
  that reverting the fix would resolve. On cap or churn: list the open findings
  by severity and ask one question — accept and proceed · continue past the cap
  · return the doc to drafting.

### 6. Exit

- Ledger header: `Status: converged | accepted-at-cap | halted` · rounds · date.
- Add one line at the top of `TARGET`:
  `> Reviewed: goldfish-review, <N> rounds, <YYYY-MM-DD> — see <ledger path>`.
- Hand off: `intent/*.spec.md` → `prd-to-issues`; `docs/design/*.md` → its PR
  (`review-pr`). Propose the commit of doc + ledger; don't commit unasked
  (conservative profile).

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Reviewer "found nothing" on a doc you know is thin | you leaked context (transcript, your summary, "as discussed") into the dispatch | path + one-line task, nothing else; re-run |
| Reviewer asks for more files | the doc references what it doesn't link or describe | that is the finding — FIX the doc; never feed the reviewer |
| Paraphrase is wrong but no findings flagged | reviewer could parse every sentence; the parts don't connect | add the 🔴 yourself; the paraphrase check is yours |
| Doc sprouts defensive caveats round over round | you FIXed what should have been ESCALATEd | context only a goldfish needs stays out; the human rules on it |
| Same finding three rounds running | churn — the fix and a later edit fight | stop; ask: accept / continue / back to drafting |
| All findings are formatting | wrong reviewers for the question | this loop is substance; a linter handles style |
| Review ran on an uncommitted edit buffer | reviewer read a stale file | `git status` first; reviewers read disk |

## Definition of done

- [ ] Every dispatch carried **the path and a one-line task only** — no transcript, no summary
- [ ] Stage 1 paraphrase **compared with intent by you**; a wrong paraphrase was ledgered as 🔴
- [ ] Stages 2–3 ran (or spec-only skip stated in one line; security skip stated in one line)
- [ ] **Every** finding classified FIX / CONTEST / ESCALATE / DECLINE; every CONTEST cites readable evidence; ESCALATEs put to the human first
- [ ] Edits applied **only after the human ruled**; the ledger records status, never rewritten findings
- [ ] Converged (two clean rounds) **or** cap/churn ruled on by the human — never silently stopped
- [ ] `TARGET` carries its `Reviewed:` line; ledger beside it; commit proposed, not made
