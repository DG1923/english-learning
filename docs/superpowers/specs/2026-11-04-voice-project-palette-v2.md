# Voice Practice — project palette v2

**Status:** Implemented in the voice page; browser E2E evidence is recorded in the [demo report](../../research/voice-demo-e2e-2026-11-04.md).  
**Stitch:** https://stitch.withgoogle.com/projects/9275437902344684905  
**Final screen ID:** `da418841c90c4c36ab3e34cba9ccf072` — text-only actions, correct sans-serif and project palette. Earlier screens in the project are intermediate drafts.  
**Generator:** `GEMINI_3_8_FLASH`, the strongest model exposed by this Stitch tool.

Review artifacts: [desktop screenshot](voice-project-palette-v2/desktop.png) · [standalone HTML reference](voice-project-palette-v2/desktop-stitch.html). The HTML is a static design export, not a functioning lesson. It uses Tailwind's CDN for preview only; do not add that CDN to the application. The local export removes failed generated icon-font labels and uses text-only actions.

This proposal replaces the earlier forest-teal / Speakwell direction with the app's existing identity. The single topic remains **travel in London**, following the [single-topic spec](2026-11-04-single-topic-web-voice-tutor-design.md). The latest user direction supersedes that spec's original placement: **LLM runs on the Debian server first; browser-local inference is deferred.** The user will test through Tailscale. End-to-end audio behavior remains an implementation verification item; this design does not establish that it works.

## Source of visual decisions

- `apps/web/src/index.css`: white background, near-black primary, warm stone secondary, existing light/dark token definitions, 10px base radius.
- `apps/web/src/features/shadowing/ShadowingPage.tsx`: centered `max-w-6xl`, compact English Learning eyebrow, 24px title, restrained two-column workspace.
- `apps/web/src/components/ui/button.tsx`: solid primary and outline buttons, medium radius, visible focus ring.
- `apps/web/src/features/voice/VoicePage.tsx` and `MissionBriefing.tsx`: existing session, listening, transcript, replay and end-session concepts.

| Role | Existing OKLCH | Approximate sRGB |
|---|---|---|
| Canvas/card | `oklch(1 0 0)` | `#ffffff` |
| Main text | `oklch(0.153 0.006 107.1)` | `#0c0c09` |
| Primary action | `oklch(0.228 0.013 107.4)` | `#1d1d16` |
| Primary text | `oklch(0.988 0.003 106.5)` | `#fbfbf9` |
| Muted surface | `oklch(0.966 0.005 106.5)` | `#f4f4f0` |
| Muted text | `oklch(0.58 0.031 107.3)` | `#7c7c67` |
| Border | `oklch(0.93 0.007 106.5)` | `#e8e8e3` |

The implementation should reuse CSS variables, not duplicate these approximations. Use system sans; no new font dependency. Main title 24px/semibold, transcript 16px with relaxed leading, small labels 12–14px. Container width 1152px, 24px gaps, 8–10px corners. No decorative accent color, floating orb, invented brand, side navigation, fake analytics or unrelated screens. A legible existing foreground token should replace muted text wherever the final contrast check requires it.

## Screen structure

1. Compact English Learning / Voice Practice header; outline End session action during a lesson.
2. Fixed topic bar: Travel in London; one sentence describing the lesson.
3. Conversation model selector: Qwen 2.5 · 0.5B / LFM 2.5 · 350M; Qwen initially selected. Exact `Q4_K_M` detail is subordinate. Status is attached to the selector.
4. Conversation takes about 72% of desktop workspace. Speaker labels, tutor question, learner transcript and a short inline correction make the exchange readable. Correction uses neutral background rather than error red.
5. A narrow Lesson notes column holds the fixed teaching focus and example phrase. It has no retrieval controls, diagnostic scores or claims that speech sounds were measured.
6. Voice controls sit below the transcript: current state, latest tutor question and one main action. The microphone is off between turns. No competing Start/Record actions.

Below 768px use one column. Keep header, topic, model status, latest conversation and voice control in that order; collapse lesson notes behind a native disclosure. Controls remain at least 44px high. No horizontal scrolling. Keep the last question visible without placing controls over transcript content. Use the existing dark tokens if dark mode is later implemented; this proposal is the current light theme.

## State and interaction contract

| State | Visible copy/action | Model switch and microphone |
|---|---|---|
| Not prepared | Selected server model + Start lesson | Switch enabled; mic off |
| Preparing server model | Preparing Qwen… / Preparing LFM… | Switch disabled; mic off; no browser download UI or fabricated percent |
| Ready before lesson | Model ready + Start lesson | Switch enabled; mic off |
| Permission required | Allow microphone; explain browser permission | Mic not shown as listening until permission succeeds |
| Between turns | Your turn + Start speaking | Switch enabled; mic off |
| Listening | Listening… + Stop speaking; interim words clearly provisional | Switch disabled; mic on |
| Recognizing | Recognizing your answer… | Switch disabled; mic off |
| Tutor thinking | Tutor is thinking…; retain learner transcript | Switch disabled; mic off |
| Tutor speaking | Tutor is speaking… + Stop playback | Switch disabled; mic off |
| Switching model | Preparing LFM…; existing conversation remains visible | Selected model applies on server before the next turn; mic off |
| Model load error | Couldn’t load LFM. Your conversation is saved. Retry / Return to Qwen | Keep or restore previous working model; never claim ready until actually restored |
| Mic error | Microphone access is blocked. Allow access in your browser, then try again. | Retry permission flow; mic off; transcript retained |
| Speech recognition error | Couldn’t catch that. Please try again. | Do not invent transcript or correct uncertain words |
| Tutor/audio error | Couldn’t finish this reply. Try again. | Retain transcript; allow retry; mic off |
| Ending/ended | Ending session… / Session ended | Stop capture/playback; transcript readable; offer new lesson |

Switching models never resets the fixed topic or transcript and only applies between turns. The selector controls the Debian server model, not a browser runtime. Do not expose Tailscale, server endpoints, model downloads or transport diagnostics in the learner flow. A status change is announced through a polite live region; errors use alerts. Keyboard focus, native disabled states and text labels are required. Do not express state through color alone. Only animate a waveform while real recording/playback is happening; respect reduced motion. End session remains reachable during recoverable errors.

## Review scope and verification

The redesigned desktop and mobile layouts are implemented in the existing voice page without adding dependencies. The referenced screenshots are visual references; the browser E2E report separately documents live server, microphone, model switch and playback evidence. The previous Stitch project is preserved.

Verified the local desktop export with the already-installed Playwright Chromium at 1440px: page scroll width equals viewport width, body font resolves to Arial/sans-serif, exactly one End session button, and no raw icon-name elements. Inspected the resulting PNG. Mobile collapse, minimum 44px targets and state transitions in the contract above still require implementation; the static desktop export is not responsive acceptance evidence.
