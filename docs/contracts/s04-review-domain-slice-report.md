# S04 #35 / #61 — Review domain slice handoff (no PR)

**Status:** `IN_PROGRESS` — domain slice complete; story #35 overall still `BLOCKED` on shared app-auth #72. Production Executor, DB adapter, HTTP route and E2E are **not** claimed.

## Handoff fields

- **Feature ID / ticket:** S04/review `#35`, contract sub-task `#61`; parent `#22`; branch `voice-35`, worktree `s04-catalog`.
- **Approved spec revision:** `docs/contracts/s04-review.md` (fixture `contract_version 1.0.0`, merged in `0b35952` / PR `#74`). No contract document was rewritten.
- **AC / scenario IDs:** `#35` DoD (stable due dates, converging duplicate/concurrent submissions, cross-user isolation) and targeted pytest for idempotency, dates and cross-user isolation; `#61` §1.1, §2.1–2.3, §3.3, §4.2–4.3, §5.1.
- **Reuse decision:** no new dependency, no provider, no credential, no deployment. Reused existing `shared.base_model.BaseModel`, existing `domain/vocabulary_catalog` module pattern, and the existing `UnauthorizedException`/fixture contract. Did **not** use `fsrs` or any adaptive scheduler: fixed intervals only.
- **Commit SHA:** implementation `f5bcd11` (base `6c55ec26312bb6f425c602b744c58a7a465b38a4`); report commit is HEAD at handoff.
- **Commands & exit codes** (all from repo root, worktree `s04-catalog`):
  - `uv --directory apps/backend run --frozen --group dev pytest -q tests/domain/review/test_review_service.py` → 27 passed, exit 0.
  - `uv --directory apps/backend run --frozen --group dev pytest -q tests/domain/review/test_review_service.py tests/api/test_review_contract_fixture.py tests/test_import_direction.py tests/test_layer_imports.py` → 48 passed, exit 0.
  - `uv --directory apps/backend run --frozen --group dev pytest -q` → 284 passed, 1 pre-existing Starlette deprecation warning, exit 0.
  - `git diff --check` → clean; `git status --porcelain -uall` → only intended commits plus pre-existing generated artifacts (`apps/web/test-results/`, `packages/shared-contracts/.turbo/`) left unstaged.
- **Environment:** Windows 11 x64; uv `0.11.9`; uv-managed Python 3.13 virtualenv (system Python `3.14.4`); pytest 8.x; clean-architecture guard-rail tests green.
- **Judge findings:** no independent review performed yet; do not read the green suite as production verification.
- **Remaining risks:** the fake store proves domain state transitions only. It does **not** prove DB unique-constraint atomicity, real concurrency, HTTP status mapping, credential verification or cross-account E2E isolation. Retention (D1) and scheduling intervals (D2) are still owner-open.

## What landed on `f5bcd11`

`apps/backend/src/english_learning_api/domain/review/` — immutable models (`VerifiedOwner`, `ReviewSubmissionInput` with `extra="forbid"`, `ReviewReceipt`, `ReviewCommitResult`, `ProgressRecord`, `ProgressPage`), narrow ports (`ReviewStore`, `UtcClock`, domain error hierarchy), and one `ReviewService` (`process`, `get_progress`, `list_progress`). Deterministic local tests live in `apps/backend/tests/domain/review/test_review_service.py`.

Verified behaviour: server UTC clock injection; `again = +10 min`, `got_it = +3 days` as documented fixed defaults (no adaptive scheduling); exact replay returns the original `due_at` and writes no second event; same owner/key with different word/rating conflicts without mutation; the same UUID under two verified owners commits independently; owner-scoped current reads and bounded list stay stable across clock advances and never disclose another owner's record; raw/browser-style string identities are rejected even when they look like catalog IDs; caller-supplied `user_id`/`owner`/`subject`/`account_id` and non-v4 keys fail closed.

**Files deliberately untouched:** shared app router, `shared/settings/`, `shared/dependencies.py`, DB base model/bootstrap, `pyproject.toml`/dependency declarations, HTTP/auth routes, `docs/contracts/s04-review.md` and its fixture.

## Exact remaining work for #72 / Codex

1. Land `Depends(get_current_user_id)` from a verified application credential; construct `VerifiedOwner(owner_id=<server-owned internal id>)` from that principal only. Never derive it from a body field, browser ID, app dev route, fixture or direct-to-backend claim. Reject caller-supplied owner fields with the deterministic 422 before any domain call.
2. Build `application/review_application.py` to own the transaction boundary and translate domain errors (`ReviewNotFoundError` → 404, `IdempotencyConflictError` → 409, `InvalidOwnerError` → 401, `InvalidReviewInputError` → 422). Check `word_id` against the existing catalog service → owner-scoped 404 with no ID echo.
3. Wire `UtcClock` + `ReviewStore` into the composition root. Implement the durable `ReviewStore` adapter with a UNIQUE constraint on `(owner_id, idempotency_key)` and one atomic `commit` transaction; never SELECT-then-INSERT; translate driver errors to `ReviewStoreError`. This needs the shared DB base model/bootstrap and dependency declarations that #72 is editing — intentionally deferred.
4. Decide retention D1 and document the deletion lifecycle: append-only receipt/event history, indefinite preferred over a 24 h eviction, tombstone `(owner_id, idempotency_key)` on owner-authorized account deletion, no TTL-only eviction while reviews are readable. Confirm D2 intervals and D4 list scope; keep adaptive scheduling out of #35.
5. Register HTTP routes only after #72 is landed, in a new router module without editing the shared app router: `POST /api/v1/vocabulary/review` (201/200/409/404/422/401) and the two owner-scoped GETs (bounded list max 50). Add a default-off flag; rollback disables review writes and retains ownership-protected rows.
6. Replace fake-store evidence with real DB transaction/concurrency tests, synthetic-account cross-account HTTP tests, and real-auth E2E. Until then DB and E2E verification remain **NOT RUN**.

No PR was opened; no external provider, credential, deployment or paid overage was used; no private code was sent to Beam Free.
