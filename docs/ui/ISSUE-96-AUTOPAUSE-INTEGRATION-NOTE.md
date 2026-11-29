# Issue #96 — Auto-pause / split-view integration boundary (verification note)

Branch `voice-96`, base `f298bfd7c6fc0fb0df8e203385e28ce83dd19351`, 2026-11-29.
Scope: analysis only. No UI or shared-player file was edited. No live user data,
no deploy, no demo database. This note is the only committed artifact.

## Real observed results

- `GET http://127.0.0.1:8000/api/v1/videos/6C-xmYnZ_Rc/transcript` → **200**,
  `video_id=6C-xmYnZ_Rc`, **1645** sentences. IDs are exactly `"1"…"1645"`
  (1-based strings, no gaps/duplicates); starts are monotonic; 0 overlaps,
  143 caption gaps. Cue 1 = `0–4767 ms`; cue 1645 = `2973865–2974167 ms`.
  The endpoint is DB-free (`api/routers/v1/transcripts_router.py:24-72`); it only
  fetches captions, so this read touched no stored data.
- Fallback `dQw4w9WgXcQ` → 200, 26 sentences (cue 1 = `1360–3040 ms`).
- This **supersedes** `docs/ui/LAYER1-86-S09-SHADOWING-LIBRARY.md:96-99`, which
  recorded `6C-xmYnZ_Rc` as unavailable from this host (yt-dlp bot gate). The
  real API now serves the full transcript; the older note is historical, not a
  current blocker. Availability may still vary with yt-dlp, so tests must not
  depend on it.
- `apps/web` has no `node_modules` in this worktree. The listening Vite server on
  `:5173` is an **other worktree** (`/@fs/…/s03-transcript/…`, heading
  "Sentences", not this branch's "Transcript & shadowing"). A controlled headless
  Chrome run with empty storage reached the correct URL
  `/shadowing?video=6C-xmYnZ_Rc&line=5` but rendered the idle state
  ("Load a video to fetch timed sentences."). It is therefore **excluded** as
  evidence for this branch. Branch-local browser evidence remains to be captured
  after dependencies are installed.

## Existing sync facts that constrain the design

- **One clock only.** `VideoPane.tsx:146-161` runs a single 100 ms `setInterval`
  poll → `onTime` → `syncToTimeSec`; `onStateChange` is an event, not a clock.
  `shadowing.e2e.ts:344-438` already asserts exactly one 100 ms interval is
  alive after seek/replace/unmount. Auto-pause must not add a second interval.
- **Loop owns end-of-cue today.** `ShadowingPage.tsx:323-346` wraps at
  `timeMs >= endMs` and returns; `:399-412` wraps on player `ENDED`. Manual
  scrub is detected by `isExternalSeekJump` (`playbackSync.ts:129-138`) and
  cancels loop via `isOutsideLoopWindow` (`:144-152`); explicit selection,
  Next/Prev/Replay and Resume all go through `seekAndPlaySentence` (`:226-258`)
  which clears loop unless `keepLoop`. `resetPlaybackTracking` (`:131-138`) and
  `handlePlayerError` (`:423-430`) are the other cancel points.
- **Resume** is parsed once (`shadowingDeepLink.ts:8-19`, line regex allows up to
  6 digits, so `1645` fits); on transcript load the line is selected
  (`ShadowingPage.tsx:152-155`) and seeks once with `resumeAppliedRef`, **no
  autoplay** (`:185-192`). For `6C-xmYnZ_Rc&line=1645` that is a seek to
  `2973.865 s` and a transcript jump to the last row.
- **Scroll** is a single effect in `TranscriptPane.tsx:144-164`: active row is
  scrolled inside the list, instantly for jumps >1200 px or reduced motion,
  smooth otherwise. The 1645-cue case takes the instant path. Active row carries
  `aria-current="true"` (`TranscriptPane.tsx:45-55`); the *only* announcement
  region is `shadowing-status-live` in `ShadowingControls.tsx:60-67,101-108`.
- **Keyboard** shortcuts `[ ] r l` are window-level with guards for
  Alt/Ctrl/Meta and INPUT/TEXTAREA/SELECT/contentEditable
  (`ShadowingPage.tsx:600-631`); the listener is removed on unmount.

## Safe integration boundary for Auto-pause

1. **Loop wins at the cue boundary.** Evaluate auto-pause *after* the existing
   loop branch in `syncToTimeSec`, which returns when looping. Enabling Loop
   clears the armed auto-pause state; enabling Auto-pause while Loop is on does
   nothing until Loop is off. One owner of the end-of-cue action — never both a
   wrap and a pause.
2. **Trigger against the active cue, not the time-match.** At exactly `endMs`,
   `findSentenceIndexAtTime` returns `inGap: true, activeIndex: null`
   (`playbackSync.ts:55-91`), so a match-based check would miss it. Check
   `timeMs >= activeSentence.endMs` using `activeIdRef`, only while
   getPlayerState is PLAYING and `pendingSeekRef` is null/unsettled-cleared.
   Consume the "armed" flag on the first pause so a repeated poll at the same
   time cannot re-pause; re-arm only on entering a *new* cue or an explicit seek
   (a user pressing Play while still at `endMs` must not instantly re-pause).
3. **Cancel on seek/route change.** Clear armed state in `seekAndPlaySentence`,
   on `isExternalSeekJump`, in `resetPlaybackTracking` (Load/reload), on
   `handlePlayerError`, and by unmount cleanup. Scrubs smaller than the 1500 ms
   jump threshold are indistinguishable from keyframe undershoot — document
   that limitation rather than adding a timer to guess intent.
4. **No timer and no second clock.** Reuse the 100 ms poll. If a deadline timer
   is ever introduced, it must be cleared on all of the above and the E2E
   interval count must stay at exactly one 100 ms poll.
5. **Focus/live region.** Add no new global key handler; if an `a` shortcut is
   wanted, reuse the existing guard and never `preventDefault` Tab, Enter,
   Space or arrows. Extend the existing `shadowing-status-live` string only;
   no second `aria-live` region.

## Explicit shared-file owner (avoid colliding with #93)

| File | Owner | #96 action |
|---|---|---|
| `ShadowingPage.tsx` (JSX/layout), `ShadowingControls.tsx`, `TranscriptPane.tsx`, `VideoPane.tsx` | **#93 / Codex** — Stitch S03 port `projects/3772675253905184894/screens/64bafc49c161454296912e313643523a` | No edits in this slice; integrate only after #93 lands, in one agreed patch |
| `playbackSync.ts`, `playbackSync.test.ts` | **#96** (pure helpers + tests) | Safe to edit now; no JSX dependency |
| `e2e/shadowing-autopause.e2e.ts` (new) | **#96** | Safe to add now |
| This note | **#96** | Committed here |

## Proposed tests

1. Unit (`playbackSync.test.ts`): end-of-cue decision → Loop wraps / Auto-pause
   pauses / both → Loop wins / gap → no pause / manual seek past end → no late
   pause / pending seek stale → no pause.
2. E2E (real transcript API + deterministic player stub, empty storage):
   `line=5` seeks to cue start with no autoplay; `line=1645` scrolls to bottom
   with `aria-current="true"` and no horizontal overflow at 390 px; auto-pause
   pauses at `endMs`, Loop on wraps instead, external scrub cancels, route
   change clears, typing in the URL field does not fire shortcuts; exactly one
   100 ms poll throughout.
3. `make check` at the committed SHA (no UI files changed, so low regression
   risk, but the gate is still the evidence).

## Smallest next implementation

Add one pure `resolveEndOfCueAction()` helper to `playbackSync.ts` with unit
tests (no shared UI file touched). Then, after #93 lands, a single integration
patch: one `autoPause` state, one guarded branch after the loop branch in
`syncToTimeSec`, one button in `ShadowingControls`, one live-region string.
No new clock, no cue-identity change, no inference, no save-to-vocabulary.

Source SHAs at base: `ShadowingPage.tsx` `269310d6…`, `playbackSync.ts`
`7adc08a3…`, `VideoPane.tsx` `db049b08…`, `TranscriptPane.tsx` `43542bab…`,
`ShadowingControls.tsx` `b48cae70…`, `shadowing.e2e.ts` `992ac238…`.
