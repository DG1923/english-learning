# Courses #100 — default-off authenticated upload/job-read slice

**Status:** `SYNTHETIC_INTEGRATION_CHECKS_PASS__PRODUCTION_INTEGRATION_PENDING`
**Branch:** `voice-100` · **Baseline:** `68d77fe` (#99 recorded the merged #97 contract/fixture artifacts).
**Scope:** smallest private slice — verified-OIDC upload, owner-scoped job read, transactional
per-owner dedup, bounded owner-scoped staging and fresh synthetic integration checks.
**Non-claims:** no Alembic revision, no dependency/lockfile change, no demo DB, no real
document, no parser/provider/network call, no worker, no release, no PR, no change to any
existing flag default. This commit does not make C1 PASS.

## 1. What is wired

| Concern | Location | Behavior |
|---|---|---|
| Flag | `shared/settings/courses.py`, `api/app.py` | New `CoursesSetting.enabled = False`; both routes are absent until `COURSES_ENABLED=true`. |
| HTTP | `api/routers/v1/courses_ingestion_router.py`, `api/models/courses_ingestion.py` | `POST /api/v1/courses/ingestions` (multipart `file`, `client_request_id`, optional `title`) → `201 {job_id,state:"queued",replayed:false}`, `200` on exact replay; `GET /api/v1/courses/ingestions/{job_id}` → owner-scoped status. Both use the #72 verified principal; state changes require `verify_same_origin`. |
| Application | `application/courses_ingestion_application.py` | Validates empty/oversize bytes, opaque id and title; computes SHA-256; translates domain failures to `ValidationException` / `ConflictException` / `InfrastructureException`; never knows a worker or parser. |
| Domain | `domain/courses/{models,ports,__init__}.py` | Frozen `CourseOwner` / `IngestionJob`, stable id/key validators, typed errors and the narrow `IngestionStore` port. No framework, DB or file I/O. |
| Store | `infra/db/courses_ingestion_store.py` | `CoursesIngestionJobRow` mapped on the shared declarative Base; `UNIQUE(owner_id, content_sha256)`; atomically staged `<root>/<owner>/<job_id>.bin`; every query scoped by owner. |
| Wiring | `shared/dependencies.py`, `api/helpers/exception_handler.py`, `infra/db/db.py` | Composition root builds store → application; `ConflictException` maps to `409`; local schema setup imports the new module so `create_all` builds the table in isolated test DBs. |

## 2. Dedup and bounds

- A replay is decided by `UNIQUE(owner_id, content_sha256)`. A concurrent loser rolls back,
  deletes its own staged file and returns the committed winner — one job row, one staged
  file, no duplicate items (no item rows exist in this slice).
- Bytes are staged with a temp-file + atomic replace **before** the `queued` row is
  committed. `max_doc_bytes` (422) and `max_staged_per_owner` (409 `admission_busy`) are
  injected from `CoursesSetting`; no raw bytes enter SQLite and no caller-supplied owner
  reaches a path.
- Job ids are 32 lowercase hex characters; the owner id is path-safe and always derived
  from the verified principal. Other owners' ids read as `404`.

## 3. Exact evidence

All commands run from the repository root with `uv 0.11.9`, backend venv `CPython 3.13.13`.

```
$ uv --directory apps/backend run --frozen --group dev pytest -q tests/api/test_courses_ingestion_http.py
......                                                                   [100%]
6 passed, 1 warning in 6.81s
$ uv --directory apps/backend run --frozen --group dev pytest -q
382 passed, 3 warnings in 29.08s
$ uv lock --check
Resolved 134 packages in 31ms
$ git diff --check
(no output)
```

The six new tests cover: default-off route absence; queued-before-extraction with hash-matched
staged bytes and no worker; two fake OIDC owners with cross-read `404`; invalid empty,
oversize, wrong-suffix, malformed-key/title and malformed-job-id inputs admitting no job;
two simultaneous duplicate uploads converging on one row and one staged file; and the
per-owner staging cap returning `409 admission_busy`. Warnings are dependency deprecations
only (starlette/anyio, SQLAlchemy SQLite datetime adapter).

## 4. Next integration step (after #95)

Auth #95 owns Alembic revision `0006` and `uv.lock`; this commit intentionally adds neither
a competing migration nor a dependency change. The table is present only through local
`create_all` on the shared Base. After #95 merges, add the durable Alembic revision for the
courses tables, lock any parser dependency with owner decision O1, wire the single-active
in-process worker (claim/lease/recovery, extraction and item persistence) and gather
real-format tier-B evidence under a separate owner gate. No such step is authorized or
claimed here.
