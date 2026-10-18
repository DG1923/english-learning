# Monorepo Map

Workspace layout, dependency arrows, ownership boundaries, exact tool versions,
and the verification rule per area for `english-learning`. Router summary lives in
`AGENTS.md`; this file holds the detail.

## Members

| Path | Workspace | Stack | Status |
|------|-----------|-------|--------|
| `apps/backend` | pnpm `apps/*` + uv workspace member | Python 3.12, FastAPI, SQLAlchemy, Alembic, yt-dlp | Active |
| `apps/web` | pnpm `apps/*` | Vite, React, TypeScript, Tailwind | Active |
| `packages/shared-contracts` | pnpm `packages/*` | Node script (`check.mjs`), draft JSON schema | Active |
| `apps/animiz-clone` | reserved (not created) | — | Reserved slot; Animiz docs in progress |
| `libs/db` | uv workspace member (Python) | Python 3.12, SQLAlchemy, CRUD | New (Lock VOICE-1): shared DB lib used by multiple backends; pnpm ignores it (no `package.json`) |

- JS workspace globs: `pnpm-workspace.yaml` → `apps/*`, `packages/*`.
- Python workspace: `pyproject.toml` → `[tool.uv.workspace] members = ["apps/backend"]`,
  with a reserved `apps/*/api` glob noted for the future clone backend.
- The reserved `apps/animiz-clone` slot matches `apps/*`, so creating it will auto-join
  the JS workspace; it does not exist yet.

## Dependency / workspace arrows

```text
@repo/shared-contracts ──(build ordering)──▶ web#build     [explicit in turbo.json]
apps/web ──/api proxy──▶ apps/backend :8000                [dev runtime, vite.config.ts]
apps/backend                                            (uv workspace, no JS deps)
```

- Contract → web ordering is declared **only** in `turbo.json`:
  `web#build` has `dependsOn: ["@repo/shared-contracts#check"]`.
- It is **not** a `package.json` workspace dependency: `apps/web/package.json` does
  not list `@repo/shared-contracts`.
- The web dev server proxies `/api` → `http://127.0.0.1:8000` (`apps/web/vite.config.ts`).

## Ownership boundaries

- `apps/backend` — Python clean architecture (`api` → `application` → `domain`, `share`
  adapters). Layer/import rules are owned by `.agent-workflow/conventions.md`.
- `apps/web` — frontend only; talks to the backend over the `/api` proxy.
- `packages/shared-contracts` — shared contract/schema checks; no runtime coupling into web yet.
- `apps/animiz-clone` — reserved (not created); Animiz-specific design/spec lives in
  `docs/superpowers/specs/2026-10-17-animiz-clone-*.md` and plans in
  `docs/superpowers/plans/2026-10-17-animiz-clone-*.md`.
  `.agent-workflow/srs/mango-animate-handoff.md` is Mango Animate reference evidence
  only, not the Animiz SRS or proof of Animiz behavior.

## Exact versions / policies (from committed files)

| Item | Value | Source |
|------|-------|--------|
| Node (CI target) | 24 | `.github/workflows/verify.yml` |
| pnpm | 9.15.0 | root `package.json` `packageManager`; CI `pnpm/action-setup` |
| Turbo | 2.11.9 | root `package.json` devDependencies |
| Python (CI) | 3.12 | `.github/workflows/verify.yml` |
| Python (project) | `>=3.12` | root `pyproject.toml`, `apps/backend/pyproject.toml` |
| uv (CI) | `latest` | `.github/workflows/verify.yml` (`astral-sh/setup-uv`) |
| Root locks | `uv.lock`, `pnpm-lock.yaml` | repo root |

## Verification rules per affected area

| Area changed | Run |
|--------------|-----|
| `apps/backend` | `uv --directory apps/backend run --frozen --group dev pytest -q` (plus `uv lock --check` if deps changed) |
| `apps/web` | `corepack pnpm --filter web run build` / `run test` / `run lint` |
| `packages/shared-contracts` | `corepack pnpm --filter @repo/shared-contracts run check` |
| Any / unsure | `make check` (full gate) |

`make check` = `turbo run check` (JS) + `uv lock --check` + backend pytest.

## Affected-check behavior (CI)

`.github/workflows/verify.yml` runs on every push and PR:

- **Base ref selection.** `push` compares against `github.event.before`; `pull_request`
  compares against `github.event.pull_request.base.sha`. Each candidate is normalized
  to `git merge-base <candidate> HEAD` when resolvable, so an advanced base cannot
  widen the diff. If the candidate is empty, all-zero (new branch/tag), or
  unresolvable, `base_ref` is empty and the JS step runs a **full** `turbo run check`.
- **JS step.** With a base ref: `turbo run check --filter="...[<base_ref>]"`; otherwise
  full `turbo run check`.
- **Backend always runs.** `uv lock --check` and backend pytest run as explicit steps
  and are **never** filtered by the JS affected check; Turbo does not cover the Python
  workspace.
- **Local parity.** `make check` is the full gate; CI's JS side is incremental.

## Known caveats

- Root `pnpm dev` / `turbo run dev` does **not** work: `turbo.json` defines no `dev`
  task. Start apps directly with the commands printed by `init.sh`.
- The `check` task (i.e. `web#check` when scoped to web) is configured as an umbrella via
  `dependsOn: ["build", "test", "lint"]`, but `apps/web/package.json` defines **no**
  `check` script.
- Windows host: Turbo needs a `pnpm` binary on PATH; use the Corepack shim / `corepack
  pnpm` (Makefile wraps JS commands accordingly). CI runs hosted Ubuntu, which
  provisions pnpm on PATH.
