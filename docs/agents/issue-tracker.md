# Issue tracker — this repo

**Tracker:** GitHub Issues (`gh`) on `KSriki/agent-harness-template`. Switched from
Beads on 2026-12-31; the 30 Beads issues (14 still open at the switch) are archived in
`docs/agents/beads-archive.jsonl`.

**Labels:** `needs-triage` · `needs-info` · `ready-for-agent` · `ready-for-human`
· `wontfix`.

**Frontier:** `gh issue list --search "is:open label:ready-for-agent -is:blocked"`.

**Boundary:** the tracker is the WORK GRAPH only. Learnings stay in
`learnings.jsonl`, run state in `.orchestrator/`, cross-session facts in Claude
Code auto-memory. In-run slices are native Tasks.
