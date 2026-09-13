# EL-1-shadowing-ui — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket / parent:** EL-1-shadowing-ui

## Purpose
Replace the health-only shell with a shadowing workspace: user pastes a YouTube URL, sees the embedded video, and a demo EN+VI sentence panel beside it (olive shadcn theme), so layout and player UX are proven before real transcript integration.

## Constraints
- FE only for this ticket’s product UI (`apps/web`); keep Vite + React + TS + shadcn
- Theme: shadcn style `new-york`, **baseColor `olive`**
- EN+VI content is **demo/fixture** only — not from YouTube captions or backend
- Layout: desktop video | transcript; mobile video above, sentences below
- No auth; no mic/STT; no vocabulary

## Do
- Apply olive theme tokens (migrate/update shadcn CSS variables + `components.json`)
- URL input → parse YouTube video id → embed player (IFrame / react-youtube or equivalent)
- Demo sentence list (EN + VI) in a side panel; visual active-sentence pattern (accent bar / highlight)
- Responsive split layout as above
- Keep a stable FE seam for future real sentences (e.g. `Sentence[]` prop/fixture module) so later tickets swap data without redesign

## Do not
- Fetch or store real captions/translations
- Call backend for transcripts (health proxy may remain unused by this page)
- Implement recording, pronunciation scoring, or vocab “add word”
- Invent a second design system beyond olive shadcn tokens

## Out of scope
- Backend video/sentence APIs and Alembic models for lessons
- Auto-caption / machine translation
- Pronunciation ticket
- Production YouTube API key flows

## Impacted range

| Touches | Does not touch |
|---------|----------------|
| `apps/web` theme CSS, shell/`App` or shadowing page, demo fixture, YouTube embed | `apps/backend` domain logic, SRS real transcript pipeline, mic |

## Flow

```mermaid
flowchart TD
  A[User dán YouTube URL] --> B[FE lấy video id + embed]
  B --> C[Hiện player]
  C --> D[Panel demo EN + VI cạnh / dưới]
  D --> E[Highlight câu đang chọn hoặc đang theo]
```

| Step | Input | Uses | Output |
|------|--------|------|--------|
| Dán URL | YouTube link | parse id | video id hoặc lỗi URL |
| Embed | video id | YouTube IFrame | video phát được |
| Demo panel | fixture sentences | layout + olive tokens | EN trên / VI dưới từng câu |
| Active | click câu hoặc sync nhẹ | highlight pattern | câu hiện tại rõ ràng |

## Seams & Testing
**Seams under test (confirmed):**
- `ParseYouTubeId` — valid URLs yield id; invalid → user-visible error (unit test on pure function)
- `ShadowingShellRenders` — with fixture + sample id, page shows player region + at least one EN and one VI string (component/rtl or smoke)

**Out of test (intentional):**
- YouTube IFrame playback quality / third-party flakiness
- Perfect time-sync with video currentTime (nice-to-have; click-to-select sentence is enough)

**Testing decisions:**
- External behavior: parse + render demo copy
- Modules: web only
- Prior art: EL-0-stack shell

## Quality

**Security:** Only embed YouTube by **video id** (no arbitrary iframe URL). Do not execute user URL as script. No secrets.  
**Perf:** Non-goal for scale; page must load shell without blocking on backend transcript APIs (there are none).

**Ponytail:** URL → embed + demo panel + olive theme. No BE feature work.

## Done when
- [ ] Olive theme applied (`components.json` + CSS variables)
- [ ] User can paste YouTube URL and see embedded video for a valid link
- [ ] Demo EN+VI sentences visible beside/under video with active-sentence styling
- [ ] Desktop split / mobile stack layout works
- [ ] Fixture/`Sentence` shape is isolated for later real data swap
- [ ] Security/Perf line satisfied (AC or explicit N/A / Non-goal)

## Open questions
None — EN+VI demo-only confirmed; real integration deferred.
