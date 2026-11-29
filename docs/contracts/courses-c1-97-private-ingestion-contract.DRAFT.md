# Courses #97 — private ingestion API/job/scheduler/recovery contract

**Status:** `AUDIT_AND_CONTRACT_ONLY__SYNTHETIC_BASELINE_OBSERVED__C1_NOT_PASS`
**Branch:** `voice-97` · **Authoring date:** 2026-11-29 · **One writer:** this workstream only.
**Integration base:** `f298bfd7c6fc0fb0df8e203385e28ce83dd19351` (head of `voice-97` at authoring; clean tree).
**Scope:** ticket 97, Courses-C1 scope — audit current routes/dependencies, real resource constraints, existing inference and persistence; record exact paths, observed baseline, and the synthetic-test surface. Define a **private** ingestion API / job / scheduler / recovery contract with tradeoffs and acceptance evidence.
**Non-claims / authorization:** no shared PostgreSQL, Auth or Voice changes; no dependency added; no real document uploaded; no deployment; no provider/credential/network call to a real service; no gate passed. **C1 is not PASS by this document.** All API behavior below is a proposed contract, not implemented code. Owner approval of the open decisions in §7 is required before any Executor work.

## 1. Authority and non-duplication

This report consumes, and does not redefine, the following records:

| Source (read-only) | What it owns | What this document does **not** do |
|---|---|---|
| `AGENTS.md`, `docs/monorepo-map.md` | workspace members, layer/import rules, verification commands (`make check`, backend pytest) | Change layout, deps, or the verification gate |
| `docs/superpowers/plans/2026-10-17-voice-agent-mvp.md` (§Global Constraints) | 3 vCPU / 2 GB / 100 GB / no GPU, one active session, $0 recurring | Re-budget hardware or approve concurrent heavy runs |
| `deploy/c1-postgres/README.md`, `compose.yaml`, `scripts/c1_pg_proof.py` (`f298bfd`, #91/#94) | isolated synthetic PostgreSQL proof; loopback-only, registered compose project, dump/restore | Cut over the store, open a real DB, or mark C1 PASS |
| `docs/contracts/s02-recovery-acceptance-protocol.DRAFT.md` | evidence tiers A–D, anti-bypass rules, recovery oracle vocabulary for S02 voice | Reuse its tier-C results (none exist) or import its thresholds into a new gate |
| `apps/backend/src/.../api/app.py`, `.../api/helpers/identity_deps.py` | route registration, verified principal, same-origin guard | Add routes, change auth, or mint identities |

Anti-bypass rules inherited and restated for this lane: a `200` is not `completed`; an empty extraction is not a success; a timeout stays in the attempted denominator (never `latency = 0`); no silent parser/provider/model swap; no raw learner document persisted; synthetic tier-A evidence is never relabelled as real-format or physical proof.

## 2. Audited exact paths (observed, not changed)

### 2.1 Routes and app wiring

| Path | Observation |
|---|---|
| `apps/backend/src/english_learning_api/api/app.py` | `create_app()` calls `init_db_schema()` (line 35), builds container (37), registers routers (61–74): health, auth, livekit, transcripts, translate, optionally vocabulary-catalog and review, shadowing-library, voice, xray. Startup runs `purge_expired_audio(...)` once (49). In-process single-session guard via `threading.Lock` (50–51). CORS allows `http://localhost:5173` (55–60). **No courses/ingestion router exists.** |
| `apps/backend/src/english_learning_api/api/main.py` | ASGI entry `app = create_app()`. |
| `apps/backend/src/english_learning_api/api/routers/v1/` | `auth_router`, `health_router`, `livekit_router`, `review_router`, `shadowing_library_router`, `transcripts_router`, `translate_router`, `vocabulary_catalog_router`, `voice_router`, `xray_router` (+ legacy flat modules). No ingestion module. |
| `apps/web/src/App.tsx` (lines 14–20, 93), `apps/web/src/components/app-nav.tsx`, `apps/web/vite.config.ts` (26–30) | Web has a placeholder `CoursesPage` and a `Courses` nav item; `/api/v1` proxies to `127.0.0.1:8000`. `docs/ui/LAYER1-89-S08-DASHBOARD.md:23` explicitly records "No real course/progress API exists in this branch." |

### 2.2 Dependencies (exact)

| Path | Observation |
|---|---|
| `apps/backend/pyproject.toml` (5–29) | FastAPI, uvicorn, pydantic-settings, PyYAML, SQLAlchemy, Alembic, `psycopg[binary]`, yt-dlp, requests, httpx, authlib, **python-multipart** (upload form parsing already available), edge-tts, langchain-openai, workspace `db`, fsrs, livekit-agents. Dev: pytest, g2p-en. **No PDF/PPTX parser** (no `pypdf`, `PyMuPDF/fitz`, `python-pptx`, `unstructured`). |
| `root pyproject.toml`, `pnpm-workspace.yaml`, `turbo.json`, `Makefile` (72–78) | uv workspace = `apps/backend` + `libs/db`; `make check` = `turbo run check` + `uv lock --check` + backend pytest. No job-queue dependency (no Celery/RQ/Redis). |
| `docker-compose.yml` (12–87) | Backend `DATABASE_URL=sqlite:////app/data/english_learning.db`; Ollama serving `${OLLAMA_MODEL:-qwen2.5:0.5b}`; LiveKit SFU; no GPU reserved. |

### 2.3 Real resource constraints

- `docs/superpowers/plans/2026-10-17-voice-agent-mvp.md:5,15–23,29`: **3 vCPU / 2 GB RAM / 100 GB SSD, no GPU, one box, one active session at a time, no concurrent heavy runs, $0 recurring cost.** Concurrent heavy work on 2 GB is an explicit OOM risk.
- `deploy/c1-postgres/compose.yaml:29,49` + README §1: C1 proof is **opt-in profile `c1-postgres`**, loopback `127.0.0.1:${C1_POSTGRES_PORT:-55432}:5432`, named isolated volume, pinned image digest, gitignored generated credentials. The proof refuses inherited overrides except `C1_POSTGRES_DB` and verifies compose project identity before connecting. It touched no demo ports, root compose stack, or shared database.
- Consequence for ingestion: one bounded in-process job at a time; no per-upload thread/process fan-out; no added resident service; parse/extract timeouts and page/byte caps are resource controls, not merely UX.

### 2.4 Existing inference (reuse seams)

| Path | Observation |
|---|---|
| `apps/backend/src/english_learning_api/domain/ai_ports.py` (64–65) | `LanguageModel.complete(prompt, system)` is the shared leaf port; `SpeechToText`/`TextToSpeech` are client/transport contracts. Reuse the port; do not create a second LLM seam. |
| `apps/backend/src/english_learning_api/infra/llm/llm_langchain.py` (8–83) | `LangChainLlm` wraps `ChatOpenAI`, normalizes `base_url` to `/v1`, `max_tokens=80`, `timeout=60`, `max_retries=2`, returns only `message.content`, raises on empty/invalid (maps to `AI_EMPTY`). Optional: `_build_llm` in `shared/dependencies.py:49–60` returns `None` when `LLM_API_URL` is empty. |
| `apps/backend/src/english_learning_api/shared/settings/settings.py` (33–49), `apps/backend/config/settings.yaml` (11–15) | `LLM_API_URL/MODEL/KEY`; all default empty → inference is optional by design. |
| `apps/backend/src/english_learning_api/infra/translate/translate_gtx.py` | External unofficial Google endpoint; network-dependent and rate-limited. **Not** part of a private, offline-safe ingestion path. |

### 2.5 Existing persistence (reuse patterns)

| Path | Observation |
|---|---|
| `apps/backend/src/english_learning_api/infra/db/db.py` (18–58) | Engine from `DATABASE_URL` (default `sqlite:///./english_learning.db`, `check_same_thread=False` for SQLite); `init_db_schema()` creates all tables from `Base` + optional `libs/db` Base; `reset_db_engine_for_tests()` gives in-memory `StaticPool` or a tmp SQLite file. |
| `apps/backend/src/english_learning_api/infra/db/models.py` | Tables: `videos`, `sentences`, `translation_cache`, `identity_owners/sessions/pending_logins`, `vocabulary_catalog`. **No course/ingestion tables.** |
| `apps/backend/alembic/versions/0001..0005` | Latest `0005_shadowing_cursor`; schema evolution is additive migrations, not ad-hoc DDL. |
| `apps/backend/src/english_learning_api/infra/db/shadowing_library_store.py` (1–434) | Reference owner-scoped store: owner is an injected verified `LibraryOwner`; every read/write is `owner_id`-scoped; `UNIQUE` natural keys make retries converge; FK cascade; UTC-normalized `DateTime`; guarded single `UPDATE` decides intent order atomically. This is the pattern a course-ingestion store should follow. |
| `apps/backend/src/english_learning_api/infra/audio/retention_job.py` + `audio_store.py` | Closest thing to a scheduler: a synchronous, best-effort `purge_expired()` (7-day, `./audio_store/sessions/**/*.webm`) invoked once at app startup. No background worker, lease, queue or retry framework exists to reuse. |

### 2.6 Fake learner IDs / synthetic identity harness

- `apps/backend/src/english_learning_api/api/helpers/identity_deps.py`: `get_current_principal` / `get_current_owner_id` derive `owner_id` from the verified session; `verify_same_origin` fails closed on cross-site/missing origin. Downstream routes must never read a caller-supplied owner.
- `apps/backend/tests/fixtures/local_issuer.py`: local OIDC issuer for synthetic accounts on free loopback ports.
- `apps/backend/tests/api/test_shadowing_library_http.py` (1–327): two synthetic accounts `a`/`b`, isolated tmp SQLite via `reset_db_engine_for_tests`, `owner_id` read from `/api/v1/auth/me`, caller `?owner_id=` ignored (150–169), 401/404/422 guards, and a threaded inverted-arrival test (236–281). This is the exact harness for "fake learner IDs" ingestion tests.
- `apps/backend/tests/infra/db/test_shadowing_library_store.py`, `tests/test_identity_flow.py`, `tests/test_identity_concurrency.py`: store-level owner isolation and concurrency patterns.

## 3. Observed baseline (commands actually run)

| Command | Observed result |
|---|---|
| `uv --version` | `uv 0.11.9 (7829a03b6 2026-05-05 x86_64-pc-windows-msvc)` |
| `python --version` (host) | `Python 3.14.4`; uv-created venv used **CPython 3.13.13** (project requires `>=3.12`) |
| `git --version` | `git version 2.53.0.windows.3` |
| `uv --directory apps/backend run --frozen --group dev pytest -q` | **376 passed, 4 warnings in 86.15s (0:01:26)**; 131 packages installed into a fresh `.venv` (first run). Warnings: starlette `anyio.abc.BlockingPortal` deprecation; `g2p_en` invalid escape `\-`; SQLAlchemy deprecated SQLite datetime adapter (twice). |
| `git status --short` after the run | empty — synthetic SQLite/CWD artifacts are gitignored; tree stayed clean. |

**Not run (deliberately, scope/authorization):** `make check` (JS/Turbo side), the WSL Docker C1 PostgreSQL proof, any real OIDC/vendor/provider call, any real document upload, any deployment, any physical voice/device test. These are separate gates and are not claimed here.

## 4. Which tests can run with synthetic PDF/PPTX and fake learner IDs

**Honest current state: zero ingestion tests exist and no parser dependency exists.** With no PDF/PPTX parser installed, synthetic bytes can exercise guards and the job state machine through an injected `DocumentParser` port, but real text extraction cannot be proven without an owner-approved dependency decision (§7, O1). The following are the *runnable* surfaces:

| Surface / test | Now (baseline) | With synthetic PDF/PPTX bytes + fake IDs (contract stage) |
|---|---|---|
| `uv --directory apps/backend run --frozen --group dev pytest -q` | 376 passed (observed) | Regression guard; must stay ≥ 376 after new slices |
| `tests/api/test_shadowing_library_http.py`, `tests/test_identity_flow.py`, `tests/test_identity_concurrency.py` | Pass; local issuer + two fake accounts + isolated SQLite | Reuse verbatim as the owner-isolation and 401/404/422 template for ingestion HTTP tests |
| `tests/infra/db/test_shadowing_library_store.py` | Pass; tmp/in-memory SQLite, injected owner, UNIQUE retry convergence | Reuse as the store-test template (owner-scoped rows, retry, FK) |
| New `tests/domain/courses/test_ingestion_service.py`, `tests/application/test_ingestion_application.py` | Do not exist | Runnable with fake parser, fake `LanguageModel`, in-test synthetic bytes and fake `owner_id` (`own-c1-a`, `own-c1-b`); no network, no real docs |
| New `tests/api/test_courses_ingestion_http.py` | Does not exist | Runnable via `TestClient` + `local_issuer` + tmp SQLite; synthetic multipart upload; fake IDs from `/auth/me` |
| New `tests/infra/courses/test_ingestion_job_store.py`, `.../test_scheduler.py` | Do not exist | Runnable with in-memory/tmp SQLite, forced lease expiry and simulated crash/restart; no external service |
| Real-document / real-format coverage, real OIDC, shared PostgreSQL, provider calls, deployment | Not runnable/authorized | **Out of scope** for #97; requires separate owner approval |

## 5. Private ingestion contract (proposed, not implemented)

All routes are private: verified principal from `identity_deps` (never a caller `owner_id`), `verify_same_origin` on state changes, identity-off deployments fail closed with 401 (consistent with `api/app.py:70–72`). Prefix `/api/v1/courses/...`; web `/courses` stays an honest placeholder until an approved UI slice.

### 5.1 API

| Route | Contract |
|---|---|
| `POST /api/v1/courses/ingestions` | multipart: `file` (PDF/PPTX synthetic in tests), `client_request_id` (opaque idempotency key), optional `title`. Owner derived from principal. `201` + `{job_id, state: "queued"}`; `200` + same `job_id` for an exact replay of `(owner, content_sha256, client_request_id)`; `409` retryable `admission_busy`; `422` for oversize / too many pages / unsupported type / empty payload; `401` unauthenticated or cross-site. |
| `GET /api/v1/courses/ingestions/{job_id}` | Owner-scoped; `404` for another owner's job; body = `{state, failure_reason?, attempts, created_at, updated_at, counters}` with no raw bytes. |
| `GET /api/v1/courses/ingestions/{job_id}/items` | Owner-scoped extracted text slices / lesson candidates only; `404` unless `completed`. No file path, no raw document. |
| `POST /api/v1/courses/ingestions/{job_id}/retry` | Allowed only from `failed`/`cancelled`; bounded attempts; returns the same `job_id` (no duplicate row). |
| `DELETE /api/v1/courses/ingestions/{job_id}` | Cancel; fences any in-flight step; terminal `cancelled`; audit row retained, raw temp file removed. |

### 5.2 Job

- **Identity:** `job_id` (UUID) + natural key `UNIQUE(owner_id, content_sha256)`; `client_request_id` recorded for replay; `lease_token`/`lease_epoch` for fencing.
- **State machine:** `queued → parsing → extracting → persisting → completed`, with `failed | cancelled` terminal except bounded `retry`. Every transition is one guarded `UPDATE`; a stale lease cannot write.
- **Steps:** parse to per-page/slide text → normalize (text only) → persist owner-scoped rows in **one transaction** (no half-persisted lessons). Raw bytes exist only as a temp file during the request/job and are removed in `finally`; no raw-document column, path or retention.
- **Typed failures:** `invalid_format`, `too_large`, `too_many_pages`, `parse_timeout`, `extraction_empty`, `admission_busy`, `persistence_error`, `cancelled`, `internal`. Empty output never becomes `completed`.
- **Idempotency:** retries converge on the UNIQUE key (pattern from `shadowing_library_store.save_video`); an exact retry does not create a second job or duplicate items.

### 5.3 Scheduler

- One **in-process, single-active-job** worker started in the app lifespan, mirroring the existing one-active-session guard and the 3 vCPU/2 GB ceiling. No Celery/Redis/new service; claim via guarded `UPDATE ... WHERE state='queued' AND lease expired`, with wake-on-enqueue plus slow poll.
- Bounded admission: max upload bytes, max pages/slides, per-job parse timeout, bounded attempts, bounded list page size. Over capacity → `409 admission_busy` (retryable), never a silently dropped job or unbounded queue.
- No per-request thread/process fan-out; DB sessions come from the existing shared factory. Inference, if used at all, is the optional injected `LanguageModel` port — never a hard dependency.

### 5.4 Recovery

- **Crash:** job remains non-terminal; a startup recovery scan (synchronous, like `purge_expired_audio`) resets expired leases and re-queues once; attempts bounded. A stale lease cannot re-enter or duplicate writes.
- **Partial output:** discarded on retry; only the single final transaction commits items. A completed job is immutable.
- **Cancel/failure:** retain audit row (owner, sha256, reason, timestamps); delete temp bytes; no raw document and no caller-supplied owner stored.
- **Accounting:** failures/timeouts stay in the attempted denominator; no `latency = 0`, no retry-until-green, no silent provider/parser/model swap. Deterministic tier-A synthetic fixtures prove only ordering/idempotency/recovery algebra.

## 6. Tradeoffs

| Decision | Chosen | Why / cost |
|---|---|---|
| Scheduler | in-process single job, guarded DB claim | No new dependency, fits 2 GB and one-active-session rule; cost: single host, no scale-out — revisit only on owner decision |
| Extraction | injected `DocumentParser` port + synthetic bytes now | Reuses existing seam; no dependency added in #97; cost: no real-format proof until O1 is approved |
| Inference | existing `LanguageModel` port, optional | Reuse over new SDK; keeps offline-safe; cost: no quality evidence from synthetic tests |
| Store | isolated SQLite owner-scoped patterns | No shared PostgreSQL/Auth change, C1 #91 proof stays isolated; cost: no cross-host durability claim; cutover is a separate gate |
| Fixtures | synthetic PDF/PPTX + local issuer fake IDs | Reproducible, no real learner data; cost: cannot show real-world format coverage (tier A only) |
| Auth | fail-closed verified principal + same-origin | Consistent with current code; cost: fake IDs are test-only, never production |

## 7. Open decisions (owner; none resolved here)

- **O1** parser library choice for real PDF/PPTX (dependency change — explicitly out of scope for #97).
- **O2** real-document evidence tier (tier B) and format corpus; not authorized here.
- **O3** shared PostgreSQL cutover (C1 #91/#94 proved isolated migration/restore only; C1 not PASS).
- **O4** auth integration approval for any new private route group (no Auth changes here).
- **O5** numeric admission/resource thresholds (bytes, pages, timeout, attempts) and any concurrency change on the 2 GB box.
- **O6** retention/audit policy for ingestion metadata (no raw document; exact days undecided).

## 8. Acceptance evidence (defined, NOT RUN)

For a future owner-approved Executor; passing requires running and recording all of:

1. `uv --directory apps/backend run --frozen --group dev pytest -q -k courses_ingestion` — idempotent replay, two-owner isolation, 401/404/422 guards, typed empty/invalid/oversize, crash/restart resume with no duplicate items, cancel terminal, no raw bytes left on disk.
2. `uv --directory apps/backend run --frozen --group dev pytest -q` — full suite ≥ 376 baseline (no regression).
3. `uv lock --check` — no dependency drift (no dependency may be added in #97).
4. `git diff --check` and `git status --short` — clean, only intended files changed.
5. Synthetic tier classification: results are tier A (deterministic fixtures/fake IDs) and must not be reported as real-format, physical, shared-Postgres or deployment proof.

**Current state for these acceptance items: NOT RUN. Gates T/R/P/E/V for this lane remain independent and unpassed; C1 is not PASS.** Authoring this contract grants no implementation or deployment authorization.
