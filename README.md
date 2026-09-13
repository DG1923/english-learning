# english-learning

Monorepo skeleton for an English shadowing app (YouTube). Product features are not implemented yet — see `SRS/project.md`.

## Stack

| App | Stack |
|-----|--------|
| `apps/backend` | Python, uv, FastAPI, Alembic, clean architecture |
| `apps/web` | Vite, React, TypeScript, Tailwind, shadcn/ui, **pnpm** |

## Prerequisites

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- pnpm (`corepack enable` then `corepack prepare pnpm@latest --activate`, or use `npx pnpm`)

## Backend

```bash
cd apps/backend
uv sync
copy .env.example .env   # Windows; or: cp .env.example .env
uv run alembic upgrade head
uv run uvicorn english_learning_api.api.main:app --reload --host 127.0.0.1 --port 8000
```

Health: `GET http://127.0.0.1:8000/health` → `{"status":"ok"}`

Tests:

```bash
cd apps/backend
uv run python -m pytest -v
```

## Web

```bash
cd apps/web
pnpm install          # or: npx pnpm install
pnpm dev              # http://127.0.0.1:5173 — proxies /api → :8000
```

## Layout

```text
apps/backend/   FastAPI (api / application / domain / share)
apps/web/       Vite React TS
SRS/            Project + feature specs (stubs)
.cursor/skills/vite-react-ts/   FE agent skill
.agent-workflow/                gsuper specs/plans (versioned; memory.sqlite gitignored)
```

## Secrets

Copy `apps/backend/.env.example` → `apps/backend/.env`. Never commit `.env`.
