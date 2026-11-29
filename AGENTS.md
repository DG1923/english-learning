# AGENTS.md

## What this repo is

`english-learning` is a pnpm + uv monorepo for an English shadowing app (YouTube):
a FastAPI backend and a Vite/React web UI. See `README.md` for the product overview
and `docs/monorepo-map.md` for workspace layout, dependency arrows, and per-area
verification rules. This file is a short router: it tells you where to look and
what "done" means, not the detail itself.

## First run

Requires on PATH: **GNU make**, **Node** with Corepack, **pnpm 9.15.0**, **uv**,
**Python >=3.12**. On this Windows host Turbo needs a `pnpm` binary resolvable on
PATH; the Corepack shim is enough (`make` invokes JS commands as `corepack pnpm ...`).

```sh
make setup    # corepack pnpm install + uv sync
make check    # full gate: turbo check + uv lock --check + backend pytest
```

`init.sh` prints the verified direct app start commands. There is **no** working
root `pnpm dev` / `turbo run dev` — `turbo.json` defines no `dev` task. Start apps
directly (see `init.sh`), not via root `dev`.

## Working rules

- **WIP = 1.** Exactly one in-flight task at a time. Finish or explicitly park it
  before starting another.
- **Evidence before done.** Do not claim a task complete without running the
  relevant verification command and seeing it pass. "Looks right" is not evidence.
- Keep changes scoped. Treat dirty/untracked files as user-owned; do not stage,
  revert, or rewrite them unless the task says so.
- Stage **explicit paths** only. Never `git add -A` over a dirty tree.
- Match existing structure, naming, and layer conventions (see `docs/clean-archiecture.md`).

## Agent SDLC

- For voice-agent work, follow [`docs/agent-sdlc-instructions/`](docs/agent-sdlc-instructions/README.md) and the skill routes in [`docs/voice-agent-skill-instructions.md`](docs/voice-agent-skill-instructions.md). Keep the existing production spec as the requirements source of truth.
- Reconcile owner choices from [`docs/documents/DECISIONS.md`](docs/documents/DECISIONS.md) into the production spec before closing Gate A. Preserve every `BLOCKED` and `Not yet approved` status; a decision log does not pass the full spec gate or authorize implementation by itself.
- Complete and record each gate in order: Spec (A) → Acceptance (T) → Search Before Build (R) → Planner (P) → Executor (E) → Verification (V). Do not start Executor while any earlier gate is incomplete or its required owner decision is pending.
- Use Superpowers as the engineering discipline inside each phase; use pstack as lifecycle conductor only when its capabilities are present and verified. If unavailable, record the capability gap and keep the phase artifacts in the repo; do not claim pstack commands ran.
- Current voice runtime decision: Ollama serving the fixed Qwen 2.5 0.5B model. Change the canonical spec, ADR, acceptance/research/planner artifacts together when this decision changes; do not treat llama.cpp as the active target.
- Current TTS direction: Edge TTS via the existing `edge-tts` Python adapter; its online service terms, privacy boundary, streaming, cancellation and latency must pass Gate R before production implementation.
- For voice-agent provider API calls and turn orchestration/tracing, use LangChain + LangGraph; avoid direct provider SDK integration unless an owner-approved compatibility exception is recorded.
- Before proposing custom implementation, search the repo, installed dependencies, and primary sources; record reuse/rejection evidence in the feature research artifact.

## Session-exit / clean-state checklist

- [ ] Relevant verification ran and passed (at minimum `make check` for cross-area work).
- [ ] Only intended files are staged/committed; unrelated dirty files left untouched.
- [ ] No secrets committed (`.env*`, credentials); `.agent-workflow/memory.sqlite` stays ignored.
- [ ] Docs/AGENTS updated if behavior, commands, or layout changed.
- [ ] Working tree state is known and stated (clean, or exactly what is intentionally dirty).
- [ ] Task brief's completion criteria are satisfied, with the evidence command recorded.

## Topic Docs — Required reading when…

| Read this | When |
|-----------|------|
| [docs/monorepo-map.md](docs/monorepo-map.md) | You need workspace members, dependency/ownership boundaries, exact tool versions, or what to run to verify a given area. |
| [docs/voice-agent-skill-instructions.md](docs/voice-agent-skill-instructions.md) | You assess, plan, implement, test, or review the voice agent and need to choose the relevant skills. |
| [docs/clean-archiecture.md](docs/clean-archiecture.md) | You touch backend layers (`api`/`application`/`domain`/`infra`/`shared`), naming, or import direction. Portable layered architecture guide (source of truth). |
| [docs/harness.md](docs/harness.md) | You design verification gates, subagent tasks, or the evidence-before-done / WIP=1 harness rules. |
| [.agent-workflow/srs/mango-animate-handoff.md](.agent-workflow/srs/mango-animate-handoff.md) | You work on the reserved `apps/animiz-clone` (Mango Animate clone) — evidence-backed inventory and unknowns. |
| [docs/research/harness-lectures-01-14.md](docs/research/harness-lectures-01-14.md) | You design verification gates, subagent tasks, or the evidence-before-done / WIP=1 harness rules. |

## Voice Coach Blueprint authority override (owner update 2026-11-07)

- For **new voice-coach work**, begin with [docs/voice-coach/README.md](docs/voice-coach/README.md), its phase plan, branch gap register and architecture ADR draft. The latest **owner-approved Voice Coach Blueprint** is the product/decision authority; older repo documents are historical references only, even if they claim to be canonical. Do not silently overwrite older records; reconcile conflicts in a reviewable decision entry.
- Owner technology direction: **LiveKit** voice transport/agent capabilities, **Ollama fixed Qwen 2.5 0.5B** tutor runtime, **Edge TTS** speech output. The code in this branch has not been migrated/verified just because this direction is approved. Search and reuse LiveKit voice/interrupt/turn components before custom implementations.
- Approved Gate 50 configuration scope: **Windows 11 25H2 x64**, **Chrome Desktop newest Stable + immediately previous Stable**, **G50-W1..G50-W4** physical headset and laptop mic/speakers tests. Exact builds and physical evidence still pending; Gate 50 NOT PASS.
- **Planning/documentation edits are authorized; production Executor is NOT authorized.** Acceptance Gate T, Research Gate R, Planner Gate P, architecture approval, tests and release are independent gates, never auto-passed. Full Specification draft content approval does not resolve its open decisions or automatically grant implementation.
- Preserve WIP=1 and evidence-before-done. No raw learner audio persistence. Existing synthetic Playwright stubs do not count as real-device voice proof.
