# Install / update the agent harness on this machine. Thin wrapper over init.py,
# so you don't have to remember its flags. Run from the install clone
# (e.g. ~/agent-harness). Every target is safe to re-run.
#
#   make install   skills + agents links, gate hooks, guardrails/steering imports
#   make update    git pull, then install again (picks up new links or hooks)
#   make dry-run   show what install would change, write nothing
#   make check     run this repo's full gate
#
# CONFIG_DIR=<dir> targets another Claude config dir (default: $CLAUDE_CONFIG_DIR or ~/.claude).

PYTHON ?= python3
GLOBAL_FLAGS := --link-global --install-hooks --global-claude
CONFIG_ARG := $(if $(CONFIG_DIR),--config-dir $(CONFIG_DIR))

.DEFAULT_GOAL := help
.PHONY: help install update dry-run check

help:
	@echo "make install   link skills/agents, install gate hooks, import guardrails + steering"
	@echo "make update    git pull, then make install"
	@echo "make dry-run   show what install would change; writes nothing"
	@echo "make check     run the full gate (.claude/gate.sh full)"
	@echo "Then restart Claude Code."

install:
	$(PYTHON) init.py $(GLOBAL_FLAGS) $(CONFIG_ARG)

update:
	git pull --ff-only
	$(MAKE) install

dry-run:
	$(PYTHON) init.py $(GLOBAL_FLAGS) $(CONFIG_ARG) --dry-run

check:
	bash .claude/gate.sh full
