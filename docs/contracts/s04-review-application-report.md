# S04 #35 — application boundary handoff (no PR)

**Status:** `IN_PROGRESS` — application boundary verified on real catalog + SQLite; HTTP/auth still blocked on #72.

## Handoff

- **Feature / ticket:** S04/review `#35`, contract `#61`; branch `voice-35`, worktree `s04-catalog`.
- **Spec revision:** `docs/contracts/s04-review.md` fixture `1.0.0`, unchanged.
- **Reuse decision:** reused `VocabularyCatalogRepository.get_card` (no bespoke existence query), `ReviewService`, `SqliteReviewStore`, `ReviewSubmissionInput`/`ReviewCommitResult`/`ProgressRecord`/`ProgressPage`, shared exception types and repo `sessionmaker` convention. No new dependency, DTO, port method, global lock, route or shared wiring.
- **Commit SHA:** this commit is HEAD at handoff (exact SHA reported to coordinator).
- **Verification** (`uv --directory apps/backend run --frozen --group dev pytest -q …`):
  - `tests/test_application_review.py` → 9 passed.
  - focused set (application + adapter + domain + fixture + import guards) → 76 passed.
  - full backend suite → 312 passed, 1 pre-existing Starlette deprecation warning.
  - `git diff --check` clean; generated artifacts (`apps/web/test-results/`, `packages/shared-contracts/.turbo/`) remain unstaged.
- **Environment:** Windows 11 x64, uv `0.11.9`, uv-managed Python 3.13, SQLAlchemy 2.x/SQLite file DB, pytest 8.x.
- **Risks / findings:** no independent review, no HTTP or E2E evidence. `IdempotencyConflictError` remains a typed domain error because no shared 409 exception exists; the future API must map it.

## Behaviour landed

`application/review_application.py` composes the catalog lookup Port, `ReviewService` and `ReviewStore`; methods `submit`, `get_progress` and `list_progress` all require an explicitly injected `VerifiedOwner` (raw strings raise `UnauthorizedException`). A stable `word_id` is checked through `VocabularyCatalogRepository.get_card` before a **new** write; unknown IDs raise app-level `NotFoundException` with no review row written. Domain/infra failures are translated with the existing shared typed errors. Reads reuse the service's owner-scoped, bounded, UTC-preserving behaviour.

Tests use a real seeded catalog and a file-backed review DB: known-ID commit, unknown-ID rejection with no mutation, invalid owner / unbounded read with no mutation, catalog infra failure mapping, exact replay after catalog deletion with original timestamps, deterministic conflict after deletion, cross-owner isolation, and independent same-key commits across owners.

## Flagged contract ambiguity (no new query authority added)

When the catalog ID is gone and the retry's key is **not** the current receipt for `(owner, word_id)`, existing read authority cannot distinguish an old exact replay from a new unknown-word write. This boundary returns not-found rather than adding a key-indexed store lookup. Resolving that case requires an owner decision on receipt-lookup authority (and a shared 409 mapping for same-key/different-payload on delisted words); it is deliberately not silently extended here.

**Untouched:** `app.py`, `infra/db/models.py`, shared dependencies/settings, routers, auth code, contract document/fixture, `infra/db/__init__.py`.

No PR, merge, deployment, external provider, credential or paid overage was used; no private code was sent to Beam Free.
