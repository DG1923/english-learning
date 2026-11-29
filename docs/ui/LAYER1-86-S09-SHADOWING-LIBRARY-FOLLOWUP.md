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
- an exact retry refreshes that row's `updated_at` without inserting a row;
  the cursor is now the additive single-row pointer described in section 5
  (with a newest-`(updated_at, id)` fallback for pre-existing rows);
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

## 5. Required races: arrival order vs click intent, and setup ordering

Layer 2 found two residual races. Both are addressed additively; no owner rule,
flag behavior, line accounting, FK scope or legacy route changed.

**Client intent token.** `PUT .../lines/{sentence_id}` now accepts an optional
body pair `{ "session_id": "...", "sequence": N }`. It is an opaque per-page-load
session id plus a monotonically increasing click counter: a relative sequence,
never a wall clock and never an owner selector. An empty `{}` body remains fully
valid (legacy clients and all old verifiers). The pair is validated together at
the API boundary (8-64 url-safe session id, `0 <= sequence <= 1000000`); a
partial or invalid pair is rejected with 422.

**Single guarded cursor.** `shadowing_saved_videos` gains four nullable additive
columns (`cursor_line_id`, `cursor_session_id`, `cursor_sequence`, `cursor_at`)
plus migration `0005_shadowing_cursor`, which backfills the cursor from the
newest existing line row. Resume reads this one pointer; `lines_practiced` is
still the distinct line-row count. One atomic conditional `UPDATE` advances it:

- same session and higher sequence -> advance (a delayed earlier click cannot
  rewind Resume, however late it arrives);
- same session with an equal/older sequence -> stale, no advance;
- different session (reload, another device) or a legacy caller -> there is no
  global user click clock, so server arrival order is the honest deterministic
  tie-break; an older arrival cannot rewind a newer one.

`_summary` keeps a timestamp-based fallback only for rows written before the
cursor columns existed. Product code stores no transcript text, audio or caller
owner.

**Setup ordering.** `ShadowingPage` now owns one `createStudioPersistence`
queue per video load. The mount path starts the single save; a line click takes
its sequence at click time and flushes after that same save promise settles, so
the earliest valid action can no longer hit `404 video is not saved`. A genuine
save failure is reported once via `library-save-error`, disables further writes
for that load (no retry loop) and never fabricates progress. Playback remains
the primary action and never awaits persistence. An explicit Load or reload
creates a fresh session id, so stale in-flight clicks cannot masquerade as the
new page's intent.

## Verification artifacts

- Full gate: `make check` (Turbo check + `uv lock --check` + backend pytest).
- Exact SHA head, focused pytest/vitest, and the new-port browser config
  `playwright.voice86-races.config.ts` (5391 races, 5392 revisit, 5393 unset,
  5394 false) are recorded in the handoff evidence, not claimed by this file.
- User demo 5252/8028/8118, Layer 1 demo 5291/8291/9291, Layer 2
  5286/8186/9186 and L2 recheck 5386-5388/8386-8388/9386-9388 are never used
  or modified.
