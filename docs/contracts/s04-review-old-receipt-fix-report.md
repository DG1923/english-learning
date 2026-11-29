# S04 #35 — old-receipt replay fix (engineering decision, no owner decision)

**Status:** `IN_PROGRESS` — resolved inside the merged `#61` contract; HTTP/auth still waits on #72.

## Decision

The previously flagged ambiguity is closed without a new public endpoint or global lookup. `ReviewStore` gains one INTERNAL read, `get_receipt(owner, idempotency_key)`, scoped strictly by `(verified owner ID, canonical UUID v4)`. It reads the append-only receipt store; it is not a progress-by-word read and never queries by key alone. No owner decision was needed: this is a private, owner-scoped implementation detail, not a contract or product change.

Behaviour for a catalog ID that can no longer be read:

- The original receipt for `(owner, key)` is returned — not the word's current progress receipt — so an older exact key still replays unchanged after later reviews.
- Same owner/key with different `word_id` or `rating` raises the typed `IdempotencyConflictError` (future API maps to 409).
- No receipt for that owner/key returns the existing app-level `NotFoundException("word_id not found in catalog")`; zero writes occur.
- Another owner's key/read is indistinguishable from an unused key: `None` at the store, not-found at the application, with no disclosure of record or key existence.
- Existing catalog IDs still go straight to the insert-first atomic commit; normal writes are not split into check-then-insert.

## Verification

`uv --directory apps/backend run --frozen --group dev pytest -q …`:

- application + adapter + domain review tests → 62 passed.
- focused set (plus fixture and import guards) → 83 passed.
- full backend suite → 319 passed, 1 pre-existing Starlette deprecation warning.
- `git diff --check` clean; generated artifacts remain unstaged.

Real file-backed SQLite tests cover: a former catalog word removed after at least two reviews, older exact key replay with original timestamps (distinct from later progress), conflicting use, another owner, an unknown never-used key with no write, canonical/compact UUID spellings, owner-scoped `get_receipt` and raw-identity rejection.

**Untouched:** app router, auth, shared settings/dependencies/wiring, DB base model/bootstrap, deployment config. No PR, merge, deployment, external provider, credential or paid overage.

Remaining for #72/Codex: verified-owner dependency, composition-root wiring, HTTP routes and a shared 409 mapping for `IdempotencyConflictError`, plus real auth/E2E evidence.
