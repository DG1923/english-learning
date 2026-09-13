# Intent â€” EL-0-stack (project skeleton)

## Problem
Greenfield English shadowing app (YouTube). Need a runnable monorepo and team conventions before feature SRS/specs, so later work does not invent stack per ticket.

## Chosen direction
- **FE:** Vite + React + TypeScript + Tailwind + shadcn/ui in `apps/web`
- **BE:** Python FastAPI, uv, Alembic, clean architecture (`api` / `application` / `domain` / `share`), YAML settings + `.env` secrets in `apps/backend`
- **Skill:** project skill `.cursor/skills/vite-react-ts/` for FE conventions
- **SRS later:** `SRS/project.md` + `SRS/features/<feature>/spec_<feature>.md` â†’ issue tickets (not in this sliceâ€™s product logic)
- **Order:** scaffold runnable â†’ then feature SRS/specs (pronunciation scoring deferred)

## Deferred / out for now
- Shadowing UI, YouTube ingest, transcripts, mic/pronunciation scoring, vocabulary lists, auth
- Writing full feature SRS bodies (folder placeholder OK)
- Native mobile

## Success sketch
Dev can start API + web locally; hit a trivial API health/hello and see a minimal web shell. FE skill exists so agents scaffold UI the same way. No business feature required to call this done.
