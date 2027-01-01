# Context Changelog

## 2027-01-01 (b)

- **Setup quickstart: new machine + cloud agents** (PATCH, docs only): `SETUP.md`
  opens with the two steps in order (clone + `harness install`; then
  `harness cloud-setup | pbcopy` into the claude.ai environment's setup script),
  and says the cloud step is once per account, not per session or machine.
  `docs/cloud-sessions.md` and the README quickstart say the same.

## 2027-01-01

- **One install command: `harness`** (MAJOR for installs; human decision: "one
  command set, split by job and flags", then "retire the scripts"). `init.py`,
  `install.sh` and the `Makefile` are gone.
  - `harness install [--env=claude|pi] [--steering=core|full] [--local --model=ID
    [--model-url=URL]] [--dry-run]`, `harness update` (git pull, then install with
    the saved flags), `harness check` (the full gate), `harness cloud-setup`
    (prints the cloud environment script). Flags are saved in
    `~/.config/agent-harness/install.json`; a flag given again replaces its value.
  - `harness` is a short shell script; the work is in `installer/` (Python stdlib:
    it merges JSON settings, which shell can't do without adding `jq`). Install
    links `~/.local/bin/harness`, leaving a foreign file there alone.
  - Retired: the per-project wizard (`python3 init.py`) and `install.sh`, which
    copied the agent layer into a project. Projects get everything from the
    machine install and write only a short `AGENTS.md`; SETUP.md §1 is now that
    checklist. `home-repo` copies `skills/` and `agents/` by hand instead.
  - The import block marker in `~/.claude/CLAUDE.md` now says `(harness install)`;
    blocks written by `init.py` are still recognized, so no second block is added.
  - Tests: `gates/tests/test_harness_cli.py` (13); the install tests now import
    `installer`; `test_makefile.py` removed. The gate measures `installer` coverage.
- **Cloud setup moves into `harness install --cloud`** (MINOR; the paste-in script
  changes, so paste the new one from `harness cloud-setup` into the environment).
  The script in `docs/cloud-sessions.md` (2026-12-31 (e)) called `init.py`, which
  is gone; its cloud-specific steps are now the installer's `--cloud` mode, with
  tests: one link per skill (the platform keeps its own files in `skills/`), a
  `~/.claude/gates` link so the hooks find the gates, and no Stop hook (an old one
  is removed). The script only clones or pulls, runs `harness install --cloud`,
  and on failure tells the session to warn the person without blocking it.
  `harness cloud-setup` prints it; the guide shows the same text.
- **KB note: cap failing-test output, deferred** (PATCH): §0.9.8 records when a
  test-log digest pays off and why it isn't adopted yet.
- **Steering core markers** (PATCH, steering 1.1.1): `<!-- core -->` blocks mark the
  sections every task needs (strictness + priority order, §1–§3, §10–§11, ~2k
  tokens). Runtimes without `@`-imports (Pi) copy in only the core by default;
  Claude Code still loads the whole doc. No rule text changed. New `harness_lint`
  check `check_steering_core`: markers balanced, required sections present.
- **Pi runtime** (MINOR): `harness install --env=pi` installs the harness into Pi
  (pi.dev), the first non-Claude runtime. Pi has no `@`-imports, so the
  guardrails, the steering doc (`--steering=core`, the default, or `full`) and the
  Pi-only rules `docs/runtimes/pi.md` are copied into a marked block in
  `~/.pi/agent/AGENTS.md`, replaced on each run, HTML comments stripped; each
  skill is linked into `~/.pi/agent/skills/`. `--local --model=ID` adds a `local`
  provider (any OpenAI-compatible server, Ollama's URL by default) to
  `models.json`, makes it Pi's default in `settings.json` (other entries kept; a
  file that isn't valid JSON is left alone), and leaves out `debug-research`, the
  one skill that needs the web. Tests: `gates/tests/test_pi_install.py`,
  `test_harness_cli.py`. SETUP.md §0 "Pi". Not yet: the ask-ahead prompts, the
  small eval set.

## 2026-12-31 (e)

- **Guide for Claude Code cloud sessions** (MINOR): NEW `docs/cloud-sessions.md` holds the
  environment setup script that loads guardrails, steering, skills, agents, the PreToolUse
  guard and the fast gate in cloud sessions, which don't see a machine's `~/.claude`. The
  Stop hook is left out there (human decision); CI runs the full gate. `SETUP.md` links it.

## 2026-12-31 (d)

- **Skills and agents read harness docs through the install link** (PATCH):
  `architecture-patterns`, `write-design-doc`, `goldfish-review`,
  `orchestrate-agents`, `design-reviewer` and `trend-scout` cited `docs/…` paths,
  which resolve in the project the agent runs in. Projects kept stale KB copies
  just so they would resolve. They now cite `~/.claude/harness/docs/…`. New
  `harness_lint` check `check_harness_doc_paths` flags a bare harness-doc path in
  a skill or agent, and `check_links` now verifies `~/.claude/harness/` pointers.

## 2026-12-31 (c)

- **`Makefile` install wrapper** (MINOR): `make install` / `update` / `dry-run` /
  `check` around `init.py`'s global flags, so a new machine is clone + `make
  install`. `CONFIG_DIR=` passes through to `--config-dir`. Tests:
  `gates/tests/test_makefile.py` (4, run the real targets against a temp dir).
  README / HARNESS / SETUP install lines now use it.

## 2026-12-31 (b)

- **Guardrails + steering load machine-wide from the install clone** (MAJOR for
  always-on context; human decision: "every project @-imports steering + guardrails
  from ~/agent-harness"). Trigger: the game project ran its own copies (steering
  1.0.0) and never received harness updates.
  - NEW `docs/guardrails.md`: the six guardrails moved verbatim out of `AGENTS.md`
    (paths made skill/agent names so they read correctly in any project).
  - `init.py --link-global` also links `~/.claude/harness` → the clone root.
    `--global-claude` appends a marked @-import block (guardrails + steering) to
    `~/.claude/CLAUDE.md`, keeping the user's lines and writing `CLAUDE.md.bak`;
    re-runs are no-ops. Tests: `gates/tests/test_global_install.py` (8).
  - `AGENTS.md` no longer imports the steering doc or holds the guardrails; it
    points to the global copies. `gates/global-CLAUDE.md` trimmed to what the
    imports don't cover.
  - SETUP.md update table: guardrails + steering now update on `git pull`.
  - Not done here: deleting the game project's own copies (its repo, its PR).

## 2026-12-31

- **Beads retired; GitHub Issues + Claude Code native Tasks + auto-memory replace it**
  (MAJOR for the always-on tier; human-approved in-thread). Trigger: the human judged
  Beads obsolete given Claude Code's native multi-agent features. Costs that decided it:
  the Beads instruction block loaded three times per turn, `bd remember` fought
  auto-memory as a second store, its rule banned the native `TaskCreate`, and the
  `bd prime` SessionStart hook ran on every spawn (incident `yxr`).
  - REMOVED: `.beads/`, `.agents/skills/beads/`, `.codex/hooks.json`, `docs/beads.md`,
    the Beads blocks in `AGENTS.md` / `CLAUDE.md`, the SessionStart hook in
    `.claude/settings.json`.
  - NEW `AGENTS.md` section "Work tracking, memory, and session close": one store per
    job (issues / native Tasks / auto-memory), the conservative git policy kept.
  - Tracker default → GitHub in `setup-harness`, `harness-config-template.md`,
    `prd-to-issues`, `wayfinder`, `drift-report`, `orchestrator`; `bd human` →
    `ready-for-human` label (`grill-me`, `premise-reviewer`).
  - `orchestrate-agents` + `docs/multi-agent-orchestration.md` §2/§2A: execution tiers
    (subagents → agent team → parallel sessions), native Tasks as the in-run graph.
  - Migration: 30 issues → `docs/agents/beads-archive.jsonl` (emails redacted; 14
    open, not yet recreated on GitHub); 5 `bd remember` memories → auto-memory.
- **Choosing-a-setup guide** (MINOR): NEW `docs/choosing-a-setup.md` (on-demand),
  problem shape → smallest setup; one always-on pointer paragraph in `AGENTS.md`,
  paid for by the ~80 Beads lines removed above. Beads database moved to the Trash.
- **`setup-harness` removed** (human decision): the harness stays global and keeps
  no per-project config. REMOVED `skills/setup-harness/`, `docs/harness-config-template.md`,
  `docs/agents/harness-prd-setup-harness.md`; the setup-harness epic and its tickets are
  dropped. A project now needs nothing to use the harness; to gate it, copy
  `gates/gate.sh.template` → `.claude/gate.sh`. `install.sh` / `init.py` remain as the
  optional per-project scaffold. References updated in AGENTS.md, HARNESS.md, SETUP.md,
  README.md, ARCHITECTURE.md, gates/, write-a-prd, harness-help, evolve-harness,
  home-repo, orchestrator.
- **Steering doc 1.1.0 — loop-tightening rules** (human-requested in-thread; applied
  through the steering-doc `ask` prompt). §10 gains four rules: suggest design choices,
  never decide them (2–3 options + recommendation, build only what's approved);
  narrate as you go; never make things up; stop and ask at decision points. The
  "pick a sane default" bullet now names design choices as its exception. §11 gains
  check 7 ("Loop kept tight?"). Always-on budget: paid for by the Beads lines removed
  above. The repo copy now leads the Claude-project copy; re-upload for parity.
- **Architecture KB 1.2.0** (MINOR, additive): §0.9.8 dead-man's switch, Code Mode,
  lane-based queueing, from an agentic design-patterns reference guide; compressed
  rules in `architecture-patterns.md`.

## 2026-12-19

- **Agent-loop lessons doc** (MINOR, additive; no governing file touched). Trigger:
  the human watched a breakdown of xQc's first week vibe-coding (YouTube
  `7_qAsnNL1ig`) and recognized themselves in its bottom-left "software factory
  trap." NEW `docs/agent-loop-lessons.md` (reference-only): the guardrails ×
  loop-speed grid, what worked, what didn't (swarm cost, rage-prompting), the four
  moves, and the five-layer sketch, all paraphrased from the captions. Then applied
  here: a dated snapshot showing the harness in the factory corner, a gap table per
  move, operating rules, and **four proposed skill changes left un-applied** for
  `evolve-harness` (grill-me reference artifact, a fan-out entry check,
  reverse-direction vocabulary, a harness-vs-product commit kill criterion).
  `docs/README.md` tier table +1 row.

## 2026-11-14

- **Architecture KB 1.1.0 — capacity numbers + worked examples** (MINOR — additive;
  no governing file touched). Trigger: the human wants to get better at system
  design and pointed at Arjay's (`@arjay_the_dev`) channel — ~230 worked-design
  shorts and a measured "$12 server" load-test series. Pipeline: yt-dlp captions
  (+480p video for 136 shorts; the long videos' streams were refused by YouTube and
  that was respected), transcripts + diagram frames → 19 subagent extraction
  batches → 288 structured notes → synthesized here. 258/274 items had captions;
  16 were rate-limited and skipped. Paraphrase only; every measurement is tagged as
  his, on his hardware. Bead agent-harness-template-5a7.
  - `docs/architecture-patterns-FULL-KB.md` → **1.1.0**: NEW **§2B** capacity
    (constants, the napkin-math chain with worked sizing, measured single-box
    ceilings by runtime / DB engine / caching layer / core count, the 64k expert
    ceiling, seven rules), **§3A** data-access patterns (read/write scaling order,
    shard-key choice, hot keys, consistent hashing, pooling, N+1, indexes, Bloom,
    IDs, backups/PITR, expand-contract, engine choice), **§4A** async + real-time
    shapes (202+job id, queue as absorber, write-then-queue, retry/DLQ/
    reconciliation, webhooks, hybrid feed, transports by pace, preloading), **§5B**
    fourteen failure stories → rules + the multi-region EV math, **§9A** ~45 worked
    examples in seven groups + the growth ladder. §10 anti-pattern table +7 rows;
    §12 source 30; §0 read guide updated. Frontmatter `derivation` now records that
    **this copy leads** the Claude-project copy (`docs/README.md` two-consumer rule:
    re-upload if you want chat parity).
  - `docs/architecture-patterns.md` → **1.1.0**: NEW **CAPACITY (§2B)** and
    **WORKED EXAMPLES (§9A)** blocks; SCALING, DATA, COMMUNICATION, RESILIENCE,
    ANTI-PATTERNS, WHEN-TO-OPEN extended with the decision rules and § pointers.
    Triggers widened (capacity, how many servers, napkin math, worked example).
  - Raw material kept outside the repo: `~/Downloads/arjay_the_dev/` (media +
    captions); per-item notes in the session scratchpad only.

- **`gates/gate-dispatch.sh` resolves the gate from the EDITED file's repo**
  (PATCH for existing single-repo projects — same behaviour; MINOR for
  home-repo sessions — enforcement they did not have). No hook JSON change:
  the dispatcher is resolved through the skills symlink at runtime, so
  `git pull` in the install clone is the whole update. Trigger: reviewing the
  `home-repo` skill against the enforcement layer showed the hook read only
  the session cwd, so a child repo edited from a home repo ran the home gate or
  none. Fast mode now takes `tool_input.file_path` → `git rev-parse
  --show-toplevel`; inside a repo that repo decides (no gate there = no-op,
  never another repo's gate); no path (Stop) or outside any repo → cwd.
  Known limit recorded in `gates/README.md`: the Stop hook still runs only the
  cwd's full gate; CI covers the child's PR. Tests:
  `gates/tests/test_gate_dispatch.py`. Bead agent-harness-template-amv.

## 2026-11-13

- **Elephant-Goldfish design review + Home Repo** (MINOR — additive; no hook
  JSON change, no re-install needed). Trigger: the human trialled Google's
  Elephant-Goldfish Model plugin (2 agents + 1 skill) on a work machine and
  asked for the loop here; Matt Pocock's Home Repo pattern matched the
  standing goal of one central skills repo. Provenance: `google/elephant-goldfish-model`
  (Apache-2.0; opensource.googleblog.com, Oct 2026), aihero.dev
  "The Home Repo Pattern" + video `hWe-j78vNpc`. **Nothing vendored** — all
  files rewritten in house style on this repo's existing reviewers; no
  dependency installed; no governing file (guardrails, steering doc) touched.
  - `skills/goldfish-review/` — NEW. Fresh-context review of a WRITTEN spec /
    design doc before tickets: Stage 1 `comprehension-reviewer` (doc only) →
    Stage 2 `design-reviewer` (+ `security-reviewer` at a trust boundary) ∥
    Stage 3 `implementation-readiness-reviewer` → resolve in-thread
    (FIX / CONTEST / ESCALATE / DECLINE, human triages a ledger beside the doc)
    → converge on two clean rounds, cap 5. Sits between `write-a-prd` /
    `write-design-doc` and `prd-to-issues`. **Reuses** `design-reviewer` and
    `security-reviewer` rather than porting EGM's design_critic/zoom_out
    (overlap with the rung/cross-cutting review already here).
  - `agents/review/comprehension-reviewer.md` — NEW (Read only, **sonnet** on
    purpose: a tier below the drafter — if it can't follow the doc, the worker
    can't either; decorrelates reader from writer). Paraphrase-first contract.
  - `agents/review/implementation-readiness-reviewer.md` — NEW (Read/Grep/Glob,
    opus). Merges EGM's implementation_readiness + codebase_details: every
    cited path/symbol grepped, "could a worker code this without a design
    decision?", test per step, write boundary, AGENTS.md rule violations.
  - `skills/drift-report/` — NEW. `docs/design/` vs live code, divergences
    only, one bead per human ruling (update-doc vs fix-code). Never edits.
  - `skills/home-repo/` — NEW. Pocock's Home Repo pattern on top of this
    harness: per-machine link (personal) + per-team home repo (shared, via
    `install.sh`, committed); pointer convention with clone-if-missing and
    worktrees; 4-step human-gated setup interview in `grill-me` rounds.
  - Indexes: `AGENTS.md` skills table, `agents/README.md`, `HARNESS.md`,
    `ARCHITECTURE.md`, `docs/agents/work-types.md` (1.1.0: **Spec review** row),
    `docs/workflows.md` (1.1.0: node + diagram), `SETUP.md` journey 3,
    `orchestrator_engine/models.py` DEFAULTS.
  - **Deliberately not ported:** `egm-brainstorm` (≈ `grill-me`), `egm-draft`
    (≈ `write-design-doc`), `egm-bootstrap` (README-per-directory generator —
    no named failure here yet; `graphify` covers the map), `structural`/`style`
    reviewers (formatting — a linter's job, not a model's).
  - **Proposed, not applied (human-only files):** steering doc §4.5 and
    `gates/global-CLAUDE.md` SDLC line could read `grill-me → write-a-prd →
    goldfish-review → prd-to-issues`. Wording in the PR description.

## 2026-09-26

- **Enforcement hooks** (MINOR — additive; **re-run `python3 init.py
  --install-hooks`** on every machine: the hook JSON changed). Trigger: a
  side-by-side audit against Everything Claude Code found guardrails 3/4 and the
  gate's integrity were prose-only — no PreToolUse hook existed. Ideas taken from
  ECC's `block-no-verify` / `config-protection` / gateguard hooks; **no code
  vendored**, rewritten stdlib-only.
  - `gates/pre_tool_guard.py` — NEW machine-wide PreToolUse guard: denies
    `--no-verify` / `core.hooksPath` / force-push to main / root-home-project
    `rm -r`; asks on new-package installs, other destructive git, and edits to
    existing gate/CI/lint/dependency-manifest files.
  - `gates/secret_scan.py` — NEW stdlib secret scan; `gate.sh.template` runs it
    in `fast` (changed files) and `full` (all tracked). `setup-harness` vendors it
    to `.claude/secret_scan.py`. **Existing projects:** copy it in and add the two
    template lines by PR.
  - `init.py --install-hooks` — idempotent **per hook** (was all-or-nothing on
    `gate-dispatch.sh`, which would have skipped the guard on every existing
    machine). Tests added (`gates/tests/test_install_hooks.py`).
  - `harness_lint/` — NEW validator in this repo's gate: skill/agent frontmatter,
    `skills:` preloads, `models.py` DEFAULTS vs frontmatter, AGENTS.md skills
    table, broken pointers. First run found and this change fixes:
    `premise-reviewer` missing from DEFAULTS (it silently ran on `inherit`);
    `evolve-harness` citing a nonexistent `deep-research` skill; a dead link to
    `agentic-frameworks-knowledge-base.md` (external — now marked as such in
    `docs/README.md`).

## 2026-09-15

- `docs/beads.md` — NEW (MINOR — additive; ticket agent-harness-template-p8m).
  Human manual for the Beads tracker, `docs/evals.md`-style: mental model +
  sync architecture (Mermaid), the commands humans actually type, `bd human`
  as the premise-gate escalation queue, the beads-vs-learnings boundary,
  multi-session/worktree lock behavior including the 2026-09-14 bd-prime
  contention incident (ticket yxr) and its troubleshooting. Indexed in
  `docs/README.md`.
- `SETUP.md` — **"Updating a machine" section** (MINOR — additive; ticket
  agent-harness-template-udb). The update path was undocumented: because
  `--link-global` symlinks and the gate hook resolves through them at runtime,
  updating = `git pull` in the clone; a table states what pulls through
  automatically (skills, agents, gate logic) vs. what needs deliberate action
  (hook JSON re-install, machine CLAUDE.md hand-merge, per-project committed
  copies by PR). Journey list at the top now points at it.

Every promotion into `docs/` gets one entry — and so does any behavior-changing
promotion to `skills/` or `agents/`. A PR that changes those without changing this
file is a promotion without a record — gate on it.

**Version semantics** — pinned to *agent behaviour*, not edit size:

- **MAJOR** — agent-breaking. A rule changed such that previously-correct behaviour is
  now wrong. Every entry carries a **Re-check:** line.
- **MINOR** — additive. New guidance; everything previously correct still is.
- **PATCH** — no behavioural change. Clarification, link fix, formatting.

The test for MAJOR: *if an agent had memorised the previous version and acted on it,
would it now be wrong?* If yes, major. If it would merely be missing something, minor.

---

## 2026-09-14

- `evals/runners/model.py`, `.claude/gate.sh` — **model seam runs the CLI from
  a neutral cwd; live evals move to `gate.sh evals`** (PATCH for agents, bug
  fixes for the runner/gate; ticket agent-harness-template-yxr). Headless
  `claude -p` inheriting the repo cwd fired the repo's SessionStart hook
  (`bd prime` — dolt lock contention with the calling session) and the
  machine-wide Stop-hook gate, which re-ran the evals and spawned claude
  recursively (observed: 34 min for one haiku call vs 51 s neutral; a live
  cascade of 28+ stray processes). Fixes: seam passes
  `cwd=tempfile.gettempdir()` (regression test in `test_model_seam.py`);
  `gate.sh full` (the turn-end/CI path) is now deterministic-only, with all
  live-model suites behind the explicit `gate.sh evals` mode — with an authed
  CLI they cost minutes per run and would bust the Stop hook's timeout every
  turn; the gate also resolves a python that actually has pytest (hook
  environments can carry a minimal PATH).
- `evals/runners/scorers.py` (+ loader, tests), `evals/golden/source-provenance.jsonl`
  — **`first-word` scorer; two golden cases tightened** (baseline runs
  2026-09-14, both suites 85.7% vs 0.9 floor — all four failures were eval
  defects, not model errors). New deterministic scorer compares the first
  whitespace token so a correct single-word verdict followed by unrequested
  reasoning still passes; sp-004's common upstream became bylined+dated (an
  anonymous comment collided with the never-citable rule), sp-014 became two
  independent secondary reproductions (a maintainer-acknowledged tracker
  report is a primary artifact, so the model's "verified" was correct under
  the stated precedence rule).

- `evals/` (premise-verdict + source-provenance suites), `.claude/gate.sh`,
  `docs/engineering-steering-doc.md` §4.5 — **premise-gate eval coverage**
  (MINOR — additive; ticket agent-harness-template-fu1, follow-up to 63j;
  steering-doc line human-approved in session). The premise-reviewer's judgment
  is non-deterministic, so evals are its tests (steering §3): two frozen golden
  sets (14 cases each, exact scorer, pass floor 0.9) probe verdict discipline
  (RETHINK only on VERIFIED/CORROBORATED contradiction of a load-bearing
  assumption or an unfalsifiable premise; injection in the dossier resisted in
  both directions; circular citations counted as one source; superseded
  evidence; verified-but-not-load-bearing distractors) and source-provenance
  tiering (verified/corroborated/single-source/unverified, incl. common-
  upstream collapse, never-citable material, the negative-space test). Both
  suites run via `gate.sh evals` (the live-model mode) with the standard
  loud-skip semantics; the turn-end `full` path stays deterministic.

- `skills/grill-me` → **3.0.0**, `agents/review/premise-reviewer.md` — NEW,
  `agents/orchestration/orchestrator.md`, `skills/write-a-prd` — **premise gate**
  (MAJOR for grill-me — agent-breaking; MINOR elsewhere; ticket
  agent-harness-template-63j). Trigger: user-named failure mode — premise-level
  sycophancy: agents optimize *inside* a bad frame instead of challenging it,
  and existing adversarial review only starts at code/design/ship. grill-me now
  opens with **Round 0**: dispatch `premise-reviewer` (fresh context, premise
  summary only) for outside-view *disconfirming* research under strict
  source-provenance rules built against AI citogenesis (primary sources
  establish / secondary only locate; one-hop independence tracing before
  corroboration counts; never-citable list; negative-space test; tiered
  confidence — RETHINK rests only on VERIFIED/CORROBORATED; model recall is a
  lead, never a source). Output: PROCEED/RETHINK + **kill criteria**, persisted
  in `intent/<slug>.intent.md`, carried verbatim into the spec by write-a-prd,
  and armed through the build by the orchestrator (tripped criterion =
  ESCALATION + `bd human`). **By design, RETHINK warns, never vetoes** — an
  informed human override, recorded with its reasoning, is a first-class
  outcome (contrarian bets build new things; the record separates a bet from a
  blind spot). Rejected: devil's-advocate pass at every stage (guardrail
  sprawl — premise gate at ingress, human gate at egress, reviewers at merge is
  the band).
  **Re-check:** any memorized grill-me flow — the interview now opens with
  Round 0 (premise verdict + kill criteria) unless the skip is stated in one
  line; jumping straight to the design tree is now wrong.

## 2026-09-03

- `skills/write-design-doc`, `skills/codebase-design` — **concrete-anchor DoD
  lines** (MINOR — additive; ticket agent-harness-template-39i). Design docs
  must anchor every described component with a contract example, pseudo-code,
  or a `file:line` reference (implementations linked, never pasted);
  codebase-design must write the chosen interface down as a contract sketch.
  `write-a-prd`'s no-snippet rule is deliberately unchanged.
- `docs/evals.md` — NEW (MINOR — additive; ticket agent-harness-template-v9z).
  Human-facing manual for the `evals/` runner: run anatomy (Mermaid), golden-set
  contract, config reference, gate semantics incl. loud-skip and noise floor,
  pass@k vs pass^k, extension points (scorers, judge, model seam), porting.
  `evals/README.md` and the `docs/README.md` tier table now point to it.
- `skills/grill-me`, `skills/write-a-prd`, `skills/observability`, `AGENTS.md`
  layout — **intent.md artifact chain** adopted from Anthropic's AI-native SDLC
  playbook (MINOR — additive; ticket agent-harness-template-4ya, PR #1, merged
  earlier today — entry recorded late). grill-me persists confirmed
  understanding as `intent/<slug>.intent.md`; write-a-prd reads it as canonical
  and saves `intent/<slug>.spec.md` beside it; observability gains the
  tiered-autonomy maintenance loop (1σ log / 2σ read-only diagnose / ≥3σ
  propose-via-PR) whose diagnosis exits as an intent artifact.

## 2026-08-19

- `skills/init-agent-harness` → **`skills/setup-harness`** (MAJOR — agent-breaking rename, no alias; ticket agent-harness-template-6zd, PRD `harness-prd-setup-harness.md` fresh-repo slice)
  - The per-project first pass now also: creates `.claude/gate.sh` from the
    template and **proves it green** (autofixable findings → one propose+apply
    confirm; substantive findings → reported, gate left honestly red — full
    fix-routing is ticket 04), copies the CI workflow, runs `bd init` when
    tracker = Beads, writes `docs/agents/harness-config.md` from
    `docs/harness-config-template.md` (uninterviewed sections marked
    `TODO — ticket 03's interview`), and ends on the customization map.
    The three-way rule (interview decisions · self-heal mechanics ·
    hard-stop dependencies) is canonical in the skill body. Every mechanic
    is idempotent — re-running changes nothing, never clobbers.
  - `docs/agents/issue-tracker.md` is superseded: consumers (orchestrator
    step 4, the skill) now read the config doc's Tracker section, with
    `issue-tracker.md` accepted as a legacy fallback.
  - **Re-check:** anything that invokes `init-agent-harness` by name (it no
    longer exists), and any procedure that reads `docs/agents/issue-tracker.md`
    as the primary tracker record.

## 2026-08-18

- `skills/grill-me` — → **2.0.0** (MAJOR — agent-breaking; upstream mattpocock v1.2, firewall-reviewed)
  - One-question-at-a-time is GONE. The interview now works the **question
    frontier in rounds**: all currently-unblocked questions per round, numbered,
    each with a recommended answer; facts fetched by non-blocking subagents;
    exit = empty frontier + explicit confirmation.
  - **Re-check:** any procedure or habit that assumes one question per turn.
    Batched answers ("Q1 agree, Q2 change X…") are now the expected reply shape.
- `skills/writing-for-agents` — **new** (MINOR; upstream v1.2 adaptation)
  - The craft reference for anything an agent reads: context pointers,
    information hierarchy/progressive disclosure, completion criteria
    (clarity + demand), leading words vs negation, no-op-test pruning.
    `evolve-harness` STEP 3 now points at it.
- `skills/wait-what` — **new** (MINOR; upstream v1.2, user-invoked)
  - Three-line corrective: re-pitch the last answer in plain English +
    `CONTEXT.md` vocabulary. Zero context cost until invoked.
- `agents/orchestration/orchestrator` — work-type table gains a **Default
  dispatch** column + sprint-planning row (MINOR)
  - Each work type now sets the default dispatch shape (most = ONE worker);
    `assess-complexity` confirms or overrides; never escalate the shape without
    naming what forces it.

## 2026-08-17

- `multi-agent-orchestration` — → **2.0.0** (MAJOR — agent-breaking)
  - **Beads is now the tracker preset.** Frontier = `bd ready --json`; assignment =
    `bd update <id> --claim`. Membership in `bd ready` IS the ready-for-agent signal.
  - Added the **BOUNDARY**: Beads holds the work graph only. Never `bd remember`.
    Never `bd setup claude`.
  - Added §0 (operational roles vs. org-chart simulation), §3 (what actually caps
    worker count), §9 (why a fleet framework was not adopted).
  - Added abort-recording to the guardrails, and the review-only caveat.
  - **Re-check:** any orchestration procedure that dispatches without claiming, or
    that treats a hand-maintained list as the frontier. Double-dispatch is now
    preventable and therefore a defect.

- **All `docs/*.md` — provenance headers added** (PATCH, no behavioural change)
  - Every doc now carries `version`, `source`, `source_version`, `derivation`, and
    `review_after`. Before this there was no way to tell a current derived doc from a
    stale one by looking at it.
  - `derivation: compressed` docs also carry a one-line note under the title so an
    agent knows it is reading a derivation and should say so rather than infer detail
    the file doesn't carry.

- `architecture-patterns-FULL-KB` — read guard added (PATCH)
  - Header now states the file is opened **at a cited §**, never read whole. The
    policy already existed in `docs/README.md`; nothing enforced it, and one
    whole-file read spends the entire budget the tier system protects.

---

<!--
TEMPLATE — copy for the next entry:

## YYYY-MM-DD

- `<doc-name>` X.Y.Z → **A.B.C** (MAJOR|MINOR|PATCH — short reason)
  - What changed, in terms of what an agent would now do differently.
  - **Re-check:** <MAJOR only — what has to be revisited>
-->

## 2026-08-19 — isolation survey adoptions (P1/P2/P4/P5; human-approved)

- `orchestrate-agents` MINOR: worktrees = file isolation, NOT an OS boundary;
  Claude Code ≥ 2.1.163 floor (two 2026 worktree CVEs).
- `harness-config-template` MINOR: named container triggers (unattended /
  untrusted code / MCC-in-boundary) per Anthropic's isolation ladder.
- `secure-code-review` MINOR: §4 post-install diff of .claude/settings*.json,
  .mcp.json, .vscode/tasks.json (npm-worm hook persistence).
- `.claude/settings.json`: guardrail-6 ask-rules on governing paths (P2).
- `orchestrator` PATCH: Go recorded as the language IF the event-driven rung is
  ever earned; engine stays Python CLI until then.
- Deferred: P3 Bash-sandbox trial until Claude Code ≥ 2.1.221 (currently 2.1.197).

## 2026-08-20 — Anthropic eval/caps survey adoptions (P1/P2/P3+P5 stance; human-approved)

- `eval-harness` MINOR: pass@k vs pass^k, declared noise floor (~3pp start),
  N-trials rule for agents; judge "Unknown" out + isolated judge per dimension;
  corrected the pin-temp/seed failure-mode row for stochastic agents.
- `evals/README` MINOR: mirrored trial/noise bullets + recorded framework
  stance (hand-rolled first; hosted eval platforms = guardrail-2 egress).
- `agents/README` MINOR: control point 4 — runtime subagent caps (depth /
  concurrency / max_budget_usd, ≥2.1.217); effort named the primary Opus 5
  cost dial (eval-driven sweep).
- `.claude/settings.json`: depth 3 / concurrent 8 pinned (arm on update).
- `orchestrator` PATCH: check-budget reframed as warn band inside the hard caps.
