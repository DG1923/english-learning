# Voice Coach — phases and dependency-backed task breakdown (DRAFT)

**Scope:** planning up to architecture, no production implementation. WIP=1. Status is not a PASS without required approvals and verification evidence.

## Stage 0 — Owner baseline synchronization (NOW: documentation draft)
- B0.1 Lock source precedence and product direction (Blueprint > repo code observed > historical docs).
- B0.2 Extract a requirement ledger: requirement ID, exact owner decision, unresolved details, source revision.
- B0.3 Reconcile Gate 30 valid-score mean/count; Gate 36 manually controlled difficulty; Gate 50 OS/browser/4-device scope and two Stable versions.
- B0.4 Reconcile 14 remaining open decisions and old repo conflicts. **Exit:** reviewed reconciliation document; formal `SPEC_APPROVED` remains pending if blockers still open.

## Stage 1 — Gate T: Acceptance contract (DRAFT)
- T1 Group scenarios: mic/permissions, real natural conversation, coaching/retry, barge-in/echo, timer/pause, disconnect, latency, scoring/progress, privacy, resilience.
- T2 Map requirement -> acceptance criterion -> scenario -> observable oracle -> evidence -> execution layer (unit/integration/device).
- T3 Define physical matrix: G50-W1/W2 latest Chrome with USB headset / laptop mic-speakers, G50-W3/W4 immediately prior Stable similarly; all Windows 11 25H2 x64; freeze exact OS/Chrome/device builds at execution.
- T4 Define latency protocol **minimum 200 real Chrome desktop turns**, network profiles, per-configuration allocation, failures denominator, speech-end/first-audible timestamps, p50/p95; target p95 <=2 s (NOT measured).
- T5 Define privacy-safe evidence: do not persist raw learner audio; event/trace metrics and observer attestations, explicit consent, retention/delete tests; independent scoring oracles and >=60 s valid learner speech eligibility.
- **Exit:** test reviewer and product owner sign off all blocking oracles and thresholds. No mock may satisfy physical E2E.

## Stage 2 — Gate R: Research and reuse (AUTHORIZED: RESEARCH + ISOLATED PROTOTYPE ONLY)
- R1 Verify LiveKit SDK versions and already-available hands-free mechanisms: audio input, turn/VAD, barge-in cancellation, audio playout, disconnection, traces.
- R2 Inspect actual Web Speech, server STT and transcript event ordering; prove transcript provenance and real mic path. Decide STT integration contract separately.
- R3 Isolated compatibility spike: LiveKit Agents -> LangChain/LangGraph -> Ollama fixed Qwen2.5 0.5B; confirm tokens, state, streaming, cancellation, faults. Do not modify release path.
- R4 Isolated Edge TTS streaming/cancel/flush spike: online terms, consent/data boundary, operational risks and first-audible latency.
- R5 Evaluate reuse-vs-custom decision, package licenses/security and frozen versions. Record actual primary-source links and experiment logs.
- **Exit:** reviewed evidence-backed reuse decisions; reject assumptions that libraries make it production-ready.

## Stage 3 — Gate P: Implementation planner (DOCUMENTS ONLY)
- P1 Partition by surfaces: client VoicePage, LiveKit worker, backend API/session, scoring/reporting, consent/storage, telemetry, test harness.
- P2 Build acyclic, single-owner task DAG with requirement/AC/test references, expected RED, isolated change scope, commands and rollback.
- P3 Partition in proposed slices: foundation/auth, media/turn events, speech/LLM/TTS adapters, coaching policy, lifecycle, scores, privacy, observability, physical validation.
- P4 Record blocking dependencies and decisions for every READY state.
- **Exit:** owner-reviewed conditional planner; **NO executor dispatch** until all mandatory gates PASS.

## Stage 4 — Architecture review (DOCUMENTS ONLY)
- A1 Present alternatives, reuse matrix, sequence/event/state diagrams, data and privacy boundaries, failure strategies and ADRs.
- A2 Include source-code gaps and isolated spike findings; enumerate consequences and rollback.
- A3 Obtain separate explicit owner approval for architecture; never infer approval from approval of a planning document.
- **Exit:** `ARCHITECTURE_APPROVED` only after explicit owner decision and prerequisites. Otherwise PENDING.

## Future execution (NOT AUTHORIZED)
- Gate E implementation: RED -> GREEN -> refactor -> relevant checks -> review, one task at a time.
- Gate V evidence: real-device G50 matrix, reliability/latency/coaching/scoring/privacy oracles, independent release approval.
- Never claim test PASS from source inspection, stubbed E2E, network 200, or successful LiveKit connection.
