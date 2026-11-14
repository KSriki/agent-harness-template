---
name: drift-report
description: >
  Use to check whether the code still matches its written design — "drift
  report", "has the code drifted from the spec", "are the design docs still
  true", "check docs/design against the code", "docs vs code consistency".
  Reads each design doc / spec / README in a folder, locates what it describes
  in the live source, and reports ONLY the divergences, then files a ticket per
  decision (update the doc, or fix the code — the human picks).
  Do NOT use to review a draft before it is built (`goldfish-review`), to audit
  code structure for refactors (`improve-codebase-architecture`), to fix the
  glossary (`domain-modeling`), or to verify a plan's paths before tickets
  (`implementation-readiness-reviewer`).
---

# Drift report: is the design doc still telling the truth?

> Adapted from `google/elephant-goldfish-model`'s `egm-drift-report`
> (Apache-2.0), in this repo's style. Design docs are **living specifications**
> (steering §8: docs are part of the deliverable); a doc that quietly stopped
> being true is worse than none — the next agent onboards from it.

## When to use this

On a cadence (before a release, quarterly, after a big merge) or on suspicion
("I don't think the outbox works the way the doc says"). Input is a folder of
documents; output is divergences only.

**Not this skill if:** the doc hasn't been built yet → `goldfish-review`. You
want refactor candidates → `improve-codebase-architecture`.

## Procedure

### 1. Scope

```bash
DOCS=${1:-docs/design}            # also: intent/ (specs), or a README tree
ls "$DOCS"/*.md
```

Confirm the list with the human in one line. Process documents **sequentially**
— one doc per pass keeps each comparison inside one context.

### 2. Per document — claims, locations, comparison

For each doc:

1. **Extract claims.** Read it. List every concrete, checkable statement: files
   and modules it names, functions/classes/endpoints/tables/fields, flags and
   env vars, flows ("A calls B, then enqueues C"), invariants ("all money is
   integer cents"), and the pattern chosen (outbox, saga, cache-aside…).
2. **Locate.** Explicit paths → read them. Unnamed → delegate the search to
   `code-searcher` (one dispatch per doc: *"locate where <claims> live"*); it
   returns `file:line`s, not dumps. Large repo with a graph → `graphify` query.
3. **Compare,** reading the current source, never memory. Record only
   differences, each in one of these classes:
   - **Missing** — described in the doc, absent in the code.
   - **Incomplete model** — a struct/table/schema missing fields the doc specifies.
   - **Logic shortcut** — a hardcoded value or stub where the doc specifies logic.
   - **Architectural divergence** — a different pattern/library/boundary than
     the doc chose (the doc's *rejected* alternative is now what's built).
   - **Stale reference** — the doc cites a path/symbol that no longer exists.
   - **Undocumented** — behavior in the located code the doc never mentions
     (only within the doc's claimed scope; don't audit the whole repo).
4. Nothing differs → write exactly `No drift detected.` for that doc.

Where a doc has no links to its code, note it: ask the human to add them so the
next run is cheaper (and `goldfish-review`'s readiness gate catches it earlier).

### 3. Report

Write `<DOCS>/drift-<YYYY-MM-DD>.md`:

```markdown
# Drift report — <YYYY-MM-DD>

## <doc filename>
- **<class>** · `<file:line>` — <doc says X; code does Y>
<or: No drift detected.>
```

Differences only. Do not describe what matches.

### 4. Decide → tickets (the human picks the direction)

Each divergence is one of two decisions, and it is **the human's**: update the
doc to match the code (the code was right), or fix the code to match the doc
(the doc was right). Present the report, wait for the rulings, then:

```bash
bd create --title="drift: <doc> — <one-line divergence>" \
  --description="<class> · <file:line> · decision: <update-doc|fix-code> · see <report path>" \
  --type=task --priority=3
```

One bead per ruling. This skill **never edits the doc or the code itself** —
it reports; the ticket does the work through the normal loop (`tdd` for code,
a doc PR for docs).

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Report describes everything that matches | compared against the rubric instead of filtering | differences only; delete the rest |
| "Drift" on files the doc said it *would* create | plan-tense claims read as present-tense | a doc still in `intent/` is a plan — review it with `goldfish-review`, not this |
| Context blows up on a big folder | processed docs in parallel / dumped files | one doc per pass; delegate locate to `code-searcher` |
| Agent "fixed" the code mid-report | skill scope creep | this skill reports; fixes are tickets |

## Definition of done

- [ ] Every doc in scope has a section: divergences by class with `file:line`, or `No drift detected.`
- [ ] Comparisons made against **current source read this run**, not recall
- [ ] Report written to `<DOCS>/drift-<date>.md`; nothing else edited
- [ ] The human ruled update-doc vs fix-code per item; one bead per ruling
