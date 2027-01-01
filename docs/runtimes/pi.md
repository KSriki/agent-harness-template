---
doc: runtime-pi
load: pi-only   # copied into ~/.pi/agent/AGENTS.md by `harness install --env=pi`
verified_against: "@earendil-works/pi-coding-agent 1.12.0 (source scan 2027-01-01)"
---

# Pi runtime rules (Pi sessions only)

These apply guardrail 2 (no new outbound destinations) and guardrail 3 (no new
code without approval) to Pi's own features. Each needs the human's explicit
yes in this session:

- **Models stay local.** Use the configured local model server (localhost, or a
  host the human named). Don't add, switch to, or `/login` to a hosted provider.
- **No uploads.** Don't run `/share`, file a bug report, or use the Radius
  gateway (`radius.pi.dev`): each sends session data to Earendil's servers.
- **Analytics stay off.** If the first-run setup asks to share analytics, the
  answer is no.
- **No new Pi code.** Don't `pi install` packages or load extensions (`-e`): they
  run with the human's permissions.
- **Offline means offline.** On a machine run with `PI_OFFLINE=1`, a task that
  needs the network stops and asks; don't look for a way around it.

Pi has no subagents. Where a skill says to dispatch a subagent or run workers in
parallel, do that work yourself in this session, one step at a time, and say so.
