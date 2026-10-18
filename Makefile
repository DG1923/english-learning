# Makefile — monorepo entry + verification gate (L02/L06).
#
# Every target echoes the exact command it runs before executing it.
#
#   make setup   install JS deps (corepack pnpm install) + Python deps (uv sync)
#   make test    Turbo test task across JS workspace members (web, shared-contracts)
#   make lint    Turbo lint task across JS workspace members
#   make build   Turbo build task across JS workspace members
#   make check   full gate: Turbo check + uv lock --check + backend pytest
#
# Notes:
#   - JS commands go through `corepack pnpm` (pnpm is not installed globally on
#     this Windows host). Turbo needs a `pnpm` binary resolvable on PATH.
#   - backend pytest runs with CWD `apps/backend` so the SQLite file lands in
#     apps/backend/english_learning.db (gitignored) and not at the repo root.
#     `uv --directory` is used instead of a POSIX `(cd ... && ...)` subshell
#     because make recipes run under cmd.exe on Windows and under sh elsewhere.
#   - Turbo does not cover the Python workspace, so `check` gates backend
#     pytest explicitly.

PNPM  := corepack pnpm
TURBO := $(PNPM) exec turbo
UV    := uv

.PHONY: setup test lint build check

setup:
	@echo "+ $(PNPM) install"
	$(PNPM) install
	@echo "+ $(UV) sync"
	$(UV) sync

test:
	@echo "+ $(TURBO) run test"
	$(TURBO) run test

lint:
	@echo "+ $(TURBO) run lint"
	$(TURBO) run lint

build:
	@echo "+ $(TURBO) run build"
	$(TURBO) run build

check:
	@echo "+ $(TURBO) run check"
	$(TURBO) run check
	@echo "+ $(UV) lock --check"
	$(UV) lock --check
	@echo "+ $(UV) --directory apps/backend run --frozen --group dev pytest -q"
	$(UV) --directory apps/backend run --frozen --group dev pytest -q
