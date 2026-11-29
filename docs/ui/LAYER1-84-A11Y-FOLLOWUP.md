# Layer 1 a11y follow-up — UI #84 (S03 / S04)

**Branch / worktree:** `voice-84` / `modern-editorial-ui`
**Integration base:** `4fc02f9ec063f81661a5c8023f2c40d41d3842ed`
**Prior Layer 1 head:** `fad3db2734f6ab70ba30ebc89c34abbc31cff871`
**Authority:** Layer 2 required fixes on blocked UI #84; `docs/ui/DESIGN.md` §2
(danger token) and WCAG 2.2 AA 1.4.3 / 4.1.3.

Scope is limited to the two required accessibility fixes plus narrow regression
verification. No merge, publish, flag, deployment, ticket closure, shared nav,
App shell, Voice runtime or unrelated baseline cleanup is included. The
untracked generated directories `apps/web/test-results/` and
`packages/shared-contracts/.turbo/` were preserved untouched.

## Standalone acceptance inputs (minimal)

These are for a human acceptance run, kept separate from the technical evidence
below. The delivery SHA is reported in the handoff message.

1. **Shadowing live-region scope.** Open `/` or `/shadowing` with a real timed
   transcript (repository fixture `https://www.youtube.com/watch?v=dQw4w9WgXcQ`).
   Let cues advance and use Replay / Loop / Speed / Previous / Next. With a
   screen reader, the active sentence text and the transport controls keep their
   visible/accessible names and states, but are **not** announced on every cue.
   Only the dedicated hidden status region announces deliberate state such as
   `Looping on.` / `Looping off.` and `In caption gap.`.
2. **Vocabulary audio-error contrast.** On `/vocabulary`, make the pronunciation
   request fail (block `**/vocabulary/catalog/*/audio`) and press **Listen**.
   The error copy "Pronunciation audio didn't play. Check your sound or try
   again." stays visible in red on a light-red tint, and **Retry pronunciation**
   still works when the request succeeds. The text is legible at AA contrast.

## Technical evidence

### 1. ShadowingControls status-region scope

`apps/web/src/features/shadowing/ShadowingControls.tsx` no longer puts
`aria-live="polite"` on the wrapper that contains the changing transcript
preview. There is exactly one live region in the component: a stable, persistent
`sr-only` `<p role="status" aria-live="polite" data-testid="shadowing-status-live">`
that is present on every render. Its content is derived only from `isLooping`,
`inGap` and the no-captions state — never from `activeSentence.en` and never from
transport controls. The visible sentence count/range, the `Active` preview, all
button labels, `aria-pressed`, `aria-keyshortcuts` and the speed `aria-label`
remain unchanged and outside the live region.

Narrow regression coverage in `TranscriptPane.test.ts` asserts: exactly one
`aria-live` in the rendered markup; no transcript text or transport label inside
the live region; identical live-region text when only the active cue changes;
and distinct text when loop/gap state changes.

### 2. Vocabulary audio-error contrast

`apps/web/src/features/vocabulary/vocabulary.css` keeps
`--vocab-danger: #dc2626` for borders, tints and icons (palette semantics
unchanged) and adds `--vocab-danger-text: #b91c1c` for text on the 10% danger
tint. The audio error in `VocabularyPage.tsx` uses the darker text token; the
error copy and retry behavior are unchanged.

| Combination | Foreground | Background | Ratio | AA (≥4.5:1) |
|---|---|---|---|---|
| Layer 2 finding (`text-[var(--vocab-danger)]` on 10% tint over white) | `#dc2626` | ≈`#fce9e9` | **4.13:1** | Fail |
| Fixed (`text-[var(--vocab-danger-text)]` on same tint) | `#b91c1c` | ≈`#fce9e9` | **5.53:1** computed and **5.53:1** browser-measured | Pass |

Both ratios use WCAG relative luminance. The computed value comes from
`audioErrorContrast.test.ts` (10% sRGB composite of the CSS tokens). The browser
value comes from Chromium via Playwright (`measuredAudioErrorContrast` in
`vocabulary-study.e2e.ts`): it paints the computed `background-color` / `color`
strings into a 1x1 canvas and reads back the composited sRGB pixels. That is
needed because Tailwind v4 can serialize computed colors as `oklab()` /
`color(srgb ...)`; the earlier numeric RGB regex misread those channels and
under-reported the ratio as 5.16:1. Both measurements now agree at 5.53:1.
`audioErrorContrast.test.ts` also pins the old combination below 4.5:1.

### 3. Pre-existing findings — classification (not waived as new defects)

| Finding | Evidence | Classification |
|---|---|---|
| Route-once check at `vocabulary-review.e2e.ts:315` fails (`vocab-error` not visible) | Reproduced identically on exact base `4fc02f9` (fresh ports 5263/8039/8129) and on the new head (`playwright.vocabulary.live.config.ts`, ports 5252/8028/8118). `git diff 4fc02f9..HEAD` shows no E2E file changes. Consistent with base StrictMode double-fetch consuming the one-shot route mock. | **Pre-existing baseline**; not introduced by #84. Left unchanged — fixing the test is unrelated baseline cleanup. |
| Base landmark findings (only `banner` + `main`, no `contentinfo`) | Playwright accessibility snapshots from both runs above contain the identical landmark set. `git diff 4fc02f9..HEAD` shows no `App.tsx` / shared-component changes. | **Pre-existing baseline**; unchanged by #84. Left out of this change. |

No new defect was waived: both findings were reproduced on the exact base before
being classified, and neither is touched by this follow-up.

### 4. Verification surfaces

- `pnpm --filter web test` — unit/regression tests including the two narrow pins.
- `pnpm --filter web build` — TypeScript + production bundle.
- `make check` — full gate at the committed head.
- `playwright.vocabulary.config.ts` (port 5236) — pronunciation-failure E2E with
  the in-browser contrast assertion.
- `playwright.vocabulary.live.config.ts` (5252/8028/8118) and the temporary base
  config (5263/8039/8129) — route-once classification. None of the prior
  verifier's 5281/8081/8121 were used.

### 5. Layer 1 follow-up — test-only corrections (post-Layer 2)

Layer 2 confirmed both production fixes in Chromium. Two E2E-side corrections
were needed; neither touches production code.

- `apps/web/e2e/shadowing.e2e.ts` — the new `sr-only` status `<p>` renders
  `"Looping off. In caption gap."`, so the substring locator
  `getByText("In caption gap")` matched both it and the visible chip and failed
  in strict mode. Reproduced on a fresh dedicated Vite server (port 5277), then
  scoped the locator with `{ exact: true }`, which matches only the chip. The
  real behavior assertion (gap chip visible, sentence stays at 2 of 3) is
  unchanged.
- `apps/web/e2e/vocabulary-study.e2e.ts` — `measuredAudioErrorContrast` no longer
  parses computed color strings as RGB; Chromium composites them through a 1x1
  canvas, yielding the same 5.53:1 as Layer 2 (the old parser reported 5.16:1).
  The AA `> 4.5` assertion is unchanged.

Final verification used fresh isolated ports 5279 (Shadowing) and 5239
(Vocabulary); none of 5291/8091/8191, 5293/8093/8193 or the earlier verifier
ports were reused. Temporary runner configs are verification-only and are not
part of this change.
