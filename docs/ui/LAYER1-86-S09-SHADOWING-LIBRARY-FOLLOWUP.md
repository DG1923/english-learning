# Layer 1 follow-up — UI #86 (S09) Shadowing Library

**Branch / worktree:** `voice-86` / `modern-editorial-ui`
**Starting commit:** `4cb76887294b254e152f4bd338564bd8d3a6b3da`
**Trigger:** Layer 2 required regressions found in a live browser. Scope is the
S09 slice only; no production rollout, merge, publish or issue close.

## 1. Resume follows the newest purposeful selection

`SqliteShadowingLibraryStore` previously derived `last_line_id` from the
highest insert id. A revisit of an already counted line hit the natural-key
UNIQUE constraint, returned the existing row unchanged, so Resume kept pointing
at the older line 5 after line 2 was practiced again.

Smallest clear semantics now:

- distinct rows remain the real `lines_practiced` count (unique
  `(owner_id, video_id, sentence_id)`);
- an exact retry refreshes that row's `updated_at` without inserting a row, and
  the cursor is the row with the newest `(updated_at, id)`;
- the refresh is an atomic conditional `UPDATE ... WHERE updated_at < new`, so
  a delayed older request cannot move Resume behind a newer selection;
- a fresh client with the same verified cookie reads the same cursor (persistent
  reopen).

Covered by `tests/api/test_shadowing_library_http.py` (revisit, distinct count,
reopen) and `tests/infra/db/test_shadowing_library_store.py` (delayed overlap,
exact retries, stable distinct IDs).

## 2. Studio library surface is behind `VITE_ENABLE_SHADOWING_LIBRARY`

`ShadowingPage` rendered the "Saved videos" entry point and emitted
`PUT /saved-videos` and `PUT /lines` from `authenticated` alone. The additive
flag now gates the entry point and both writes; existing transcript loads,
player state, replay/loop/speed and no-query `/` and `/shadowing` paths are
unchanged. Covered by a component test and real-browser cases with the flag
unset and with it explicitly `false`: zero saved-videos API calls for both
authenticated and signed-out Studio flows.

## 3. Sign-in from `/shadowing/library`

The shared one-time return marker only remembered exact same-origin paths;
signing in from the Library landed at the fixed root fallback. The existing
allowlist now also accepts the exact `/shadowing/library` path. OIDC settings,
the backend `post_login_path` guard, one-time consumption and disabled-flag
fallback are unchanged. Covered by `returnTarget.test.ts` (allowlisted exact
path plus open-redirect negatives) and a browser sign-in case.

## 4. SQLite FK note (this feature only)

The declared composite `(owner_id, video_id)` FK with `ON DELETE CASCADE` was
not enforced in normal runtime sessions: SQLite needs `PRAGMA foreign_keys=ON`
per connection, and the test had to enable it on a separate connection. The
adapter now sets that pragma on its own checked-out connection before its first
statement. No change to `infra/db/db.py` or any other feature's DB behavior.
The adapter test proves the invariant through a real store session: an orphan
owner or another owner's video cannot receive a line, and deleting the saved
video cascades its line rows.

## Verification artifacts

- Full gate: `make check` (Turbo check + `uv lock --check` + backend pytest).
- Browser: `playwright.voice86-followup.config.ts` on 5291 (flag on), 5292
  (unset) and 5293 (`false`); user demo 5252/8028/8118 and Layer 2
  5286/8186/9186 are never used or modified.
- Exact final SHA and command results are reported in the handoff, not claimed
  by authoring this document.
