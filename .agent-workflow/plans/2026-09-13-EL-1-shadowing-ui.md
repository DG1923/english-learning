# EL-1-shadowing-ui Implementation Plan

**Status (implement):** Verified 2026-09-13 — olive theme; vitest 3/3; `pnpm build` ok; ShadowingPage wired.

> For agentic workers: execute task-by-task via gsuper **gsuper-implement**. Steps use `- [ ]`.

**Goal:** YouTube URL embed + demo EN/VI panel + olive shadcn theme.  
**Architecture:** FE-only page in `apps/web`; fixture module for sentences; no backend transcript API.  
**Tech Stack:** Vite, React, TS, Tailwind, shadcn (`olive`), YouTube IFrame embed.

## Global Constraints

- `apps/web` only for product UI
- EN+VI = demo fixture
- Theme: new-york + olive
- No mic / STT / real captions / BE sentence APIs

## File map

| Path | Responsibility |
|------|----------------|
| `apps/web/components.json` | baseColor → olive |
| `apps/web/src/index.css` | olive CSS variables |
| `apps/web/src/lib/youtube.ts` | parse YouTube id |
| `apps/web/src/lib/youtube.test.ts` | ParseYouTubeId tests (vitest) |
| `apps/web/src/features/shadowing/types.ts` | `Sentence` type |
| `apps/web/src/features/shadowing/demo-sentences.ts` | fixture EN+VI |
| `apps/web/src/features/shadowing/ShadowingPage.tsx` | URL input + layout |
| `apps/web/src/features/shadowing/VideoPane.tsx` | embed |
| `apps/web/src/features/shadowing/TranscriptPane.tsx` | list + active |
| `apps/web/src/App.tsx` | render ShadowingPage |
| `apps/web/package.json` | vitest if missing |

---

### Task 1: Olive theme

**Blocked by:** None

**Files:**
- Modify: `apps/web/components.json`
- Modify: `apps/web/src/index.css`

**Interfaces:**
- Consumes: current shadcn setup
- Produces: olive CSS variables used by `Button` / future UI

- [ ] **Step 1:** Set `"baseColor": "olive"` in `components.json`
- [ ] **Step 2:** Apply olive theme CSS (CLI `pnpm dlx shadcn@latest migrate base-color --to olive` **or** paste official olive `:root` / `.dark` tokens into `index.css`)
- [ ] **Step 3:** Smoke — `pnpm run build` succeeds; app background/primary reflect olive (not purple)

---

### Task 2: ParseYouTubeId seam (TDD)

**Blocked by:** None (parallel with Task 1 OK)

**Files:**
- Create: `apps/web/src/lib/youtube.ts`
- Create: `apps/web/src/lib/youtube.test.ts`
- Modify: `apps/web/package.json` — add vitest + script if needed

**Interfaces:**
- Produces: `parseYouTubeId(input: string): string | null`

- [ ] **Step 1: Failing tests**

```ts
import { describe, expect, it } from "vitest"
import { parseYouTubeId } from "./youtube"

describe("parseYouTubeId", () => {
  it("parses watch URL", () => {
    expect(parseYouTubeId("https://www.youtube.com/watch?v=dQw4w9WgXcQ")).toBe(
      "dQw4w9WgXcQ",
    )
  })
  it("parses youtu.be", () => {
    expect(parseYouTubeId("https://youtu.be/dQw4w9WgXcQ")).toBe("dQw4w9WgXcQ")
  })
  it("returns null for garbage", () => {
    expect(parseYouTubeId("not-a-url")).toBeNull()
  })
})
```

- [ ] **Step 2: RED** — `pnpm exec vitest run src/lib/youtube.test.ts`
- [ ] **Step 3: Implement** `parseYouTubeId` (watch, youtu.be, embed URLs; reject non-id)
- [ ] **Step 4: GREEN** — same command PASS

---

### Task 3: Shadowing page UI (embed + demo transcript)

**Blocked by:** Task 1 (theme), Task 2 (parse)

**Files:**
- Create: `apps/web/src/features/shadowing/types.ts`
- Create: `apps/web/src/features/shadowing/demo-sentences.ts`
- Create: `apps/web/src/features/shadowing/VideoPane.tsx`
- Create: `apps/web/src/features/shadowing/TranscriptPane.tsx`
- Create: `apps/web/src/features/shadowing/ShadowingPage.tsx`
- Modify: `apps/web/src/App.tsx`

**Interfaces:**

```ts
export type Sentence = {
  id: string
  en: string
  vi: string
}
```

- Consumes: `parseYouTubeId`, `DEMO_SENTENCES`
- Produces: workspace UI

- [ ] **Step 1:** Fixture 3–5 demo sentences EN+VI
- [ ] **Step 2:** `VideoPane` — iframe `https://www.youtube.com/embed/{id}` only when id valid
- [ ] **Step 3:** `TranscriptPane` — list EN + VI; click sets `activeId`; olive accent bar on active
- [ ] **Step 4:** `ShadowingPage` — Input + Button submit; grid `lg:grid-cols-2`; stack on small screens
- [ ] **Step 5:** Wire `App.tsx` → `ShadowingPage`
- [ ] **Step 6: Verify** — `pnpm run build`; manual: paste a known YouTube URL → video + demo EN/VI visible

---

## Spec coverage

| Done when | Task |
|-----------|------|
| Olive theme | 1 |
| Paste URL → embed | 2+3 |
| Demo EN+VI + active style | 3 |
| Responsive split | 3 |
| Isolated Sentence fixture | 3 |
| Security embed-by-id | 2+3 |

## Self-review
- No BE transcript work
- No TBD for required UX
- Names: `parseYouTubeId`, `Sentence`, `DEMO_SENTENCES`
