---
name: vite-react-ts
description: Frontend conventions for english-learning apps/web — Vite, React, TypeScript, Tailwind, shadcn/ui, pnpm.
---

# Vite + React + TS (english-learning)

## Stack

- Location: `apps/web`
- Theme: shadcn **new-york** + **baseColor `olive`** (CSS variables in `src/index.css`)
- Package manager: **pnpm** (`npx pnpm …` if pnpm is not on PATH)

## Rules

- Add UI primitives with `pnpm dlx shadcn@latest add <component>` (or hand-port matching `src/components/ui`)
- Import from `@/components/ui/...` and `@/lib/utils`
- Call the API through the Vite `/api` proxy in dev; do not hardcode `localhost:8000` inside feature components
- Keep feature UI under `src/features/<name>` when product work starts; keep `src/components/ui` for primitives only
- No product business rules in this skill — FE conventions only

## Layout

```text
apps/web/src/
  components/ui/   # shadcn primitives
  lib/utils.ts     # cn()
  features/        # later: shadowing, vocabulary, …
  App.tsx          # shell
```

## Dev

```bash
cd apps/web
pnpm install   # or: npx pnpm install
pnpm dev
```

Backend (`apps/backend`) expected at `http://127.0.0.1:8000`; browser uses `/api/*` via proxy.
