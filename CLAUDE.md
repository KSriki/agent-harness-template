@AGENTS.md

<!--
  CLAUDE.md is Claude Code's entry point, and it is loaded on every turn. The
  @import above pulls AGENTS.md (this repo's commands, layout, rules) into
  always-on context. The guardrails and steering doc load separately, machine-wide,
  from ~/.claude/CLAUDE.md.

  THIS @import IS LOAD-BEARING. A plain markdown link ("See AGENTS.md") imports
  NOTHING. Do not turn this back into a link. Verify the guardrails load with
  SETUP.md §6, test 3 (the leftpad refusal).

  Other agent tools (Cursor, Copilot, …) read AGENTS.md directly; this file is the
  Claude Code-specific shim that makes them equivalent.
-->
