# Google Stitch prompt pack — Modern Editorial (Story #80 / UI-1)

**Purpose:** copy-ready prompt text for the coordinator, who is the sole writer of
the shared Stitch project `3772675253905184894`. Nothing in this file authorizes a
remote write from the `voice-80` branch. The contract these prompts implement is
[DESIGN.md](DESIGN.md); canvas titles, slugs and the seven existing resource IDs
must not change. S08–S11 are new canvases whose IDs the coordinator records in
[README.md](README.md) after creation.

**Application order:** (1) replace the design system, (2) edit S01–S07 in place,
(3) generate S08–S11 as new screens, (4) add a 390 px frame per feature slug,
(5) verify with the checks at the end of this file, (6) record new IDs in README.

---

## 0. Shared preamble — prepend verbatim to EVERY screen prompt below

```
Apply the Modern Editorial design contract. Use exactly these tokens: canvas #FAFAFA; cards/sheets #FFFFFF; secondary surfaces #F4F4F5; primary ink #18181B; secondary ink #52525B; all borders and dividers 1px #E4E4E7; AI / audio / active / focus / current selection #4F46E5; active tint #EEF2FF; success #16A34A; danger #DC2626. Replace any olive, warm paper, clay, 10px or 14px radius, four-item nav, decorative badge, footer, or fake metric from the previous design.

Typography: Geist at 14–15px for UI controls, labels, tables and metadata; Newsreader for page headings, lesson titles, lesson/dialogue reading copy and headwords; Geist Mono for IPA phonetics, timestamps (e.g. 01:21), page references and numeric refs. Keep reading copy to a 60–70 character measure, left aligned, not stretched across the workspace.

Layout: centered 1200px desktop workspace with 24px gutters; 8px radius on buttons and small controls, 12px radius on panels/cards/editors; 1px #E4E4E7 borders; minimal shadow (prefer none; at most 0 1px 2px rgb(24 24 27 / 0.04)). Below 768px stack panes in task order, keep the primary action visible after scroll, and make every tap target at least 44px. Keep keyboard focus visible; honor prefers-reduced-motion; animate a waveform only while the mic is active and playback only while audio is playing.

Navigation: one sticky header on EVERY screen with exactly five links in this exact order — Dashboard, Voice, Shadowing, Vocabulary, Courses. Active item uses #4F46E5 text on #EEF2FF plus aria-current="page". Brand on the left, nav in the middle, identity control in normal flow on the right — never a fixed overlay. No footer. No decorative badges, "NEW" pills, invented counts, fake progress, or buttons that do nothing.

Data rule: any number or sample phrase in this prompt is an EXAMPLE FIXTURE for visual design only. Label it as example content in the design. The real app reads real data or shows an honest empty state. Never present fixtures as live metrics.
```

---

## 1. Design system replacement — run first

**Stitch action:** upload this repository's `docs/ui/DESIGN.md` to project
`3772675253905184894`, then create/display a design system from it, then apply it
to all eleven screens. Use the existing S01 canvas instance for the
"create from DESIGN.md" step. Record the returned asset ID in `README.md`.

**Prompt text (also usable to regenerate by text):**

```
Create a light-mode design system named "English Learning · Modern Editorial" for a focused English shadowing and vocabulary workspace. Body font Geist, headline font Newsreader, monospaced accent Geist Mono. Colors: canvas #FAFAFA; card #FFFFFF; secondary #F4F4F5; primary ink #18181B; secondary ink #52525B; border #E4E4E7; accent (AI/audio/active/focus) #4F46E5; accent tint #EEF2FF; success #16A34A; danger #DC2626. Radii: 8px buttons and controls, 12px panels and cards. Borders: 1px #E4E4E7. No heavy shadows. One sticky header with Dashboard → Voice → Shadowing → Vocabulary → Courses; active state is #4F46E5 on #EEF2FF with aria-current="page". Reading copy uses a 60–70ch measure. Below 768px panes stack, tap targets are at least 44px, reduced motion is honored. No footer, decorative badges or invented metrics. This supersedes the older olive "Quiet Workspace" system.
```

---

## 2. S01–S07 — edit existing canvases in place (preserve IDs)

For each, prepend the shared preamble, keep the exact canvas title, and use the
prompt below. These are edits, not new screens.

### S01 — `S01 · gemma-voice · Conversation`

```
Voice conversation screen. A narrow, centered conversation column on the #FAFAFA canvas. A live waveform sits centered over a short greeting; it is the only motion and must read as active only while the microphone is on. Show one assistant turn and one learner turn in the affect-effect transcript style (clear speaker labels, Newsreader for the message text, Geist Mono for timestamps). A Replay control sits immediately after the latest turn. Dock a bottom action row with three explicitly labeled actions: "Start hands-free", "Type instead", "New conversation". No badges, no footer, no fake session count.
```

### S02 — `S02 · gemma-voice · Reconnecting`

```
Use the EXACT S01 shell, column width, typography and affect-effect transcript — change nothing about geometry. Add one reconnect alert inside the conversation column (not a full-page spinner) with a short plain-language message and three labeled actions: "Retry", "Switch to text", "End". The latest useful transcript stays visible behind the alert. Preserve focus visibility and the docked action row from S01. No badges, no footer.
```

### S03 — `S03 · shadowing · YouTube practice`

```
A 16:9 café video occupies the left pane; a timed transcript occupies the right pane. The selected sentence is active at 01:21 (Geist Mono timestamp) with a #EEF2FF row and a #4F46E5 marker. Speed and Loop controls sit with the player, each labeled and keyboard reachable. A sticky "Hold Space" control is visible without covering the nav; label its purpose. Add a 390px frame where the transcript stacks below the video in that order and the Hold Space control has an equivalent press-and-hold touch affordance. Below 768px keep Replay/Loop/speed reachable after scroll. Fixture: the café transcript and 01:21 are example content. No footer, no decorative badges.
```

### S04 — `S04 · vocabulary · Study and review`

```
Vocabulary catalog with compact filters (level, topic, status) in one restrained row above an editorial list. Two distinct tabs: "Study" and "Review", with Review active. Each list row shows a Newsreader headword, an ambiguity/sense marker, Geist Mono IPA phonetics and a "US audio" control, collocations, one attested example sentence, and a collapsed "Morphology" disclosure. Per-card review controls use explicit labels (Again / Hard / Good / Easy or the approved equivalent). Counts shown are example fixtures (e.g. 25 of 42 cards) and must look like example data. 390px frame: filters, tabs then list; 44px tap targets. No badges, no footer.
```

### S05 — `S05 · textbook-library · Upload and select pages`

```
Textbook library authoring entry. An upload control, a chapter selector with "Chapter 2" chosen, a page preview showing a sample page with a Geist Mono page reference, an extracted-terms list, and a clearly labeled "Create lesson" action. Keep "learn" and "author" visually distinct — this is the author path. The sample textbook and Chapter 2 are fixtures; treat their content as example data. Stack upload, chapter, preview and terms below 768px. No footer, no decorative badges.
```

### S06 — `S06 · lesson-authoring · Draft and review`

```
Lesson authoring workspace: a draft form on the left and read-only source references from the same Chapter 2 sample beside it on the right. Two separate, explicitly labeled actions — "Save draft" and "Approve lesson" — with distinct visual weight and effect. Fields are labeled; help text below fields. Show one concessive-clause example in the source pane and a draft exercise in the form. 390px frame stacks draft above source. No footer, no badges, no fake publish state.
```

### S07 — `S07 · course-study · Study by chapter`

```
Course study view: a progress rail and syllabus on the left, the lesson body on the right. The lesson is about concessive clauses and offers three clearly separated exercise modes: "Dialogue", "Rewrite", "Complete". Progress is a quiet linear indicator, not a decorative badge, and its value is example fixture data. Below 768px stack syllabus above lesson body. Keep the current exercise action visible after scroll. No footer.
```

---

## 3. S08–S11 — generate four new canvases

Use the same project and the Modern Editorial design system asset. Keep these
titles and slugs exactly; the coordinator records the returned resource IDs.

### S08 — `S08 · dashboard · Overview`

```
Dashboard overview. Exactly three summary cards across the top — Voice sessions, Shadowing sentences, Vocabulary review — each with a short label and a value area that reads as example fixture data, never as a live metric. Below them, two prominent quick-start actions: "Start voice session" and "Practice a YouTube video". Calm Newsreader heading, generous whitespace, no hero panel, no footer, no decorative badges. 390px frame: three cards stack, then the two actions, each at least 44px tall.
```

### S09 — `S09 · shadowing-library · Saved videos`

```
Shadowing library. A single labeled URL input (e.g. "YouTube URL") with a "Load video" action, above an editorial list of saved videos. Each row shows title, level, duration and progress as distinct columns; use Geist Mono for duration and progress values. Every value is example fixture data. Include an honest empty state treatment (e.g. "No saved videos yet") as an alternate frame under the same slug. 390px frame: URL field first, then rows as cards; 44px tap targets. No footer, no badges.
```

### S10 — `S10 · word-bank · Editorial table`

```
Word bank. A compact search field, a filter row, an "Add" action and a "Decks" control above an editorial table. Table rows use Newsreader for headwords, Geist Mono for IPA and page references, and 1px #E4E4E7 row rules. "Add to deck" is explicitly labeled and shown as a real action, not a decorative toggle. Deck membership is user-scoped; show an empty state for no decks. Fixture count (e.g. 25 of 42 cards) reads as example data. 390px frame: search, filters, then rows as cards; 44px tap targets. No footer, no badges.
```

### S11 — `S11 · recap · Session summary`

```
Session recap. A header showing session duration in Geist Mono. A list of saved terms, each with an explicit "Save term" action and a visible saved state. A separate "Phrasing suggestions" block with two or three concise suggestions derived from the session — example fixture phrases, labeled as examples. Two bottom actions, clearly distinguished: "Done" and "Start new session". Stack all blocks below 768px; 44px tap targets. No footer, no badges, no invented score.
```

---

## 4. Mobile frames

For each feature slug (`gemma-voice`, `shadowing`, `vocabulary`,
`textbook-library`, `lesson-authoring`, `course-study`, `dashboard`,
`shadowing-library`, `word-bank`, `recap`), add a **390 px** frame under the same
canvas title and slug. It must show the same five-item nav in the same order,
stacked panes, 44 px targets, visible focus, no horizontal overflow, and no
footer or decorative badges.

---

## 5. Coordinator verification before accepting the Stitch work

1. Eleven design canvases with the exact titles in `DESIGN.md` §8; seven original
   resource IDs unchanged; four new IDs pasted into `README.md`.
2. New design system asset ID recorded in `README.md`; token values match §2 of
   `DESIGN.md` exactly; no olive/paper/clay remnants.
3. All eleven screens (desktop + 390 px) share the five-link nav in the exact
   order with a single active state; no extra nav item and no footer.
4. 8 px buttons / 12 px panels / 1 px `#E4E4E7` borders; Geist / Newsreader /
   Geist Mono roles correct; reading copy visually measured to 60–70ch.
5. No fake counts, progress, saved states or "coming soon" badges; fixture
   values are visibly example data.
6. Reduced-motion and focus-visible states represented; S03 mobile shows a real
   tap-equivalent for Hold Space when recording is supported.
