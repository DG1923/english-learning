# Makefile — monorepo entry + verification gate (L02/L06).
#
# Every target echoes the exact command it runs before executing it.
#
#   make setup          install JS deps (corepack pnpm install) + Python deps (uv sync)
#   make test           Turbo test task across JS workspace members (web, shared-contracts)
#   make lint           Turbo lint task across JS workspace members
#   make build          Turbo build task across JS workspace members
#   make check          full gate: Turbo check + uv lock --check + backend pytest
#   make dev            run backend + frontend dev servers (see below)
#
# Dev server (`make dev`):
#   Backend: uvicorn on 127.0.0.1:$(BACKEND_PORT) (default 8000)
#   Frontend: Vite on 127.0.0.1:$(FRONTEND_PORT) (default 5173)
#   Override ports:  make dev BACKEND_PORT=8080 FRONTEND_PORT=3000
#   Extra args:     make dev BACKEND_ARGS="--host 0.0.0.0" FRONTEND_ARGS="--host"
#   Or pass shared args to both: make dev ARGS="--port 9000"
#   Note: on Windows, backend runs in background (&); Ctrl-C stops the
#   frontend but the backend may keep running — kill it manually if needed.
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
#   - There is no root `pnpm dev` / `turbo run dev` — turbo.json defines no
#     `dev` task. `make dev` starts each app directly (see init.sh).

PNPM  := corepack pnpm
TURBO := $(PNPM) exec turbo
UV    := uv

BACKEND_PORT ?= 8000
FRONTEND_PORT ?= 5173
BACKEND_ARGS ?=
FRONTEND_ARGS ?=
ARGS ?=

.PHONY: setup test lint build check dev dev-backend dev-frontend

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

dev-backend:
	@echo "+ $(UV) --directory apps/backend run python -m uvicorn english_learning_api.api.main:app --reload --host 127.0.0.1 --port $(BACKEND_PORT) $(BACKEND_ARGS) $(ARGS)"
	$(UV) --directory apps/backend run python -m uvicorn english_learning_api.api.main:app --reload --host 127.0.0.1 --port $(BACKEND_PORT) $(BACKEND_ARGS) $(ARGS)

dev-frontend:
	@echo "+ $(PNPM) --filter web run dev -- --port $(FRONTEND_PORT) $(FRONTEND_ARGS) $(ARGS)"
	$(PNPM) --filter web run dev -- --port $(FRONTEND_PORT) $(FRONTEND_ARGS) $(ARGS)

dev:
	@echo "+ backend :$(BACKEND_PORT)  frontend :$(FRONTEND_PORT)"
	$(UV) --directory apps/backend run python -m uvicorn english_learning_api.api.main:app --reload --host 127.0.0.1 --port $(BACKEND_PORT) $(BACKEND_ARGS) $(ARGS) & $(PNPM) --filter web run dev -- --port $(FRONTEND_PORT) $(FRONTEND_ARGS) $(ARGS)