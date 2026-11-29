# Courses #100 — isolated PostgreSQL HTTP integration evidence

**Status:** `ISOLATED_PG_HTTP_PASS__SYNTHETIC_DOCUMENTS__NO_C1_GATE`
**Instance:** uniquely named loopback WSL compose project `c1-100-l3-8d41`, host
`127.0.0.1:55439`, volume `c1-100-l3-8d41`, database `c1_100_l3_db`. Credentials are
generated into gitignored `deploy/c1-postgres/.env` and never printed or committed.
No demo DB, root compose stack, shared/live PostgreSQL, real document or provider.

## 1. Commands (repository root; WSL commands prefixed with `wsl.exe --`)

```powershell
git fetch --all --prune
git rebase origin/feature/livekit-web-integration        # onto 0fdac44 (#103 + #105)
$env:DATABASE_URL = "sqlite:///<temp>/c100-head-check.sqlite"; uv --directory apps/backend run alembic heads
# -> 0006_local_account_identity (head) BEFORE this slice
uv --directory apps/backend run --frozen python ../../deploy/c1-postgres/scripts/c1_pg_proof.py init-env
# then set project/port/volume/user/db to the unique values above (LF, UTF-8 no BOM)
wsl.exe -- bash -lc 'cd /mnt/e/idea/english-learning/courses-upload && docker compose -f deploy/c1-postgres/compose.yaml --env-file deploy/c1-postgres/.env --project-name c1-100-l3-8d41 --profile c1-postgres up -d --wait'
uv --directory apps/backend run --frozen python ../../deploy/c1-postgres/scripts/c1_pg_proof.py check-target
uv --directory apps/backend run alembic upgrade head
uv --directory apps/backend run alembic downgrade 0006_local_account_identity
uv --directory apps/backend run alembic upgrade head
uv --directory apps/backend run --frozen python ../../research/voice-100/courses-c1/run_pg_http_integration.py
```

`DATABASE_URL` for the Alembic calls was built from the gitignored `.env` in the same
shell (password URL-quoted); it is never written to a tracked file.

## 2. Migration evidence (exact observed output)

```
0006_local_account_identity (head)                       # alembic heads before 0007
INFO  [alembic.runtime.migration] Running upgrade 0005_shadowing_cursor -> 0006_local_account_identity
INFO  [alembic.runtime.migration] Running upgrade 0006_local_account_identity -> 0007_courses_ingestion
0007_courses_ingestion (head)
INFO  [alembic.runtime.migration] Running downgrade 0007_courses_ingestion -> 0006_local_account_identity
0006_local_account_identity
INFO  [alembic.runtime.migration] Running upgrade 0006_local_account_identity -> 0007_courses_ingestion
0007_courses_ingestion (head)
```

`check-target` output:

```
isolated target OK (no PostgreSQL connection attempted): host=127.0.0.1 port=55439 database=c1_100_l3_db volume=c1-100-l3-8d41
compose identity verified: project=c1-100-l3-8d41 service=postgres container=c1-100-l3-8d41-postgres-1 state=running published=127.0.0.1:55439->5432/tcp
```

## 3. HTTP driver output (verbatim)

```
phase=pdf_upload_ready
phase=malformed_retry
phase=restart_recovery
pg_project=c1-100-l3-8d41
pg_port=55439
pdf_ready=completed
pdf_items=['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'PDF-LINE-A', 'PDF-LINE-B']
pptx_ready=completed
pptx_items=['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'PPTX-LINE-A', 'PPTX-LINE-B']
malformed_reason=invalid_format
retry_attempts=2
capped_retry_status=409
restart_ready=completed
restart_items=['RESTART-HEADER', 'RESTART-SLIDE-001', 'RESTART-LINE']
staged_after_terminal=0
ALL PASS
```

Exit code 0. Two fake OIDC owners uploaded real synthetic PDF/PPTX bytes generated
by the #97 spike generators; the enabled default-off worker loop advanced both jobs
to `completed` (ready) without a manual DB edit. Owner B got `404` for owner A's job,
and item reads were owner-scoped. A malformed upload aborted with `invalid_format`,
the retry route requeued once, the second failure hit the attempt cap and a further
retry returned `409`. A crashed lease was recovered on the next app start and the
job completed with exactly one item set. Terminal staging was removed.

## 4. Findings and fixes during this run

- Adding revision 0007 made #103's `test_0006_is_additive_and_reversible` (which
  upgraded to `head`) observe the new courses tables. The test now upgrades to
  `0006_local_account_identity` explicitly; it still checks 0006 in isolation.
- On PostgreSQL the worker blocked while flushing item INSERTs **after** the
  guarded job UPDATE (FK key-share lock ordering). `SqliteCoursesIngestionStore.finish`
  now flushes children before the parent UPDATE; both SQLite and PG suites pass.
- Restart recovery needs the lease to expire. The isolated run sets
  `COURSES_LEASE_SECONDS=2` and waits 3s before restart; production default is 60s.

## 5. Boundaries and limits

- Synthetic digitally-born documents only; no OCR, scanned image, real learner file,
  provider/model call, demo DB, live service or shared production flag change.
- `COURSES_ENABLED` remains false by default; the worker thread starts only inside
  the app lifespan when explicitly enabled. `COURSES_PARSER_MODE` defaults to
  `synthetic`; this isolated run opted into `real` with pinned `pypdf==7.2.0` and
  `python-pptx==1.0.2`.
- One isolated loopback instance, one host, small documents. This is not a capacity,
  latency, retention (O6), real-format corpus (O2) or cutover (O3) PASS. C1 unchanged.
