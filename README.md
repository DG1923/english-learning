# english-learning

Monorepo for an English shadowing app (YouTube). See `SRS/project.md`.

## Stack

| App | Stack |
|-----|--------|
| `apps/backend` | Python, uv, FastAPI, Alembic, yt-dlp, clean architecture |
| `apps/web` | Vite, React, TypeScript, Tailwind, shadcn/ui (`olive`), **pnpm** |

## Prerequisites

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- pnpm (`corepack enable` / `npx pnpm`)
- **yt-dlp** comes with `uv sync` in `apps/backend` (`python -m yt_dlp`). First transcript fetch for a video can take several seconds on a weak VPS; results are cached by YouTube `video_id`.

## Backend

```bash
cd apps/backend
uv sync
copy .env.example .env   # Windows; or: cp .env.example .env
uv run python -m alembic upgrade head
uv run python -m uvicorn english_learning_api.api.main:app --reload --host 127.0.0.1 --port 8000
```

> Windows: nếu `uv run uvicorn` báo `trampoline failed`, dùng `uv run python -m uvicorn` như trên.

- Health: `GET /api/v1/health`
- Transcript: `GET /api/v1/videos/{video_id}/transcript` → timed EN (+ VI if YouTube has `vi*` track)
- Sentence building: prefer YouTube **json3** word timestamps (`docs/research/youtube-caption-word-timestamps.md`). Tune `apps/backend/config/settings.yaml` → `transcript.max_gap_ms` / `max_duration_ms` / `max_chars` (or env `TRANSCRIPT_MAX_*`). Clear DB cache for a `video_id` after changing pipeline/settings.

Tests:

```bash
cd apps/backend
uv run python -m pytest -v
```

## Web

```bash
cd apps/web
pnpm install          # or: npx pnpm install
pnpm dev              # http://127.0.0.1:5173 — proxies /api/v1 → :8000
```

## Layout

```text
apps/backend/   FastAPI (api / application / domain / share)
apps/web/       Vite React TS
SRS/            Product + feature specs
.cursor/skills/vite-react-ts/
.agent-workflow/
```

## Secrets

Copy `apps/backend/.env.example` → `apps/backend/.env`. Never commit `.env`.

## Voice Coach — current development workflow

The owner-approved Voice Coach Blueprint overrides older voice design drafts. For the current LiveKit + Ollama + Edge TTS direction, enter through [docs/voice-coach/README.md](docs/voice-coach/README.md), then read [phase plan](docs/voice-coach/PHASE-PLAN.md), [task DAG](docs/voice-coach/TASK-DAG.DRAFT.md), [ADR draft](docs/voice-coach/ARCHITECTURE-ADR.DRAFT.md), and [SDLC/cleanup policy](docs/voice-coach/SDLC-AND-DOCS-POLICY.md). These are **planning artifacts**, not proof of completed implementation. Acceptance/architecture gates remain pending; do not deploy or claim physical voice tests passed.
