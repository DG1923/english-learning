# Design System: English Learning — Modern Editorial

**Status:** design contract for UI Story #80 / UI-1, under review. No app code is
authorized in this increment.
**Integration base:** `8345ef45d6ef5e4e2ac63a219203b855e1bd6800` (worktree
`modern-editorial-ui`, branch `voice-80`).
**Authority:** the exact Modern Editorial brief supplied for Story #80. This file
replaces the earlier warm/olive "Quiet Workspace" contract. Where an older Stitch
asset, README line, or canvas still shows olive, paper, clay, 10/14 px radii, or a
four-item nav, it is historical and must be reconciled to this document — not
silently preserved.
**Stitch write owner:** the coordinator. This repository records the contract and
the prompts; only the coordinator mutates the remote Stitch project.

## 1. Visual theme and atmosphere

A quiet, editorial language-learning workspace. Neutral paper-and-ink surfaces,
one indigo signal color for AI/audio/active state, and Newsreader for anything a
learner reads at length. Voice and shadowing keep the active turn or sentence in
focus; authoring puts the draft beside its source. Information density is
controlled by whitespace and 1 px rules, never by decoration. No decorative
badges, no page footer, no fake metrics.

## 2. Color palette and roles

Use these exact values. Do not substitute the previous olive/clay/paper palette.

| Token | Hex | Role |
|---|---|---|
| `canvas` | `#FAFAFA` | Application canvas / page background |
| `card` | `#FFFFFF` | Cards, panels, sheets, input surfaces |
| `secondary` | `#F4F4F5` | Secondary surfaces, hover rows, subtle fills |
| `ink` | `#18181B` | Primary text, strong headings, primary buttons |
| `ink-secondary` | `#52525B` | Supporting text, metadata, timestamps, captions |
| `border` | `#E4E4E7` | The only divider/border color; always 1 px |
| `active` | `#4F46E5` | AI, audio, recording, focus ring, current selection, active nav |
| `active-tint` | `#EEF2FF` | Active row/tab background, selected chip, soft callouts |
| `success` | `#16A34A` | Success state, always paired with text or an icon |
| `danger` | `#DC2626` | Error/destructive state, always paired with text or an icon |

Rules: status color is never the only signal. Focus uses `active` at 2 px with a
2 px offset. Minimal shadow only — rely on `card` over `canvas` plus a 1 px
`border`; where elevation is unavoidable use `0 1px 2px rgb(24 24 27 / 0.04)` and
nothing heavier. Never use pure black.

## 3. Typography

| Role | Family | Size / use |
|---|---|---|
| UI controls, labels, tables, metadata | Geist | 14–15 px |
| Page headings, lesson titles, lesson/dialogue body reading, headwords | Newsreader | Editorial scale; headings lead, reading copy stays calm |
| IPA phonetics, timestamps, page references, counts in mono | Geist Mono | e.g. `01:21`, `/ˈkɒn.ses.ɪv/`, `p. 42` |

- Body and lesson reading copy: **60–70ch** measure, left aligned, generous
  line-height. Do not stretch paragraphs across the full 1200 px workspace.
- Headwords in S04/S10 are Newsreader; their IPA, audio labels and page
  references are Geist Mono.
- Do not introduce a fourth family, icon font, or all-caps display style.

## 4. Shape, layout, and responsiveness

- Centered **1200 px** desktop workspace with **24 px gutters** and one shared
  sticky header.
- **8 px** corner radius on buttons and small controls; **12 px** on panels,
  cards, editors and dialogs. Borders are **1 px `#E4E4E7`**.
- Tap targets are at least **44 px** in both dimensions on touch layouts; icon
  buttons carry an accessible name.
- **Below 768 px** every multi-pane view stacks in task order (video before
  transcript, source before draft, filters before results). The current primary
  action stays visible after scrolling (sticky, not a fixed overlay over nav).
- Keep keyboard focus visible on every interactive element. Respect
  `prefers-reduced-motion`: transitions become instant and looping animation
  stops.
- Animate the waveform only while the microphone is actually active; animate
  playback affordances only while audio is actually playing. Use opacity and
  transforms, never layout-thrashing properties.

## 5. The one navigation shell

Every screen — all 11 canvases and every app route — uses the **same** header,
with destinations in exactly this order:

**Dashboard → Voice → Shadowing → Vocabulary → Courses**

- Brand mark on the left, the five links in the center/nav region, identity
  control (when enabled) in normal document flow on the right. Never a fixed
  overlay covering the nav.
- Active state: `active` text and `active-tint` background plus `aria-current="page"`.
  Each nav item is a real link to a real route or is feature-gated out; there are
  no dead links and no "coming soon" badges.
- Existing paths are preserved: `/voice`, `/vocabulary`, and `/` (legacy Shadowing
  alias) keep working. Canonical new paths are added without redirecting existing
  bookmarks — see `docs/ui/SCREEN-PREREQUISITES.md`.
- No footer. No decorative progress badges, "NEW" pills, or counts that are not
  read from the app's data layer.

## 6. Component conventions

- Buttons spell out their effect (`Start hands-free`, `Type instead`,
  `Save draft`, `Approve lesson`, `Done`). Primary action is `ink` on `card` or
  `active` for AI/audio actions; destructive actions use `danger` with a label.
- Fields are explicitly labeled; help text sits below the field. Status is
  text + color + (where useful) icon.
- Playback, retry, cancel, edit, review, save and publish controls sit next to
  the content they affect, not in a remote toolbar.
- Loading and reconnect states are content-shaped: preserve layout and the last
  useful content rather than replacing the pane with a spinner.
- Both Study and Review, and both learn and author flows, are first-class; do
  not collapse them into one ambiguous action.

## 7. Data integrity rule (applies to design and production)

Numbers and phrases in the brief — **25/42 cards, 3/8 lessons, 8/24 sentences**,
the café transcript at **01:21**, Chapter 2 / page references, concessive-clause
examples — are **design fixtures for Stitch and review environments only**. In
Stitch they are clearly example content. In the app, every count, duration,
progress value, term list and "saved" state must come from a real API response
or an honest empty state (`No saved videos yet`, `No terms to save yet`). Never
ship mock counts, fake progress, or buttons that do nothing. A screen whose
capability or data source is not approved is **not implemented**; it is either
gated off or shows the honest empty state. See
`docs/ui/SCREEN-PREREQUISITES.md` for the exact prerequisite per screen.

## 8. Canvas inventory and screen contracts

Canvas titles and the seven existing resource IDs are preserved verbatim. S08–S11
are planned canvases: titles/slugs are fixed here, resource IDs are assigned by
the coordinator when the canvases are created in Stitch. Full copy-ready prompts
live in `docs/ui/STITCH-PROMPTS.md`; IDs live in `docs/ui/README.md`.

| Story | Canvas title (exact) | Feature slug | Route (planned) | Resource |
|---|---|---|---|---|
| S01 | `S01 · gemma-voice · Conversation` | `gemma-voice` | `/voice` | existing |
| S02 | `S02 · gemma-voice · Reconnecting` | `gemma-voice` | `/voice` (state) | existing |
| S03 | `S03 · shadowing · YouTube practice` | `shadowing` | `/` + `/shadowing` | existing |
| S04 | `S04 · vocabulary · Study and review` | `vocabulary` | `/vocabulary` | existing |
| S05 | `S05 · textbook-library · Upload and select pages` | `textbook-library` | `/courses/library` | existing |
| S06 | `S06 · lesson-authoring · Draft and review` | `lesson-authoring` | `/courses/authoring` | existing |
| S07 | `S07 · course-study · Study by chapter` | `course-study` | `/courses/study` | existing |
| S08 | `S08 · dashboard · Overview` | `dashboard` | `/dashboard` | pending creation |
| S09 | `S09 · shadowing-library · Saved videos` | `shadowing-library` | `/shadowing/library` | pending creation |
| S10 | `S10 · word-bank · Editorial table` | `word-bank` | `/vocabulary/bank` | pending creation |
| S11 | `S11 · recap · Session summary` | `recap` | `/voice/recap` | pending creation |

### S01 — gemma-voice Conversation

Centered **live waveform over a greeting**; the conversation column stays narrow
and calm. Replay is adjacent to the last turn. Docked action row at the bottom:
**Start hands-free**, **Type instead**, **New conversation**. No badges. The
waveform is the only motion and stops when the mic is off. Voice session state
and turn behavior are owned by the S01 stream through the coordinator, not by UI.

### S02 — gemma-voice Reconnecting

**The exact S01 shell and affect-effect transcript**, unchanged in geometry and
typography. A reconnect alert sits inside the conversation column with
**Retry**, **Switch to text**, **End**. The latest useful transcript remains
visible during reconnect; do not replace it with a spinner. Recovery behavior is
owned by the S02 stream through the coordinator.

### S03 — shadowing YouTube practice

**16:9 café video beside a timed transcript** (stack below 768 px). Selected
sentence is active at **01:21** with `active-tint` and a Geist Mono timestamp.
Speed and loop controls sit with the player. **Hold Space** is sticky and clearly
labeled; when recording is actually supported it must have an equivalent mobile
touch interaction (press-and-hold) and explicit permission/scope wording. Until
that capability is approved, show the control disabled with an honest reason —
never a fake recording action. Replay, loop, speed, prev/next and transcript sync
are existing merged behavior and must be preserved through the shell restyle.

### S04 — vocabulary Study and review

**Compact filters** (level/topic/status) above an editorial list. **Study** and
**Review** are distinct tabs. Each card shows headword (Newsreader), ambiguous
sense marker, IPA phonetics and US audio (Geist Mono labels), collocations, one
attested example sentence, and **collapsed morphology** (expand in place). Review
controls (again/hard/good/easy, or the approved equivalent) are per card. Counts
come from `/api/v1/vocabulary/catalog`; 25/42 is fixture-only. Keep the two-account
review-history separation intact.

### S05 — textbook-library Upload and select pages

Upload control, **Chapter 2** selection, page preview, extracted terms and a
**Create lesson** action. Learn and author flows stay distinct. The sample
textbook is a design fixture; before app use, confirm document licensing and the
source of example sentences.

### S06 — lesson-authoring Draft and review

**Draft form beside the source references** (stack on mobile). **Save draft**
and **Approve** are separate, labeled actions with explicit effect. Source
references are read-only in this pane. Approval permission must be a real
capability before the action is enabled.

### S07 — course-study Study by chapter

Progress rail and syllabus on one side, lesson body on the other. Lesson on
**concessive clauses** with **dialogue / rewrite / complete** exercise modes.
Progress is real progress from the course data source, not a decorative badge.

### S08 — dashboard Overview

**Three summary cards** (voice sessions, shadowing sentences, vocabulary review —
labels only until real data is wired) and two quick-start actions:
**Start voice session** and **Practice a YouTube video**. Card values read from
real APIs or render an honest empty state. Three cards is the layout rule, not a
license to invent numbers.

### S09 — shadowing-library Saved videos

A **URL input** plus a saved-videos list showing **level, duration and progress**
per item. Each column is backed by a real field; absent data shows an em dash or
"not yet" rather than a fabricated value. Empty state: `No saved videos yet` with
the URL field focused.

### S10 — word-bank Editorial table

**Search, filter, add, and decks** over an editorial table (Newsreader headwords,
Geist Mono IPA/page refs, 1 px row rules). "Add to deck" must write through a real
deck API; decks are user-scoped. No inline fake "saved" toggle before that API
exists.

### S11 — recap Session summary

**Duration**, saved terms with **save actions**, **phrasing suggestions**, and
**Done** plus **Start new session**. All values derive from the real session
record (`/api/voice/sessions`, `/api/xray/{id}`). If the recap source is not
approved, the screen stays gated — see `SCREEN-PREREQUISITES.md`.

## 9. Avoid

Visual clutter, neon or gradient effects, decorative badges, fake metrics,
placeholder lorem ipsum, oversized hero panels, pure black, page footers, unsized
icon buttons, and navigation destinations without a feature behind them. Do not
add a sixth nav item or rename/slug-shift an existing canvas. Do not treat an
approved-but-unverified technology direction as implemented behavior.

## 10. Design checks (gate for UI-1 handoff)

1. Eleven canvases exist with the exact titles above; the seven existing resource
   IDs are unchanged and the four new IDs are recorded in `README.md`.
2. Desktop and 390 px frames of every canvas share the same five-item nav in the
   exact order, with correct active state; no horizontal overflow at 390 px.
3. Exact palette values and roles from §2 appear in the Stitch design system and
   in app tokens; no olive/paper/clay remnants remain in the active contract.
4. 8 px buttons / 12 px panels / 1 px `#E4E4E7` borders; minimal shadow only.
5. Geist 14–15 px UI, Newsreader headings/reading/headwords, Geist Mono
   phonetics/time/page refs; reading copy measured 60–70ch.
6. No footer, no decorative badges, no invented counts or fake actions; fixture
   numbers are visibly example data in Stitch only.
7. Focus visible, reduced-motion honored, 44 px touch targets, waveform/playback
   motion only while genuinely active, tap-equivalent for Hold Space when
   recording is supported.
8. S08 uses three summary cards; S01/S02 share one shell and affect-effect
   transcript; S03 pairs 16:9 video with a timed transcript.
9. Regression set from `tasks/plan.md` DoD remains true after the restyle:
   sign-in from Vocabulary returns to Vocabulary, two accounts keep separate
   review history, S03 plays the selected sentence with a real video, previously
   merged behaviors still pass.
