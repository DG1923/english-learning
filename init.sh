#!/bin/sh
# init.sh — first-run bootstrap + verification gate for the english-learning monorepo.
#
# Flow:
#   INSTALL_CMD  install JS deps (corepack pnpm) and Python deps (uv)
#   VERIFY_CMD   run the full check gate (`make check`)
#   START_CMD    dev server commands — printed for the operator, not executed
#
# RUNNER (Windows host) — PowerShell and cmd.exe cannot execute a POSIX shell
# script directly. Use one of:
#     wsl bash init.sh
#     "C:\Program Files\Git\bin\bash.exe" init.sh      (Git Bash)
#
# REQUIRES on PATH: corepack (Node), uv, make, and a `pnpm` binary that Turbo
# can resolve (the Corepack-backed shim is enough; installs/checks themselves
# are invoked as `corepack pnpm ...`).
#
# Note: root `pnpm dev` (`turbo run dev`) is not wired yet — turbo.json defines
# no `dev` task — so START_CMD starts each app directly.

set -eu

INSTALL_CMD="corepack pnpm install && uv sync"
VERIFY_CMD="make check"
START_CMD="corepack pnpm --filter web run dev
uv --directory apps/backend run python -m uvicorn english_learning_api.api.main:app --reload --host 127.0.0.1 --port 8000"

echo "==> install: $INSTALL_CMD"
sh -c "$INSTALL_CMD"

echo "==> verify: $VERIFY_CMD"
sh -c "$VERIFY_CMD"

echo "==> start dev servers (Ctrl-C each when done):"
printf '%s\n' "$START_CMD" | while IFS= read -r start_cmd; do
    echo "    $start_cmd"
done
echo "    web UI:  http://127.0.0.1:5173   (proxies /api -> :8000, prefix stripped)"
echo "    backend: http://127.0.0.1:8000/health"
