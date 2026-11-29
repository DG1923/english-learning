# VOICE-001 Local Ticket Plan

**State:** Conditional planner draft; not READY for Executor.  
**Source:** `ROADMAP.md`, `docs/documents/DECISIONS.md`, production spec v2.0.4-draft, acceptance contract draft, and existing `docs/tickets/voice-v2/ws-*-draft.md`.  
**Scheduling:** WIP=1; tickets run in dependency order and are tracked locally only.

| Order | Local ticket | Dependencies | Scope / acceptance | Executor skill route | State |
|---:|---|---|---|---|---|
| 0 | R-01 Tutor adapter compatibility spike | Approved A/T | Verify actual Ollama call via LangChain, LangGraph state/trace, LiveKit 1.8.10 `LLM` streaming/cancel/errors/metrics. No production wiring. See research Gate R checklist. | `superpowers:brainstorming`, `superpowers:systematic-debugging`, `reading-livekit-docs` | BLOCKED / research gate |
| 0 | R-02 STT/browser + Edge TTS compatibility research/spike | Approved A/T and resolved Gate 50 | Verify Chrome Stable browser STT (cloud mode permitted) on the target host, including availability/language/continuous behavior; verify selected Edge TTS service boundary, terms/privacy, chunk streaming, cancellation, errors and latency. No production wiring. | `research`, `reading-livekit-docs`, `superpowers:systematic-debugging`, `superpowers:verification-before-completion` | DRAFT / not READY |
| 1 | WS-A Real-time media foundation | R-01 + R-02, approved A/T | VOICE-001…008, AC-01…07/17; real mic/WebRTC, approved STT mode, VAD, true interruption/echo controls, Edge TTS audio path, raw latency evidence. Existing draft: `docs/tickets/voice-v2/ws-a-realtime-media-foundation-draft.md`. | `superpowers:test-driven-development`, `testing-livekit-agents`, `reading-livekit-docs`, `superpowers:verification-before-completion` | DRAFT |
| 2 | WS-B Conversational intelligence | WS-A | CONV-001…004, AC-08/10/11, QUAL-01/04; align active runtime/config/tests to fixed Qwen/Ollama, remove active llama.cpp/LFM/model-switch paths, and verify traceable tutor policy. Preserve historical benchmark evidence. Existing draft: `docs/tickets/voice-v2/ws-b-conversational-intelligence-draft.md`. | `superpowers:test-driven-development`, `agent-evaluation`, `superpowers:verification-before-completion` | DRAFT |
| 3 | WS-C Speaking improvement | WS-A + WS-B | COACH-001…004, AC-09/12, QUAL-02/03; grounded corrections, safe pronunciation modeling, summary attribution. Existing draft: `docs/tickets/voice-v2/ws-c-speaking-improvement-draft.md`. | `superpowers:test-driven-development`, `agent-evaluation`, `superpowers:verification-before-completion` | DRAFT |
| 4 | WS-D Productionization | WS-A + WS-B; D2 may be moved earlier only after contract approval | VOICE-009, PLATFORM-001…006, AC-13…20, REL/SEC/PRIV gates. Existing draft: `docs/tickets/voice-v2/ws-d-productionization-draft.md`. | `superpowers:test-driven-development`, `superpowers:systematic-debugging`, `superpowers:verification-before-completion` | DRAFT |
| 5 | Independent review and release evidence | WS-A…D | Reconcile every AC/SC; run L0–L5 as required, attach evidence to exact SHA, then independent review. | `superpowers:requesting-code-review`, `code-review-expert`, `code-review-design`, `superpowers:verification-before-completion` | NOT STARTED |

## DAG and gate conditions

```text
R-01 + R-02 → WS-A → WS-B → WS-C → WS-D → independent review / E2E evidence
                     └───────────────┘
```

- Gate R must pass R-01 and R-02 before WS-A can be marked READY.
- Gate T must be owner-approved before any test oracle or threshold is frozen.
- Gate 30 and Gate 36 are resolved by owner choice. Gate 50 product choice is Chrome Desktop Stable with browser-hosted STT permitted; the current test host is Windows 11 x64 build 26200; Owner approved Spec/Gate A complete and advanced to Gate T; unresolved acceptance details remain open. No ticket is READY until T/R/P are complete.
- Every ticket must carry requirement IDs, scenario IDs, exact files, expected RED, verification command, and evidence deliverable before dispatch.
- When Executor opens, use Orca/OpenCode as the single worker conductor per ticket; set model to Muse 1.3 and verify it from the run. The coordinator owns scheduling, progress, handoff, and review; never overlap tickets.
- Inject the listed skill instructions directly into a worker prompt if that worker cannot load the skill catalog. Do not report a skill as used without its actual instructions being available.

## Planner self-check

- Dependencies are acyclic and serialized (WIP=1).
- Every workstream draft has explicit AC IDs and real verification surfaces; the existing QA pack remains the test catalog.
- This plan stays conditional because the adapter and Edge TTS/browser STT spikes, approval of scenarios/targets, and source baseline audit are not complete.
