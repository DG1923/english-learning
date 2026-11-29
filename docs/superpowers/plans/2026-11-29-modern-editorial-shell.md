# Modern Editorial Shell Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Apply the Modern Editorial design contract to the shared app shell (tokens, one five-item nav, route selection) without changing feature behavior.

**Architecture:** Three UI-owned shell files carry the whole change: `index.css` defines exact tokens, `app-nav.tsx` renders one five-item nav whose visibility is flag-driven, and `App.tsx` composes that nav and selects pages while preserving every existing path and the identity return-target effect. Feature behavior stays inside its owning stream; the UI slice only restyles the frame around it. New screens are gated off until their data/capability prerequisites are met, so no screen in this plan ships a mock count or a fake action.

**Tech Stack:** Vite 8, React 19, TypeScript, Tailwind 4, Vitest 5, Playwright. Verify with `corepack pnpm --filter web run build|test|lint`, Playwright config as named, and `make check` for cross-area work.

**Spec:** `docs/ui/DESIGN.md` (contract), `docs/ui/STITCH-PROMPTS.md` (canvas prompts), `docs/ui/SCREEN-PREREQUISITES.md` (routes, flags, data, ownership). All three travel with this plan.

**Execution status:** PLANNING ONLY. UI-1 produces this document and the design files; no app source is edited and no Stitch write is made in `voice-80`. Do not execute the tasks below until the design contract is reviewed and the earlier gates allow UI-2.

## Global Constraints

- Base: `8345ef45d6ef5e4e2ac63a219203b855e1bd6800`; branch `voice-80`; worktree `modern-editorial-ui`. WIP = 1.
- Exact tokens: canvas `#FAFAFA`, card `#FFFFFF`, secondary `#F4F4F5`, ink `#18181B`, ink-secondary `#52525B`, border `#E4E4E7` at 1 px, active `#4F46E5`, active-tint `#EEF2FF`, success `#16A34A`, danger `#DC2626`. Minimal shadow only.
- Typography: Geist 14–15 px UI, Newsreader headings/lesson/reading/headwords, Geist Mono phonetics/time/page refs, reading measure 60–70ch.
- Layout: 1200 px centered, 24 px gutters, 8 px button / 12 px panel radii, stack below 768 px, 44 px min tap targets, visible focus, reduced motion.
- One nav, exact order **Dashboard → Voice → Shadowing → Vocabulary → Courses**; active = `#4F46E5` on `#EEF2FF` + `aria-current="page"`. No footer, no decorative badges, no fake counts.
- Preserve paths `/`, `/voice`, `/vocabulary` and the `VITE_ENABLE_VOCABULARY` flag. New destinations are additive flags and absent from the nav when off.
- Never hardcode 25/42 cards, 3/8 lessons, 8/24 sentences, 01:21, or Chapter 2 into production UI. Real data or honest empty state only.
- Edit only UI-owned files listed in `SCREEN-PREREQUISITES.md` §3. Evidence before done; no approval/deploy/merge/publish in this increment.

## Review Focus

These five failure modes are implied by the spec but not proven by the happy-path shell tests; each is pinned to a task below.

1. **Vocabulary sign-in return.** After the new nav is composed, a user signing in from `/vocabulary` must still land back on `/vocabulary` — Task 3 test.
2. **390 px nav integrity.** Five links in order, no horizontal overflow, visible focus, 44 px targets — Task 4 E2E.
3. **Merged S03 behavior survives the restyle.** Replay, loop, speed and selected-sentence playback must still work with token-only changes — Task 4 E2E.
4. **Flag-off means absent, not disabled/teaser.** Flagged-off new destinations must not render nav links or routes — Task 2 + Task 3 tests.
5. **No fake data on new surfaces.** Default nav/route state must not render S08–S11 with fixture counts; prerequisites gate them — Task 3 test plus `SCREEN-PREREQUISITES.md` §2.

## File Structure

- Modify `apps/web/src/index.css` — token layer only (`@theme inline` + `:root`); no behavior.
- Modify `apps/web/src/components/app-nav.tsx` — fixed `NAV_ITEMS` order, flag-driven visibility, active state, identity slot.
- Modify `apps/web/src/App.tsx` — page selection for legacy + canonical paths; preserve identity return effect verbatim.
- Create `apps/web/src/theme.test.ts` — pins exact token values from CSS source.
- Create `apps/web/src/components/app-nav.test.tsx` — pins order, active state, flag visibility, no footer.
- Create `apps/web/src/App.test.tsx` — pins routing and identity-return composition.
- Create `apps/web/e2e/shell-editorial.e2e.ts` — pins 390 px integrity and S03 regression.
- Do not touch `features/**`, `lib/features.ts`, build configs, backend, or Stitch.

---

### Task 1: Theme tokens

**Files:**
- Modify: `apps/web/src/index.css`
- Test: `apps/web/src/theme.test.ts`

**Interfaces:**
- Consumes: nothing (first task).
- Produces: CSS custom properties and Tailwind theme aliases consumed by Task 2/3 and the nav E2E. Names: `--canvas`, `--card`, `--surface-secondary`, `--ink`, `--ink-secondary`, `--rule`, `--active`, `--active-tint`, `--success`, `--danger` (each exact hex from Global Constraints).

- [ ] **Step 1: Write the failing test** in `apps/web/src/theme.test.ts`: import `index.css?raw` with Vitest and assert the source contains each exact declaration (`#FAFAFA`, `#FFFFFF`, `#F4F4F5`, `#18181B`, `#52525B`, `#E4E4E7`, `#4F46E5`, `#EEF2FF`, `#16A34A`, `#DC2626`), plus `--radius` producing 8 px buttons and 12 px panels, and the absence of the retired olive token `#4C643C` and paper token `#F7F5EF`.

- [ ] **Step 2: Run it to verify it fails**

Run: `corepack pnpm --filter web run test -- src/theme.test.ts`
Expected: FAIL with missing declarations.

- [ ] **Step 3: Implement tokens in `apps/web/src/index.css`**

Replace the `:root` block values and `@theme inline` aliases with the exact Global Constraints tokens. Keep the existing Tailwind alias names where they map (`--color-background`→canvas, `--color-card`→card, `--color-muted`→surface-secondary, `--color-foreground`→ink, `--color-muted-foreground`→ink-secondary, `--color-border`→rule, `--color-ring`/`--color-accent`→active, `--destructive`→danger). Add `--radius-button: 0.5rem` (8 px) and `--radius-panel: 0.75rem` (12 px). Leave `.dark` untouched unless the owner approves a dark contract; do not introduce one here.

- [ ] **Step 4: Run the test and build to verify they pass**

Run: `corepack pnpm --filter web run test -- src/theme.test.ts` then `corepack pnpm --filter web run build`
Expected: PASS, build clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/index.css apps/web/src/theme.test.ts
git commit -m "feat(ui): apply Modern Editorial tokens to shell"
```

---

### Task 2: Five-item navigation

**Files:**
- Modify: `apps/web/src/components/app-nav.tsx`
- Test: `apps/web/src/components/app-nav.test.tsx`

**Interfaces:**
- Consumes: tokens from Task 1.
- Produces: `AppNav({ currentPath, flags, children })` where `flags: { dashboard: boolean; voice: boolean; shadowing: boolean; vocabulary: boolean; courses: boolean }`. Exports `NAV_ITEMS` (exact order/href/match) and `currentSection(path)` for Task 3. Each item has `data-testid="nav-<key>"` and `aria-current="page"` only when active. `data-testid="app-nav"` on the header.

- [ ] **Step 1: Write the failing test** in `apps/web/src/components/app-nav.test.tsx` using `renderToStaticMarkup` + `createElement` (the existing `VoicePage.test.tsx` pattern). Assert with all flags true: exactly five anchors, href order `/dashboard`, `/voice`, `/shadowing`, `/vocabulary`, `/courses`; label order Dashboard, Voice, Shadowing, Vocabulary, Courses; exactly one `aria-current="page"` and it matches `currentPath`; active item carries the active-tint class; no `<footer>` string; each nav link carries a `min-h-11` (44 px) class. With `{ dashboard: false, courses: false }`, assert only three links render and no "coming soon" text appears.

- [ ] **Step 2: Run it to verify it fails**

Run: `corepack pnpm --filter web run test -- src/components/app-nav.test.tsx`
Expected: FAIL (component has three links and no `flags` prop).

- [ ] **Step 3: Implement `AppNav` in `apps/web/src/components/app-nav.tsx`**

Define `NAV_ITEMS` with hrefs `/dashboard`, `/voice`, `/shadowing`, `/vocabulary`, `/courses` and match keys `dashboard|voice|shadowing|vocabulary|courses`. Filter by `flags[key]`. `currentSection` maps `/dashboard`, `/voice`, `/shadowing` (and legacy `/`), `/vocabulary` (and `/vocabulary/bank`), `/courses` (and subpaths) to their keys. Render a single `<header data-testid="app-nav">`, brand link left, `<nav aria-label="Primary">` center, `children` slot right in normal flow. Active class: `bg-active-tint text-active`; inactive: `text-ink-secondary hover:bg-active-tint`. Use `min-h-11` for 44 px, `rounded-lg` (8 px), and never render a footer.

- [ ] **Step 4: Run the test to verify it passes**

Run: `corepack pnpm --filter web run test -- src/components/app-nav.test.tsx`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/components/app-nav.tsx apps/web/src/components/app-nav.test.tsx
git commit -m "feat(ui): single five-item editorial nav"
```

---

### Task 3: Shell routing and identity return

**Files:**
- Modify: `apps/web/src/App.tsx`
- Test: `apps/web/src/App.test.tsx`

**Interfaces:**
- Consumes: `AppNav`/`NAV_ITEMS`/`currentSection` from Task 2; tokens from Task 1; existing `isVocabularyEnabled`, `useIdentity`, `consumeReturnTarget`.
- Produces: `App()` unchanged export. It passes a `flags` object to `AppNav` and keeps `ShadowingPage`, `VoicePage`, `VocabularyPage` as the only rendered pages in this increment. New screens remain unrendered until their flags and data sources exist.

- [ ] **Step 1: Write the failing tests** in `apps/web/src/App.test.tsx` using `renderToStaticMarkup` + stubbed `window` (as `VoicePage.test.tsx` does) and `vi.mock` for the feature pages. Assert: path `/` and `/shadowing` both render the shadowing page; `/voice` renders voice; `/vocabulary` with `VITE_ENABLE_VOCABULARY=true` renders vocabulary; `/vocabulary` with the flag off falls back to shadowing; `/dashboard` and `/voice/recap` with their flags off do not render any new screen and show no fixture count (`25`, `42`, `01:21`); the nav receives the correct `flags` object; and the identity return-target effect body is still present in the source (assert `consumeReturnTarget()` call exists in `App.tsx?raw`) so the OIDC round trip is not dropped.

- [ ] **Step 2: Run it to verify it fails**

Run: `corepack pnpm --filter web run test -- src/App.test.tsx`
Expected: FAIL (no `flags` prop, no `/shadowing` branch).

- [ ] **Step 3: Implement routing in `apps/web/src/App.tsx`**

Keep the existing `useEffect` popstate listener and the identity return-target effect byte-for-byte. Compute `flags` from existing/new predicates in `apps/web/src/lib/features.ts` **by importing only already-exported functions**; do not edit that shared file in this branch — treat missing predicates as `false` (the additive predicates are integrated by the coordinator). Render `AppNav currentPath={path} flags={flags}` for every page (remove the separate unflagged identity header branch so there is exactly one shell). Select: `/vocabulary*` → `VocabularyPage` when enabled; `/voice*`, except `/voice/recap` while `VITE_ENABLE_RECAP` is absent → `VoicePage`; everything else → `ShadowingPage` (covers `/` and `/shadowing`). Do not import or create S05–S11 components.

- [ ] **Step 4: Run the tests, lint and build to verify they pass**

Run: `corepack pnpm --filter web run test -- src/App.test.tsx`, then `corepack pnpm --filter web run lint`, then `corepack pnpm --filter web run build`
Expected: PASS on all three.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/App.tsx apps/web/src/App.test.tsx
git commit -m "feat(ui): one editorial shell over preserved routes"
```

---

### Task 4: Regression coverage at 390 px and on S03

**Files:**
- Create: `apps/web/e2e/shell-editorial.e2e.ts`

**Interfaces:**
- Consumes: the shell from Tasks 1–3; existing mock YouTube harness in `apps/web/e2e/shadowing.e2e.ts` (reuse `installMockYouTubePlayer` / route mocks by copying the helper or importing if exported — do not modify that file).

- [ ] **Step 1: Write the failing E2E tests** with three named cases:
  - `shell keeps five nav links in order with a single active state at 390px` — set viewport 390×844, `page.goto("/")`, assert `app-nav` has exactly five links in the fixed order, `nav-shadowing` has `aria-current="page"`, `document.documentElement.scrollWidth <= clientWidth`, every nav link's bounding box height ≥ 44, and no `<footer>` in the DOM.
  - `shell preserves S03 replay, loop and speed after restyle` — install the mock player, load a transcript, select a sentence, press Replay (seek equals the selected start), toggle Loop (aria-pressed true), set speed to 1.25 and assert the mock player rate; mirror the existing assertions in `shadowing.e2e.ts` without changing its file.
  - `vocabulary sign-in return still lands back on vocabulary` — stub the identity config/session according to the existing vocabulary E2E setup, start at `/vocabulary`, complete the mocked signed-in state, assert final pathname is `/vocabulary` and nav active item is Vocabulary.

- [ ] **Step 2: Run it to verify it fails**

Run: `corepack pnpm --filter web run test:e2e -- e2e/shell-editorial.e2e.ts` (with the dev server and API stub as in the existing E2E setup)
Expected: FAIL before the shell changes land; after Tasks 1–3, only genuine shell defects remain.

- [ ] **Step 3: Fix shell-owned defects only**

If a case fails, change only `index.css`, `app-nav.tsx` or `App.tsx`. A failure inside `features/**` is a regression for the owning stream — report it to the coordinator instead of editing that file.

- [ ] **Step 4: Run the full web gate to verify**

Run: `corepack pnpm --filter web run test`, `corepack pnpm --filter web run lint`, `corepack pnpm --filter web run build`, then `make check` before the integration handoff.
Expected: PASS; no previously merged S03/S04 behavior regressed.

- [ ] **Step 5: Commit**

```bash
git add apps/web/e2e/shell-editorial.e2e.ts
git commit -m "test(ui): shell regression at 390px plus S03 and login return"
```

---

## Self-review

- **Spec coverage:** tokens, nav, routes, flags, data rule and ownership all map to `DESIGN.md` §§2–8 and `SCREEN-PREREQUISITES.md`. S05–S11 implementation is intentionally absent (prerequisites not met, UI-1 is design-only).
- **Step scan:** each step asserts one checkable thing with exact values; no TBD bodies.
- **Type consistency:** `flags` keys and `NAV_ITEMS` match keys are identical in Tasks 2 and 3; token names identical in Tasks 1 and 4.
- **Review Focus:** all five items are pinned to Task 2/3/4 tests.
- **Proportion:** plan is shorter than the combined spec files and contains no copied implementation bodies.

## Handoff (evidence to record, not actions to take now)

- Branch/worktree/base: `voice-80` / `modern-editorial-ui` / `8345ef45d6ef5e4e2ac63a219203b855e1bd6800`.
- Design checks: the nine checks in `DESIGN.md` §10, plus the six Stitch checks in `STITCH-PROMPTS.md` §5 once the coordinator applies the prompts.
- Verification commands: `corepack pnpm --filter web run build|test|lint`, Playwright case above, `make check` for cross-area work.
- No Stitch write, approval, deploy, merge or publish is performed by this branch.
