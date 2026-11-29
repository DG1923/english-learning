# Screen route, data and ownership prerequisites (UI Story #80, UI-1)

This file answers one question before any new screen is implemented: **what must
exist so the screen reads real data and performs real actions?** It is a planning
artifact only — no app code is part of UI-1. One rule governs all rows:

> A screen is not implemented with mock counts, fake progress, decorative saved
> states, or buttons that do nothing. If its data source or capability is not
> approved and available, the screen stays flag-gated off or renders an honest
> empty state. "Approved direction" is not "implemented" (see `AGENTS.md`).

## 1. Route map

Existing paths are preserved. `/` remains the legacy Shadowing entry point; the
canonical Shadowing path is added without breaking bookmarks. Nav order is fixed
as **Dashboard → Voice → Shadowing → Vocabulary → Courses** (`DESIGN.md` §5).

| Nav item | Route | Canvas | Flag | Status |
|---|---|---|---|---|
| Dashboard | `/dashboard` | S08 | `VITE_ENABLE_DASHBOARD` | new, gated |
| Voice | `/voice` | S01 / S02 | existing | active baseline; session behavior owned by S01/S02 streams |
| Shadowing | `/shadowing` (and legacy `/`) | S03 | existing | active baseline; replay/loop/speed preserved |
| Shadowing Library | `/shadowing/library` | S09 | `VITE_ENABLE_SHADOWING_LIBRARY` | new, gated |
| Vocabulary | `/vocabulary` | S04 | `VITE_ENABLE_VOCABULARY` (existing) | active baseline |
| Word Bank | `/vocabulary/bank` | S10 | `VITE_ENABLE_WORD_BANK` | new, gated |
| Courses | `/courses` | section landing | `VITE_ENABLE_COURSES` | new section, gated |
| Textbook library | `/courses/library` | S05 | `VITE_ENABLE_TEXTBOOK_LIBRARY` | new, gated |
| Lesson authoring | `/courses/authoring` | S06 | `VITE_ENABLE_LESSON_AUTHORING` | new, gated |
| Course study | `/courses/study` | S07 | `VITE_ENABLE_COURSE_STUDY` | new, gated |
| Recap | `/voice/recap` | S11 | `VITE_ENABLE_RECAP` | new, gated |

Rules for flags: flags are **additive only**; existing flags keep their meaning.
A flagged-off destination is absent from the nav, not rendered as a disabled or
"coming soon" item. `apps/web/src/lib/features.ts` is shared — UI proposes
additive predicates, the coordinator integrates them.

## 2. Data and capability prerequisites per screen

Existing endpoints confirmed in this branch (read-only inspection):

- `GET /api/v1/vocabulary/catalog` — S04 catalog.
- `GET /api/v1/videos/{id}/transcript`, `POST /api/v1/translate` — S03 transcript.
- `POST /api/voice/sessions`, `POST /api/voice/sessions/{id}/end`,
  `GET /api/xray/{id}`, `POST /api/livekit/token` — voice session lifecycle.

| Screen | Real data / capability required before implementation | Honest empty state | Ship rule |
|---|---|---|---|
| S01 Conversation | Existing voice session + LiveKit transport contract; mic permission and turn behavior owned by S01 stream | No session started | UI supplies shell only; do not re-implement session behavior |
| S02 Reconnecting | Reconnect/barge-in contract owned by S02 stream; transcript retained across reconnect | No active session | Reuse S01 shell; no recovery logic in the UI slice |
| S03 Shadowing | Real video + transcript from existing APIs; Hold Space requires approved mic scope and a mobile tap equivalent | No captions / no transcript / video unavailable (already implemented) | Preserve replay/loop/speed and selected-sentence playback through the restyle |
| S04 Vocabulary | `/api/v1/vocabulary/catalog`; real per-account review history | Empty catalog / no due reviews | 25/42 is fixture-only; keep account separation |
| S05 Textbook library | Upload endpoint, chapter/page selection, extracted terms, create-lesson API; **document licensing and example-sentence source must be confirmed** | No books uploaded | Author path distinct from learn path; sample book is Stitch-only until cleared |
| S06 Lesson authoring | Draft save + approve API and an approval-permission rule; read-only source references | No draft / no source selected | Save draft and Approve stay separate; approve disabled only with a real reason |
| S07 Course study | Syllabus, progress and exercise content API; dialogue/rewrite/complete mode data | No enrolled course | Progress from data, never a decorative badge |
| S08 Dashboard | Real counts for voice sessions, shadowing sentences and vocabulary review (compose existing APIs or an approved summary endpoint) | `Nothing to summarize yet` per card | Exactly three cards; no placeholder numbers |
| S09 Shadowing library | Persisted saved-video list with real level, duration and progress fields; reuse URL load path | `No saved videos yet` with URL field focused | Missing field renders "not yet"/em dash, never a fabricated value |
| S10 Word Bank | Catalog + user-scoped decks API + real add-to-deck write; search/filter over real fields | `No decks yet` / empty table | No inline fake saved toggle before the write API exists |
| S11 Recap | Session record + scorecard (`/api/voice/sessions`, `/api/xray/{id}`), saved-terms source and save permission, phrasing-suggestion source | `No saved terms yet` / no session to recap | If recap source is unapproved, leave the route gated off |

Counts and phrases in the brief (25/42 cards, 3/8 lessons, 8/24 sentences,
01:21, Chapter 2, concessive-clause examples) are **Stitch/review fixtures only**.
They must never be hardcoded into a production screen as if live.

## 3. Exact shared file ownership

WIP = 1: one writer per file. The table is the contract for merging the three
parallel streams onto the integration base.

### UI-owned (this branch may edit)

| Path | Responsibility |
|---|---|
| `docs/ui/DESIGN.md` | Modern Editorial design contract |
| `docs/ui/README.md` | Canvas titles, slugs, resource-ID registry, Stitch access note |
| `docs/ui/STITCH-PROMPTS.md` | Copy-ready prompt pack for the coordinator |
| `docs/ui/SCREEN-PREREQUISITES.md` | This file |
| `docs/superpowers/plans/2026-11-29-modern-editorial-shell.md` | Shell implementation plan + regression coverage |
| `apps/web/src/App.tsx` | Shell composition and route selection; must preserve the identity return-target effect |
| `apps/web/src/components/app-nav.tsx` | The single five-item nav, active state, flag-driven visibility |
| `apps/web/src/index.css` | Theme token layer (exact hex values from `DESIGN.md` §2) |
| `apps/web/src/components/app-nav.test.tsx` | New nav regression unit tests |
| `apps/web/src/App.test.tsx` | New shell/route + identity-return regression tests |
| `apps/web/e2e/shell-editorial.e2e.ts` | New 390 px / focus / tap-target / no-overflow E2E |

UI may add new primitives under `apps/web/src/components/ui/` but must not edit
the existing `button.tsx` without coordinator agreement.

### Shared or owned by another stream — DO NOT EDIT in `voice-80`

| Path | Owner | Note |
|---|---|---|
| `apps/web/src/features/voice/**` | S01 stream (session + shared Voice components) | UI coordinate behavior through coordinator |
| `apps/web/src/features/shadowing/**` | S03 merged baseline | Restyle via shell/tokens only; preserve replay/loop/speed |
| `apps/web/src/features/vocabulary/**` | S04 merged baseline | Keep two-account review separation |
| `apps/web/src/features/identity/**` | Identity #72 | Login-return behavior lives here; UI only preserves its call in `App.tsx` |
| `apps/web/src/lib/features.ts` | Shared | UI proposes additive predicates only |
| `apps/web/src/lib/speech/**`, `apps/web/src/lib/youtube.ts` | Shared platform libs | No UI edits |
| `apps/web/vite.config.ts`, `playwright*.config.ts` | Shared build/test config | No UI edits in this increment |
| `packages/shared-contracts/**`, `apps/backend/**`, `libs/db/**` | Backend/contract owners | Prerequisites only; no UI writes |
| Stitch project `3772675253905184894` | Coordinator | Read-only verification permitted; all writes by coordinator |

## 4. What UI-1 does and does not change

- **Does:** fix the design contract, the prompt pack, the canvas/ID registry, the
  route/data prerequisites, ownership, and a narrow shell plan with regression
  coverage.
- **Does not:** touch app source, generate or edit Stitch canvases remotely,
  approve a gate, deploy, merge, or publish. Shell implementation is UI-2 and
  starts only after this design contract is reviewed and the earlier gates allow it.
