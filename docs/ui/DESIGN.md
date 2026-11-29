# Design System: English Learning

## 1. Visual theme and atmosphere

A quiet language-learning workspace with warm paper surfaces and a single olive accent. Voice and shadowing keep the active turn or sentence in focus. Authoring screens use denser editors and place the source beside the draft.

## 2. Color palette and roles

- Paper `#F7F5EF` for the application canvas.
- Sheet `#FFFEFA` for content and controls.
- Ink `#23271F` for body text and strong headings.
- Muted ink `#5E6257` for supporting text, timestamps, and metadata.
- Linen rule `#E0DDD1` for dividers and borders.
- Olive `#4C643C` for primary actions, links, focus, and current selections.
- Soft olive `#EAF0E0` for selection backgrounds and contextual notes.
- Clay `#9D2E25` for error text with an icon or label. Reserve it for errors.

## 3. Typography

Use Geist for controls and body text at 15–16 px. Use Newsreader for learner-facing page headings and lesson titles, with Geist for authoring controls and table text. Use Geist Mono for timestamps and page references. Body paragraphs max out near 65 characters per line.

## 4. Components

- The same English Learning navigation appears on every screen. Its destinations are Voice, Shadowing, Vocabulary, and Courses. Courses contains the textbook library, lesson authoring, and course reader.
- Use 10 px button corners and 14 px panel corners with 1 px borders. Make the main action easy to find and spell out its effect.
- Label fields and controls. Pair status color with text. Keep transcript playback, retry, cancel, edit, review, and publish actions next to the content they affect.
- Use content-shaped loading states. Preserve the layout and the latest useful content during loading, reconnect, and retry.

## 5. Layout

Use a centered 1200 px desktop workspace with 24 px gutters and a shared header. Voice uses a focused conversation column. Shadowing uses video next to its timed transcript. Lesson authoring pairs a draft with the textbook source. Below 768 px, stack the panes in task order and make tap targets at least 44 px. Keep the current action visible after scrolling.

## 6. Interaction and motion

Keep transitions short and respect reduced-motion preferences. Animate listening only while the microphone is active and playback only while audio is playing. Use opacity and transforms. Keep keyboard focus visible, label icon buttons, and give audio controls readable states.

## 7. Avoid

Avoid visual clutter, neon effects, decorative badges, fake metrics, placeholder lorem ipsum, oversized hero panels, pure black, and unrelated promotions. Use realistic photos only where the feature calls for media, such as a video still. Do not add navigation destinations without a feature that uses them.
