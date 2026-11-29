# Courses #100 — bounded durable claim/retry and extraction processing

**Status:** `SYNTHETIC_WORKER_CHECKS_PASS__PRODUCTION_INTEGRATION_PENDING`
**Branch:** `voice-100` · **Baseline:** `d74c22c` (Layer 2 default-off upload/job-read).
**Scope:** fenced claim, bounded retry, transactional extraction persistence, restart
recovery, owner scope and terminal staging cleanup for uploads already staged by the
verified API. **Non-claims:** no Alembic revision, no `uv.lock`/`pyproject` change,
no worker process/scheduler loop, no real document or provider call, no flag default
change, no release/PR and no C1 PASS.

## 1. Durable steps (repo-mapped store)

| Step | Behavior |
|---|---|
| Claim | Guarded `UPDATE` of the oldest `queued` row with an expired/absent lease; sets `state=processing`, `lease_token`, `lease_expires_at` and increments `attempts`. At the attempt cap the claim marks `failed(attempts_exhausted)` and returns nothing. |
| Read | Owner-scoped staged bytes are read only when their SHA-256 matches the recorded hash; missing or altered bytes raise `staging_missing` and never reach the parser. |
| Finish | `DELETE` old items + `INSERT` ordered items + completion `UPDATE` in one transaction, all guarded by `job_id + owner_id + state=processing + lease_token`. A stale lease cannot write. |
| Fail | Typed reasons (`invalid_format`, `extraction_empty`, `too_many_items`, `staging_missing`, `attempts_exhausted`) release the lease; retryable failures keep staged bytes. |
| Recover | Expired `processing` leases are requeued only if staged bytes still hash-match; otherwise the job fails closed with `staging_missing`. Requeued jobs reuse the same bytes and hash — no re-upload or parser/model swap. |
| Retry | Only `failed`/`cancelled` jobs under the attempt cap return to `queued` with the same `job_id`; completed jobs are immutable. |
| Cleanup | Staging is deleted for `completed`, `cancelled` and terminal `failed` (cap or `staging_missing`); retryable failures keep bytes. |

New tables are registered on the shared declarative Base and created by local
`create_all` in isolated test databases. No Alembic revision is added: Auth #95 owns
`0006` and the durable production migration remains a separate step.

## 2. Ports and boundaries

- `domain/courses/ports.py` adds `DocumentParser.extract(raw) -> tuple[str, ...]` and
  the fenced store methods; the domain imports no framework, DB or file I/O.
- `application/courses_ingestion_worker_application.py` holds the one-active-job guard,
  orchestrates claim → hash-verified read → parse → finish/fail and translates store
  failures. It never constructs a parser or store.
- `infra/courses/synthetic_parser.py` implements the port with labelled `SYNTH-FIXTURE-*`
  markers only; no document-format library is imported by production code.
- `shared/dependencies.py` builds one store shared by the API application and worker and
  injects the synthetic parser. `api/app.py` only exposes the objects; no loop starts.

## 3. Exact evidence

```
$ uv --directory apps/backend run --frozen --group dev pytest -q tests/application/test_courses_ingestion_worker.py
6 passed in 1.57s
$ uv --directory apps/backend run --frozen --group dev pytest -q tests/api/test_courses_ingestion_http.py tests/application/test_courses_ingestion_worker.py
13 passed, 1 warning in 7.71s
$ uv --directory apps/backend run --frozen --group dev pytest -q
389 passed, 3 warnings in 33.62s
$ uv lock --check
Resolved 134 packages in 3ms
$ git diff --check
(no whitespace errors)
$ & "<scratch-env>/Scripts/python.exe" research/voice-100/courses-c1/run_parser_port_spike.py
... pdf_order_matches=True pptx_order_matches=True empty_pdf=extraction_empty invalid_bytes=invalid_format
ALL PASS
```

Worker checks prove: bounded one-active claim (re-entrant pass reports `busy`), item output
written exactly once, lease recovery after a simulated restart with no duplicate items,
missing/tampered bytes failing closed, capped retry with terminal cleanup, cross-owner reads
and retries returning empty/`None`, and stale-lease writes rejected. HTTP checks prove the
job-read response advances from `queued` to `completed` only after the worker runs.
The pinned-parser check ran in the #97 throwaway env with `pypdf==7.2.0` and
`python-pptx==1.0.2`; `uv.lock` stayed unchanged.

## 4. Remaining integration needs

- Durable Alembic migration for the two courses tables after Auth #95 releases `0006`.
- Owner decision O1 plus locked parser dependency and a real-format adapter to replace
  the injected synthetic port; tier-B evidence remains a separate gate.
- Lifecycle wiring (startup recovery scan, bounded single-active poll/wake) and any
  retry/cancel/items HTTP routes; this slice deliberately starts no process or loop.
- Retention/audit policy (O6) and capacity thresholds on the 3 vCPU / 2 GB target.
