# Gate T blocker closure and Gate R readiness — DRAFT

**Date:** 2026-11-07  
**Owner authorization:** proceed with Gate T blocker refinement and Gate R research / isolated non-production spikes.  
**Current status:** Gate T `PENDING_BLOCKERS`; Gate R `PREPARATION_AUTHORIZED / NOT_PASSED`; Architecture `DRAFT / NOT_APPROVED`; Implementation `NOT_AUTHORIZED`.  
**Product authority:** latest Voice Coach Blueprint, with approved T-01…T-10 decisions recorded in `docs/documents/DECISIONS.md`.

## Gate T — remaining BLOCKED acceptance oracles (no invented approvals)

| Blocker | Already approved | Still unresolved; required decision/artifact | Testable completion evidence |
|---|---|---|---|
| GT-01 Network profiles | local baseline + constrained profile | actual RTT/jitter/loss/bandwidth and instrumentation/calibration | approved profile spec, captured network traces |
| GT-02 Latency/failed attempts | 200 attempted turns, 50 each W1–W4, <=2s pooled p95 target | permitted failure ceiling; timeout/censored-turn policy, timestamp clock synchronization, sample inclusion | deterministic metric calculator fixtures; owner-signed criteria |
| GT-03 Barge-in and echo | >=95% accepted scripted interrupts, stop-audio p95 <=500ms, >=95% no false echo turns | cohort construction, acoustic setup, device onset/stop observation methods, trial denominators | reviewed L3 script and independent labels |
| GT-04 Disconnect | 100% no resurrection/duplicates on deterministic tests; event precedence approved | disconnect confirmation/debounce timing; race outcomes under expiry/pause | state-machine truth table and fault-injection oracles |
| GT-05 Timer/retry boundary | start timer with first tutor speech; pause timer+conversation; early exit/disconnect no report; finish current turn at normal expiry | authoritative timing source and simultaneous UI/WebRTC events; active vs queued retry cutoffs | event-sequence examples + L1/L2 oracle |
| GT-06 Scoring validity | rubric weight vectors, overall unweighted valid scores, n/6, n=0 N/A, pronunciation unscored, >=60s valid speaking | per-skill evidence validity rules, sample size and allowable expert agreement/MAE/drift | labeled adjudicated dataset plan and threshold proposal |
| GT-07 Consent/deletion | both opt-ins default OFF, <=30 days transcript/report, 7-day deletion for app-controlled stores/caches | UX wording, backup deletion proof, audit log retention, Chrome STT and Edge TTS data disclosures, legal/service review | consent flow scenarios and security/privacy sign-off |
| GT-08 Acceptance traceability | ten groups G01..G10, four physical device rows | freeze full Blueprint requirement→AC→scenario→oracle coverage; independent QA reviewer and explicit Gate T sign-off | coverage matrix with no unassigned mandatory requirement |

**Workflow:** work GT-01 then GT-02... in WIP=1 order; proposals may be prepared now but must not be treated as approved values. Gate T exits only after an explicit owner acceptance of a *complete* contract and independent QA review.

## Gate R — authorized preparatory research backlog (no production edits)

| ID | Surface / research question | Existing baseline to inspect | Required result |
|---|---|---|---|
| GR-01 | LiveKit audio, VAD, turn-taking, interruption, playout and reconnect capability | `apps/backend/scripts/livekit_agent.py`, `apps/web/src/features/voice/VoicePage.tsx`, dependency manifests and official LiveKit docs | reuse capability matrix, SDK versions, evidence-backed gaps, no custom voice reinvention by default |
| GR-02 | Ollama fixed Qwen2.5 0.5B integration and LangChain/LangGraph orchestrator | `domain/voice/audio_pipeline.py`, current agent LLM adapter, pinned packages | isolated integration design/spike contract; distinguish repo observations from measurements |
| GR-03 | Edge TTS streaming, cancellation, privacy and provider terms | current PocketTTS worker and any existing `edge-tts` adapter | candidate sequence, third-party boundary, exact official API/terms evidence; isolated spike plan |
| GR-04 | Browser SpeechRecognition × LiveKit server VAD/provenance | Web Speech browser code, LK chat event flow, optional server STT | consistent event sequence and trusted data-origin design, real mic L3 evidence plan |
| GR-05 | Security/session identity, consent/report data boundaries | `livekit_router.py` dev-only token minting, session endpoints, storage | threat register, authorization proposal, retention/data-flow diagram |
| GR-06 | Dependency/license/runtime feasibility | manifest/lockfiles, docs and current branch SHA | frozen compatibility matrix, risk/rollback recommendation |

### Evidence and anti-bypass
- A library advertising interruption is **NOT** proof this repo can barge-in; require physical G50 L3 run.
- Mocked browser E2E / synthetic transcript events are L2 only.
- No persistently recorded raw audio in spikes or QA; use non-content trace metrics and consent-aware text.
- Only an isolated, explicitly scoped non-production prototype may be built in research; never refactor live worker/API/UI as a “spike”.
- Do not close Gate R without source-backed compatibility evidence and reviewer decision.
- Runtime choices are **LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS**, approved technology direction, not proof of current integration.

## Next owner review package
1. Revised Gate T contract with GT-01..GT-08 resolved or explicitly BLOCKED, complete scenario coverage and QA review.
2. Gate R reuse research with version/official-source evidence; isolated spike results separated from design assumptions.
3. Architecture ADR revised from measured evidence only, owner approval requested separately.
