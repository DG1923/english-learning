# Review â€” EL-0-stack

Diff: greenfield (no git yet) â€” full tree vs empty, mapped to approved spec `.agent-workflow/specs/2026-09-13-EL-0-stack.md`

## Bug

No significant issues found in the reviewed changes.

Walked: crash/IO (`load_settings` resolves `apps/backend` and loads YAML under editable install), health status/default, new `/health` path covered by pytest, no secret commit (`.env` absent; `.env.example` placeholders only), no concurrent hunks.

## Performance

No performance leaks found in the diff.

(Skeleton: one health handler, one mount fetch â€” no Bound-worthy loop/batch path.)

## Spec

- [x] `apps/backend` starts with uv; health endpoint returns success â€” **evidenced** (`uv run pytest` PASS; `curl :8000/health` â†’ `{"status":"ok"}`)
- [x] `apps/web` starts with Vite; shell page visible â€” **evidenced** (Vite up; `curl :5173/api/health` â†’ `{"status":"ok"}`; `pnpm build` earlier PASS)
- [x] Clean-arch folders exist under API; Alembic configured â€” **evidenced** (`application`/`domain`/`share` present; `alembic current` â†’ `0001_baseline (head)`)
- [x] `.cursor/skills/vite-react-ts/` documents Vite+React+TS+shadcn conventions â€” **evidenced** (skill file present)
- [x] `SRS/` tree stubs exist as agreed â€” **evidenced** (`SRS/project.md` + three feature `.gitkeep`s)
- [x] Root README states how to run both apps â€” **evidenced** (uvicorn + pnpm commands)
- [x] Security/Perf line satisfied â€” **evidenced** (`.env` gitignored + `.env.example`; Perf Non-goal)

- Impacted / OOS: none â€” no YouTube/shadowing/mic/vocab/auth in tree

## Standards

## Standard: unused declared dependency / ponytail
**File:** `E:\idea\english-learning\apps\backend\pyproject.toml` (dep `pydantic-settings>=2.6`)
**Rule:** ponytail â€” ship only what Done when needs
**Problem:** `pydantic-settings` is listed and locked but never imported under `apps/backend/src/` (settings use plain PyYAML + `os.getenv`).
**Evidence:** grep `pydantic_settings|BaseSettings` in `apps/backend/src` â†’ no matches; `load.py` uses `yaml` only
**Suggested:** drop the dependency from `pyproject.toml` / refresh lock until a typed Settings model is actually used (do not implement in this review)

## Decisions

P0: none  
P1: drop unused `pydantic-settings` now, or leave until first real settings model? User accept?

## Next (per your ask)

1. You read this review  
2. Then OK conventions write (held until you say so)  
3. `git init` + push `main` â€” **need your remote URL** (or `owner/repo` for `gh`)
