# Layer 1 — UI #89 (under #80): S08 Dashboard

**Branch / worktree:** `voice-89` / `modern-editorial-ui`
**Integration base:** `9d55df60f3ef7479a8e676480fc95aed172ab537`
**Authority:** task brief for #89, `docs/ui/DESIGN.md` §2/§5/§7/§8 (S08),
`docs/ui/SCREEN-PREREQUISITES.md`, and the S08 registry row in `docs/ui/README.md`
(`projects/3772675253905184894/screens/a5f27e46710d4f4ebcfc4accaa40d55e`, read-only).
**Writer:** one agent, this worktree only. No Stitch write, Voice runtime/session/gate
change, flag move, merge, publish or deploy.

## Intent

Replace the placeholder Dashboard with exactly three real summary cards and two
quick starts. Every value comes from an existing same-origin API or renders an
honest empty / signed-out / disabled / loading / error state. No fixture counts,
no inferred totals, no decorative progress.

## Card contracts

| Card | Source | Honest states |
|---|---|---|
| Vocabulary Due Today | Bounded catalog pagination (`GET /api/v1/vocabulary/catalog`) to enumerate stable word IDs, then the existing owner-scoped review API (`GET /api/v1/vocabulary/review`) in chunks of ≤50. Count items whose server-assigned `due_at` instant has passed. | `VITE_ENABLE_VOCABULARY` off → not enabled; signed out → sign-in prompt; no due items → `Nothing due today`; catalog/review failure → error + Retry; catalog above the bounded cap → unavailable (never a partial count). |
| Continue Course | No real course/progress API exists in this branch. | `No course in progress` plus a real `Open Courses` entry to the existing `/courses` route. No lesson count, percent or streak. |
| Recent Shadowing | Merged S09 `fetchSavedVideos()` (`GET /api/v1/shadowing/saved-videos`), newest `saved_at` row only. Real `lines_practiced`; Resume uses `shadowingHref(video_id, last_line_id)`. | `VITE_ENABLE_SHADOWING_LIBRARY` off → not enabled; signed out → sign-in prompt; empty → `No saved videos yet` + Library entry; failure → error + Retry. Total sentences are never inferred; the API has no such field. |

## Decisions (this design's calls)

- **"Due today"** means *ready to review now*: the absolute UTC `due_at` instant is
  ≤ the current instant. Both are absolute instants, so the comparison is correct in
  every timezone and does not depend on the browser calendar day or DST. A naive
  local-date comparison would misclassify cards near midnight and is rejected.
- **Bounded pagination:** catalog pages of 50, at most 10 pages / 500 word IDs. If
  the catalog total exceeds the cap, the card reports that a count is unavailable
  instead of showing a partial number. Review chunks are ≤50, matching the API's
  documented `MAX_PROGRESS_LOOKUP_LIMIT`.
- **Account isolation:** no caller-supplied owner field is sent to any endpoint;
  the verified cookie is the only scope. State resets and in-flight requests are
  aborted whenever the signed-in owner changes.
- **Flags:** the existing `VITE_ENABLE_VOCABULARY` and
  `VITE_ENABLE_SHADOWING_LIBRARY` flags gate their cards additively. No new flag and
  no nav/route change; the Dashboard and Courses routes keep today's behavior.
- **Quick starts:** Voice is a plain link to the existing `/voice` entry (no session
  creation, no runtime or gate change). YouTube validates with the shared
  `parseYouTubeId()` and opens the existing Studio via `shadowingHref()`.

## Capability gaps (kept honest)

| Stitch request | Real capability | Decision |
|---|---|---|
| Voice sessions card | Session summary source is a separate S11 stream and not approved here | Card 1 is Vocabulary Due Today per the #89 brief; no voice count is invented. |
| Course progress / "3 of 8 lessons" | No course API | Honest empty state + Courses entry only. |
| "8 of 24 sentences", duration, level, title | Transcript/library APIs have none of these | Only real `lines_practiced`; explicit note that totals are not available. |
| Audio/recording from quick start | Out of scope and gated elsewhere | Link/form only; no mic, waveform or Voice runtime. |

## Stitch implementation

Codex retrieved the original [S08 Stitch canvas](https://stitch.withgoogle.com/projects/3772675253905184894) (screen `a5f27e46710d4f4ebcfc4accaa40d55e`) and ported its Overview & Practice heading, three-card grid, full-width summary actions and 7/5 desktop quick-start grid into the React page. The page uses the shared navigation and app tokens. The exported HTML's static counters, badge copy, presets, synthetic waveform and unsupported actions are omitted. The Course entry displays an empty state, Voice opens the existing route and the Vocabulary action opens the existing vocabulary page until there is a dedicated due queue.

## Verification (evidence recorded in the handoff, not pre-claimed)

1. `vitest`: due-instant/pagination/chunking logic plus Dashboard static states
   (three cards, flags, signed-out, empty copy, no fixture numbers).
2. Dedicated fresh Playwright processes on 5631 (flags on) and 5632 (flags off),
   `reuseExistingServer: false`: 390 px layout, 44 px targets, keyboard form,
   signed-out, error/empty, and two-account isolation. Demo ports 5252/8028/8118
   and 5496/8496/9496 are never used or modified.
3. `make check` at the committed exact SHA.
