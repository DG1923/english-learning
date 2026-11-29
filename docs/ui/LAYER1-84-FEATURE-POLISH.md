# Layer 1 — UI #84 (under #80): S03 / S04 feature polish

**Branch / worktree:** `voice-84` / `modern-editorial-ui`
**Integration base:** `4fc02f9ec063f81661a5c8023f2c40d41d3842ed`
**Authority:** `docs/ui/DESIGN.md` §3, §7, §8; UI registry S03
`projects/3772675253905184894/screens/64bafc49c161454296912e313643523a` and S04
`projects/3772675253905184894/screens/63089412518345ad980dcdac60929a52` (read-only).
**Ownership:** only `apps/web/src/features/shadowing/**` and
`apps/web/src/features/vocabulary/**`, plus this document. No `App.tsx`, shared
nav, flags, Voice runtime, Stitch write, or other worktree was touched. No merge,
deploy, publish, or ticket closure is part of this layer.

## What changed

### S03 — Shadowing (`/`, `/shadowing`)

- Kept the real two-pane studio: 16:9 YouTube player from the real IFrame API on
  the left, timed transcript from `GET /api/v1/videos/{id}/transcript` on the
  right; stacks below 768 px. Workspace is the 1200 px editorial measure.
- The active sentence is now visibly real: `active-tint` (`#EEF2FF`) row, 4 px
  `active` (`#4F46E5`) left border, mono timestamp from the cue and an
  `Active` label; the compact preview under the player uses the same treatment.
- Speed and Loop are a compact cluster beside the active line. Existing hooks,
  refs, keyboard shortcuts (`[`, `]`, `r`, `l`), replay/loop/speed behavior and
  every existing supported rate (`0.5, 0.75, 1, 1.25, 1.5, 2`) are unchanged.
- Transcript heading uses Newsreader; nothing from the café Stitch sample is
  bundled. The repository's test video is the E2E fixture `dQw4w9WgXcQ`; it is
  not the café design sample, and it is never hardcoded into the app.

### S04 — Vocabulary (`/vocabulary`)

- Feature-local palette replaced olive/paper/clay with the exact Modern
  Editorial tokens; 12 px panels, 8 px controls, 1 px rules, minimal shadow,
  indigo focus ring, Newsreader headword, Geist Mono IPA.
- Exam and CEFR filters remain two independent, compact radio groups; their
  order and `ALL` reset option are preserved (the existing keyboard/E2E
  contract depends on that order).
- "Listen (US)" is shown only when the catalog's own `audio.source` confirms an
  `en-US` voice (fixture: `edge_tts:en-US-AriaNeural`). Otherwise the control is
  just "Listen".
- The attested example now carries its real `provenance.source_name`. Collocations
  and a collapsed Morphology disclosure render only if the catalog actually
  returns those fields; the current contract does not, so they are absent
  rather than invented.
- Review actions, server-owned due dates, idempotency-key retry semantics,
  owner-scoped progress separation and the sign-in return target are untouched.

## Capability gap register (honest UI)

| Stitch request | Real capability | Decision |
|---|---|---|
| **Record Shadow / Hold Space** with mobile press-and-hold | No approved microphone or learner-audio capture scope for Shadowing; no retention/privacy decision. Stub audio capture would be fake and could start capturing audio without consent. | **Not implemented.** No Record button, no `getUserMedia`, no waveform animation. Needs approved privacy/mic scope plus touch equivalent before work can start. |
| **0.9x** speed | YouTube IFrame API exposes only player-reported rates; official docs say unsupported values are rounded toward 1, and `getAvailablePlaybackRates()` does not report 0.9. | **Not offered.** Existing rates and `filterSupportedPlaybackRates` are preserved; a unit test pins 0.9 out. Add only after a real player reports it. |
| **Focus Objective** callout | No focus/objective field in the transcript API. | **Not rendered.** Would be invented copy. |
| **Café café transcript / 01:21** | Stitch fixture only. | **Not bundled.** Live cues and timestamps come from the API. |
| **Collocations, collapsed morphology** | Absent from `CatalogCard` / catalog fixture. | Conditional renderers added; currently render nothing. |
| **"42" due badge / 14-of-25 pace** | No due-count endpoint; only real per-card `dueAt` from review progress. | **No aggregate count.** Only the real per-card saved/due state is shown. |
| **Study / Review as separate tabs** | The current screen reads a card (study) and rates it (review) in one real flow; no distinct second data source exists. | Not split into fake tabs in this layer; needs a separate flow decision. |
| **US audio for every card** | Accent is per-card in `audio.source` only. | Label is derived per card; no global US claim. |

## Standalone live setup / acceptance inputs

These are inputs for a human acceptance run, kept separate from the technical
evidence below.

1. `make setup` once, then start the backend and frontend directly (there is no
   root `pnpm dev`): `make dev-backend` and `make dev-frontend`, or `make dev`.
2. Shadowing: open `/`, paste a real YouTube URL (repository test video
   `https://www.youtube.com/watch?v=dQw4w9WgXcQ`; do **not** use the café design
   sample), choose **Load video**, then confirm: 16:9 player; transcript beside
   it; the cue at the current time is indigo-tinted with an indigo left border
   and a mono timestamp; **Replay**, **Loop**, **Speed** and **Previous/Next**
   act on that real sentence; below 768 px the transcript stacks under the
   player. There is no Record control.
3. Vocabulary: open `/vocabulary` (set `VITE_ENABLE_VOCABULARY=true` for the
   Vite build/serve). Confirm IELTS/TOEIC and B1/B2 filter independently, the
   headword is Newsreader and IPA mono, "Listen (US)" appears only for an
   en-US catalog source, the example shows its real source, no collocations or
   morphology block appears for the curated catalog, and no invented due count
   appears. Ratings, Retry save, sign-in return and two-account separation must
   behave exactly as before.

## Technical evidence

Command results are recorded in the handoff message to the coordinator, not
in this file. Focused checks used the repo's own commands: `pnpm --filter web
test`, `pnpm --filter web build`, and Playwright with a fresh Vite server from
this worktree on port 5273 (the shared 5173 server was stale). The full gate
`make check` was run at the committed head.
