# Layer 1 — UI #86 (under #80): S09 Shadowing Library

**Branch / worktree:** `voice-86` / `modern-editorial-ui`
**Integration base:** `9ad0acfb68df02cb3695d928763ca2ddefe5a319`
**Issue:** [#86](https://github.com/DG1923/english-learning/issues/86), parent [#80](https://github.com/DG1923/english-learning/issues/80)
**Authority:** `docs/ui/DESIGN.md` §2, §5, §7, §8 (S09), `docs/ui/SCREEN-PREREQUISITES.md`,
and the S09 registry row in `docs/ui/README.md`:
`projects/3772675253905184894/screens/ebc0c53cb9bb478784f949e12d8152b1` (read-only).
**Writer:** one agent, this worktree only. No Stitch write, other story worktree,
Voice runtime, audio capture, flag move, publish, merge or deploy.

## Intent and why

S09 is the entry point into the already-merged Shadowing Studio. A learner
pastes a YouTube URL, starts the existing Studio, and later returns from a real
saved list to the same video and line. The screen must read real user-owned
data; every number comes from the data layer or is honestly absent.

## Grounding found before design

- The Studio (`apps/web/src/features/shadowing/ShadowingPage.tsx`) already
  validates URLs with `parseYouTubeId()` and loads timed sentences from
  `GET /api/v1/videos/{id}/transcript`. Reuse both; do not reimplement them.
- `useIdentity()` / `IdentityControl` (#72) already give a verified principal
  and a one-time sign-in return target in the shared shell. Reuse both.
- **No shadowing practice/progress persistence exists.** The only durable,
  owner-scoped progress path is S04 review progress (`domain/review`,
  `infra/db/review_store.py`, guarded `review_router.py`). It is the repo's
  conformant pattern: `VerifiedOwner` injected from a verified principal,
  all reads/writes scoped by `owner_id`, insert-first unique constraints for
  retries, errors translated before leaving `infra`.
- No owner decision blocks this slice. T-09's opt-in/30-day/7-day policy is
  for voice transcripts/reports and calibration; this slice stores only opaque
  video IDs, transcript line positions and timestamps — no audio, transcript
  text, JWT, or learner content. If an owner later applies a consent/retention
  rule to learner progress, it must cover S04 and this slice together.

## Goals

1. Real `/shadowing/library` route with the Modern Editorial shell and tokens.
2. URL input + `Start shadowing` that starts the **existing** Studio.
3. Saved-video list and line progress from authenticated, owner-scoped data.
4. Resume deep link into the Studio at the saved line; `/` and `/shadowing`
   without query params behave exactly as before.
5. Honest signed-out and empty states; no invented CEFR, duration, title,
   counts or progress.
6. 390 px, keyboard, focus and Studio replay/loop/speed regressions pass.

## Non-goals / anti-goals

- No capture of microphone or learner audio; no `getUserMedia`, no waveform,
  no Voice runtime or provider change.
- No mock counts, Stitch café transcript, café/01:21 fixtures, preset fake
  URLs, or decorative badges. Stitch values are design-only.
- No sixth nav item, no flag removal, no redirect of existing bookmarks.
- No per-line "completion" judgment, pronunciation score, or CEFR inference.
- No account-deletion or retention job in this slice (same as S04 review).

## Decisions (this design's calls)

| Area | Decision |
|---|---|
| Persistence | Additive, owner-scoped slice mirroring S04 #35: `saved_videos` and `shadowing_line_progress` tables behind a narrow domain port, application use case, SQLite adapter and guarded v1 router. |
| Stable video ID | The browser normalizes any accepted URL with the existing `parseYouTubeId()`; the server accepts only the canonical 11-character `YOUTUBE_ID_RE` id. One video cannot produce two rows from URL variants. |
| Line identity | Transcript responses give 1-based position strings (`id`). Store that opaque string; no transcript text is persisted. |
| Retries | `PUT` is the write verb: repeat calls converge on one row (201 first, 200 replay). No idempotency-key header needed for natural-key upserts. |
| Referential integrity | `shadowing_line_progress` has composite FK `(owner_id, video_id)` to `saved_videos` with `ON DELETE CASCADE`; a line cannot be stored for an unsaved video or another owner's video. |
| Meaning of progress | "lines explicitly selected/played in the Studio" — a real count of persisted line rows, never a fraction with an invented denominator. |
| Resume | `/shadowing?video=<id>&line=<sentence-id>` selects that line after the real transcript loads and seeks the player to its start time; no autoplay. |
| Signed out | URL start remains public (legacy behavior); saved list shows "Sign in to save videos and track progress" and makes no write. |
| Metadata | Title, level and duration columns render an em dash with an explicit "not available from the transcript API" note; only video id and real progress values are shown. |
| Flag | Additive `isShadowingLibraryEnabled()` for `VITE_ENABLE_SHADOWING_LIBRARY`, default off. Existing flags unchanged. Route falls back to the Studio when off. |
| Discovery | No sixth nav link. The Studio header gains one real link to the Library; the nav's Shadowing item keeps its legacy `/` href. |

## Capability gaps (kept honest)

| Stitch request | Real capability | Decision |
|---|---|---|
| Archive stats "6 Videos / 138 Lines", status tabs "In Progress (3)" | No real aggregate source in this slice | Not rendered. Only real per-owner rows/counts. |
| CEFR B1/B2 pills, "B1 Intermediate" | Transcript API has no level field | Column renders em dash; no filter invented. |
| Duration / "01:21" | Transcript API has no duration field | Column renders em dash. |
| Café thumbnail, presets `example-coffee`, Lex Fridman, Steve Jobs | Fixture URLs and images | Not bundled. |
| Title column | No title field in transcript API or persistence | Video ID shown as identity; title em dash. |

## Verification plan

1. Backend pytest: isolation between two logged-in synthetic accounts, canonical
   id stability, exact retry convergence, FK/owner referential integrity,
   401 unsigned, same-origin guard.
2. Frontend vitest: route selection, signed-out/empty states, API normalization,
   deep-link parse, Studio regression for no-query paths.
3. Real browser (Playwright) on fresh isolated ports at 390 px: five-link nav
   order and active state, 44 px hit targets, focus keyboard path, empty and
   signed-in list, start/resume into Studio, replay/loop/speed regression.
4. `make check` at the committed exact SHA.
5. Real-video note: the user-provided `6C-xmYnZ_Rc` is **not available** from
   this host (yt-dlp: "Sign in to confirm you're not a bot"). Fallback real
   video used for manual steps: `dQw4w9WgXcQ`, which resolves to a real title
   here. Automated E2E uses the repo's existing mock transcript harness.
