# Courses #100 — migration 0007, real adapters and default-off lifecycle

**Status:** `ISOLATED_PG_HTTP_INTEGRATION_PASS__GATES_UNCHANGED`
**Baseline:** rebased from `c242cfe` onto `origin/feature/livekit-web-integration`
`0fdac44` (#103 migration `0006`, #105 voice recovery) with a clean tree.
**Scope:** next sequential Alembic revision, pinned real PDF/PPTX adapters, smallest
default-off worker lifecycle, and an isolated WSL PostgreSQL HTTP proof on real
synthetic documents. **Non-claims:** no demo/shared/live DB, real learner document,
OCR, model/provider call, shared production flag change, release, PR, deploy or C1
gate change.

## 1. What changed

| Concern | Change |
|---|---|
| Migration | `0007_courses_ingestion.py`, `down_revision=0006_local_account_identity`, creates `courses_ingestion_jobs` and `courses_ingestion_items` with `if_not_exists`/`if_exists` so startup `create_all` and Alembic coexist. Downgrade drops exactly those two tables. Head confirmed `0006` before authoring. |
| Dependencies | `pypdf==7.2.0` and `python-pptx==1.0.2` pinned from the #97 evaluation into `apps/backend/pyproject.toml`; root `uv.lock` regenerated (140 packages). No other dependency changed. |
| Real adapters | `infra/courses/{pdf_parser,pptx_parser,real_document_parser}.py`: magic-byte dispatch, page/slide ordered text, typed `invalid_format` / `extraction_empty`, no OCR, no model call, no file/network I/O. |
| Mode | `CoursesSetting.parser_mode` defaults to `synthetic` (marker-only); `real` is opt-in via `COURSES_PARSER_MODE=real`. `poll_seconds` and `lease_seconds` are bounded settings. No existing flag default changed. |
| Lifecycle | `application/courses_worker_loop.py` is built by the composition root but started only from the app lifespan when `COURSES_ENABLED=true`: one startup recovery scan, then bounded single-active passes. Flag off ⇒ no route, no thread. |
| HTTP | Added `POST /api/v1/courses/ingestions/{job_id}/retry` for bounded retry of `failed`/`cancelled` jobs; completed jobs stay immutable (`409`). |
| Test fix | #103's `test_0006_is_additive_and_reversible` now upgrades to `0006_local_account_identity` explicitly instead of `head`, so adding 0007 does not change what that test asserts. |

## 2. Evidence

- `uv --directory apps/backend run --frozen --group dev pytest -q` → **423 passed, 5
  skipped, 6 warnings in 29.69s** (5 skipped are the already-skipped #103 PG tests).
- `uv lock --check` → `Resolved 140 packages in 2ms`; `git diff --check` clean.
- `make check` → PASS: turbo `check` 4/4 tasks (web 181 tests, build, lint warnings only),
  `uv lock --check` `Resolved 140 packages`, backend `423 passed, 5 skipped`. The first
  attempt failed only because JS dependencies were not installed; `corepack pnpm install
  --frozen-lockfile` then `make check` passed.
- Alembic on the isolated PG project: `heads` before 0007 = `0006_local_account_identity`;
  `upgrade head` → `0007_courses_ingestion (head)`; `downgrade 0006_local_account_identity`
  → `0006_local_account_identity`; `upgrade head` → `0007_courses_ingestion (head)`.
- Isolated HTTP driver: `pdf_ready=completed`, `pptx_ready=completed` with ordered items,
  `malformed_reason=invalid_format`, `retry_attempts=2`, `capped_retry_status=409`,
  `restart_ready=completed`, `restart_items` exactly once, `staged_after_terminal=0`,
  `ALL PASS`. Full transcription in `research/voice-100/courses-c1/EVIDENCE-PG-HTTP.md`.

## 3. Findings closed during integration

1. #103's 0006 test assumed 0006 was `head`; pinned to the explicit revision.
2. On PostgreSQL, item INSERTs flushed after the guarded job UPDATE blocked on the
   parent-row FK key-share lock. `finish()` now flushes children before the UPDATE;
   SQLite and PG both pass.
3. Restart recovery requires lease expiry; the isolated run uses
   `COURSES_LEASE_SECONDS=2` and waits 3s. Production default remains 60s.

## 4. Remaining integration needs / known limits

- Real-format corpus, OCR, encrypted/scanned files, layout edge cases and capacity on
  the 3 vCPU / 2 GB target are unproven (O1/O2 open until owner approval).
- No cancel/items HTTP routes, no wake-on-enqueue (poll only), no multi-host scheduler,
  no retention/audit policy (O6), no cutover (O3). These remain separate gates.
- The isolated PG project is a uniquely named loopback proof, not a shared service;
  `C1` is not PASS by this work.
