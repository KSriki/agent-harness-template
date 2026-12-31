# Machine-wide baseline (loads in EVERY project)

The agent harness's guardrails and steering doc are imported below, from the
install clone through `~/.claude/harness`. A `git pull` in that clone updates them
for every project on this machine.

- A project's own `AGENTS.md` / `CLAUDE.md` adds its commands, layout, and rules.
  It can tighten the steering defaults, never the guardrails.
- **Done = the gate passes.** Where `.claude/gate.sh` exists it runs automatically
  via hooks; passing it is the only evidence of done.
