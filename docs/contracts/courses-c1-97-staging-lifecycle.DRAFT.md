# Courses #97 — bounded owner-scoped durable staging lifecycle (fixture evidence)

**Status:** `RUNNABLE_SYNTHETIC_FIXTURE__EVIDENCE_RECORDED__C1_NOT_PASS`
**Branch:** `voice-97` · **Authoring date:** 2026-11-29 · **One writer:** this workstream only.
**Companion contract:** `docs/contracts/courses-c1-97-private-ingestion-contract.DRAFT.md` (commit `1233296`).
**Artifacts:** `research/voice-97/courses-c1/ingestion_fixture.py`, `research/voice-97/courses-c1/test_ingestion_fixture.py`, this file.
**Non-claims:** no routes wired, no dependency added, no Auth/PostgreSQL/demo-DB change, no real PDF/PPTX parsing or upload, no network/provider call, no deploy. The adapter recognises only `SYNTH-FIXTURE-*` byte markers and is **not** a document parser. C1 is not PASS; no gate is granted by this evidence.

## 1. Contract tension and its resolution

**Tension.** §5.1 of the private contract says the API returns `201 {state: "queued"}` immediately, while §5.4 says a restarted worker must resume from retained input. Those are incompatible unless the input is durable *before* the response and the parsed result is committed *after* processing.

**Resolution (fixture semantics only).** One atomic, owner-scoped staging write happens before the job row is visible; the staged bytes plus their recorded SHA-256 are the sole resume source. A claim holds a lease; a crashed worker leaves the job non-terminal with staged bytes intact. Recovery requeues only when the staged bytes still exist and hash-match, then deletes staging once the job is terminal. The API never waits for extraction; the worker never re-uploads input to retry or resume. This is a **scratch/temporary** lifecycle — it deliberately does not choose a production retention period.

## 2. Bounded owner-scoped durable staging lifecycle

| Phase | Behavior in the fixture | Bound / failure |
|---|---|---|
| Stage before return | `staging/<fake-owner>/<job_id>.bin` written via temp file + atomic replace; SHA-256 stored in the job row; then `state=queued` returned | `MAX_DOC_BYTES=4096`, `MAX_STAGED_PER_OWNER=2`; violations → `too_large` / `admission_busy` with **no job row** |
| Owner scope | Every path and DB lookup is keyed by `FakeOwner` (`own-c1-a`, `own-c1-b` only) | Cross-owner DB read → `InvalidOwner`; cross-owner staged read → `StagingMissing`; no traversal (job id must be 32 hex chars) |
| Claim / process | One active job per worker (`claim_only` refuses a second claim); lease token + manual-clock expiry (`LEASE_SECONDS=60`) fence stale writes | `MAX_ATTEMPTS=2`; attempts exhausted at claim → `failed(attempts_exhausted)`, no adapter call |
| Crash / restart | `abandon()` drops the in-memory claim but keeps DB lease; a fresh worker sharing scratch root + SQLite calls `recover()` after deterministic clock advance | `processing` jobs requeued only if staged bytes exist **and** SHA matches; otherwise `failed(staging_missing)` — never a silent success |
| Retry | A retryable failure (`invalid_format`, attempts < cap) keeps staged bytes in place; retry re-reads them, no re-upload | Capped attempts prevent unbounded requeue; fault-injection hook proves the claim-time exhaustion fence |
| Terminal deletion | `cleanup_terminal_staging()` removes bytes for `completed`, `cancelled`, and terminal `failed` (cap or `staging_missing`) | Retryable `failed` keeps bytes until terminal; verified `staged_after=0` after completion and after capped failure |
| Retention decision | Scratch is a `TemporaryDirectory` removed on process exit; no staged bytes are committed to the repo | **No production retention period chosen.** Owner decision O6 (audit/retention) remains open; the fixture's delete-on-terminal rule is only a scratch-bound mechanism |

No raw document bytes are stored in SQLite: the DB keeps only `content_sha256`, state, lease, attempts, reason and extracted text items.

## 3. Scenario coverage (one source of truth)

`ingestion_fixture.py` exposes eight scenario functions consumed by both the script driver and the pytest wrapper:

| Scenario | Proves | Key observed value |
|---|---|---|
| `immediate_return` | queued before extraction; staging durable before return | `state=queued adapter_calls=0 staged_files=1` |
| `deduplication` | `(owner, sha256)` natural key; one job row; no duplicate items | `same_job_replayed=True job_rows=2 duplicate_items=0` |
| `owner_isolation` | fake owners cannot cross-read items or staged bytes | `cross_owner_item=InvalidOwner cross_owner_staging=StagingMissing` |
| `bounded_claim` | one active job; lease recovery; two jobs complete | `second_claim=refused requeued=1 completed=2 staged_after=0` |
| `bounded_retry` | retryable failure retains bytes; cap stops retry and adapter calls | `attempts=2 final_reason=attempts_exhausted adapter_calls=2` |
| `worker_restart` | crashed lease resumes from staged bytes, no re-upload or model swap | `requeued=1 completed=1 adapter_calls=1 staged_after=0` |
| `staging_missing` | lost staged bytes fail closed, never extract | `final_reason=staging_missing adapter_calls=0 silent_success=False` |
| `staging_bounds` | per-owner staged-file cap and byte cap reject without a job row | `max_per_owner=2 rejected=admission_busy,too_large job_rows=2` |

## 4. Exact evidence (commands run from repository root)

Toolchain observed: `uv 0.11.9 (7829a03b6 2026-05-05 x86_64-pc-windows-msvc)`, venv `CPython 3.13.13`, host `Python 3.14.4`, `git 2.53.0.windows.3`. Scratch directories used `c1-97-*` prefixes under the platform temp dir and were removed on exit.

**4.1 Script driver**

```
$ uv --directory apps/backend run --frozen python ../../research/voice-97/courses-c1/ingestion_fixture.py
immediate_return PASS state=queued adapter_calls=0 staged_files=1
deduplication PASS same_job_replayed=True job_rows=2 duplicate_items=0
owner_isolation PASS cross_owner_item=InvalidOwner cross_owner_staging=StagingMissing
bounded_claim PASS second_claim=refused requeued=1 completed=2 staged_after=0
bounded_retry PASS attempts=2 final_reason=attempts_exhausted adapter_calls=2
worker_restart PASS requeued=1 completed=1 adapter_calls=1 staged_after=0
staging_missing PASS final_reason=staging_missing adapter_calls=0 silent_success=False
staging_bounds PASS max_per_owner=2 rejected=admission_busy,too_large job_rows=2
ALL PASS scenarios=8
```
Exit code 0. A `--json` flag emits the same eight records as one sorted JSON object.

**4.2 Explicit pytest wrapper**

```
$ uv --directory apps/backend run --frozen --group dev pytest -q ../../research/voice-97/courses-c1/test_ingestion_fixture.py
.........                                                                [100%]
9 passed in 0.37s     # first run
```
A repeat run after final edits recorded the identical `9 passed` result with wall time
`0.32s`; only the timing field differed. Script-driver output in §4.1 was byte-identical
across both runs.

**4.3 Production suite (no regression; production files untouched)**

```
$ uv --directory apps/backend run --frozen --group dev pytest -q
376 passed, 3 warnings in 44.53s
```
Warnings were dependency deprecations only (starlette/anyio, SQLAlchemy SQLite datetime adapter); no failures. The wrapper in §4.2 is outside `apps/backend/tests`, so it does not alter the 376-test baseline.

**4.4 Working tree at authoring (before commit)**

```
$ git status --short --untracked-files=all
?? research/voice-97/courses-c1/ingestion_fixture.py
?? research/voice-97/courses-c1/test_ingestion_fixture.py
```
No `apps/`, `deploy/`, lockfile, `.env`, demo DB or route file changed. No dependency added (`uv.lock` untouched): the fixture imports only the Python standard library; the wrapper uses pytest already present in the backend dev group.

## 5. Open decisions (unchanged, owner)

- **O6** production staging/audit retention period — not decided here; delete-on-terminal is a scratch bound only.
- **O1** real PDF/PPTX parser dependency — not added, not evaluated; no real-format claim.
- **O2/O3/O4/O5** real-document evidence tier, shared PostgreSQL cutover, Auth integration, numeric admission thresholds — all remain separate owner gates.
- No physical/real-format verification is possible from this fixture; a future tier-B proof requires owner approval and real-format evidence, which this document does not provide.
