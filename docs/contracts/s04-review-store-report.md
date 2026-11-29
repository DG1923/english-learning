# S04 #35 — independent durable ReviewStore adapter (no PR)

**Status:** `IN_PROGRESS` — durable adapter verified on real file-backed SQLite; production wiring/API still blocked on #72.

## Handoff fields

- **Feature / ticket:** S04/review `#35`, contract `#61`; branch `voice-35`, worktree `s04-catalog`.
- **Approved spec revision:** `docs/contracts/s04-review.md` fixture `1.0.0`; unchanged by this slice.
- **AC / scenario IDs:** `#35` DoD (stable due dates, converging duplicate/concurrent submissions, cross-user isolation) and targeted verification of idempotency, dates and cross-user isolation; `#61` §2.1–2.3, §3.3, §4.2–4.3, §5.2.
- **Reuse decision:** reused repo `infra.db.models.Base`, `sessionmaker(bind=engine, autoflush=False, autocommit=False)`, existing domain `ReviewStore`/`VerifiedOwner`, and `sqlalchemy` already declared. No new dependency, provider, credential or deployment.
- **Commit SHA:** adapter + domain fixes `b377295` (base `12af6eed795b8d4cdf634aa1309ee30dc8bc280f`); this report is HEAD at handoff.
- **Commands & exit codes** (repo root, `uv --directory apps/backend run --frozen --group dev pytest -q …`):
  - `tests/infra/db/test_review_store.py` → 19 passed, exit 0.
  - `tests/infra/db/test_review_store.py tests/domain/review/test_review_service.py tests/api/test_review_contract_fixture.py tests/test_import_direction.py tests/test_layer_imports.py` → 67 passed, exit 0.
  - full backend suite → 303 passed, 1 pre-existing Starlette deprecation warning, exit 0.
  - `git diff --check` → clean; generated artifacts (`apps/web/test-results/`, `packages/shared-contracts/.turbo/`) left unstaged.
- **Environment:** Windows 11 x64; uv `0.11.9`; uv-managed Python 3.13; SQLAlchemy 2.x + SQLite (WAL, 15 s busy timeout in tests); pytest 8.x.
- **Judge findings:** no independent review yet. Fake store from the prior slice is not used as DB evidence here; these tests run the real adapter.
- **Remaining risks:** SQLAlchemy/SQLite evidence is not HTTP/auth/E2E evidence. Real concurrent verification is limited to two threads with separate engines on one SQLite file; other DB backends are untested. D2 scheduling intervals remain owner-open.

## What landed on `b377295`

- `infra/db/review_store.py`: own `ReviewReceiptRow` table on the existing repo `Base` with `UNIQUE(owner_id, idempotency_key)`, and `SqliteReviewStore` implementing the narrow port. `commit` inserts first and uses the UNIQUE violation as the convergence point (no check-then-insert race); a loser reads the original receipt and either replays unchanged or raises `IdempotencyConflictError`. Reads are owner-scoped, latest-per-word, request-ordered and bounded. No delete API.
- Minimal domain fixes: shared `canonical_uuid4()` normalizes uppercase/compact/braced spellings; `ReviewSubmissionInput` now stores the canonical key instead of the raw string; port docs record the chosen retention policy (receipts alongside review history, no TTL race, no deletion implementation).
- `tests/infra/db/test_review_store.py`: isolated `tmp_path` SQLite file, explicit `Base.metadata.create_all(..., tables=[ReviewReceiptRow.__table__])`, real sessions. Covers atomic first commit, rollback on conflict, exact replay with original timestamps, deterministic conflict, independent same-key across owners, persistence across engine/session restart, owner-scoped reads and pagination, UTC round-trip (including offset normalization and naive rejection), canonical/compact UUID non-duplication, raw-identity rejection, insert-first concurrency convergence, and that catalog validation is not duplicated in the adapter.

**Untouched:** shared app router, shared settings, `shared/dependencies.py`, `infra/db/models.py`, `infra/db/db.py`, `infra/db/__init__.py`, `pyproject.toml`, contract document/fixture, auth code.

## Exact remaining work for #72 / Codex

1. Land `Depends(get_current_user_id)` and construct `VerifiedOwner` only from the verified principal; never from body, browser ID, dev route, fixture or direct-to-backend claim.
2. Add `application/review_application.py`: inject `UtcClock` + `SqliteReviewStore`, own the transaction boundary, validate `word_id` against the existing catalog service (owner-scoped 404, no echo), and map domain errors to 401/404/409/422.
3. Wire the adapter in the composition root only after #72 finishes editing shared wiring; register HTTP routes in a new router module (not the shared app router). No public API is exposed by this slice.
4. Keep append-only receipt retention; any future owner-authorized account-deletion/tombstone policy is a separate owner decision (D1), not part of this adapter.

No PR, merge, deployment, external provider, credential or paid overage was used; no private code was sent to Beam Free.
