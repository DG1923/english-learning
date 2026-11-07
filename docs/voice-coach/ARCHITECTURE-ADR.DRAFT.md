# ADR-VOICE-COACH-001 — LiveKit + Ollama + Edge TTS (DRAFT)

**Decision direction:** Owner selected technology, 2026-11-07.
**ADR approval:** PENDING; compatibility and production suitability are NOT VERIFIED.
**Scope:** one-to-one, coaching-first English speaking coach on Chrome Desktop, Windows 11 25H2 x64.

## Proposed component boundaries
```text
Chrome Desktop learner
   | real microphone audio + optional browser transcript events
   v
LiveKit room / WebRTC media / participant lifecycle
   |                                    ^
   v                                    | audible streamed TTS
LiveKit AgentSession + VAD/turn events --+-- interruption/cancel/epoch
   |
   v
Conversation & coaching orchestrator (state/policy, tentative LangChain+LangGraph)
   |-- user-controlled level/topic, retry/expiry/pause policy
   |-- Ollama / fixed Qwen2.5 0.5B (tutor)
   |-- Edge TTS adapter (spoken response)
   |-- evidence-aware scoring/report builder (offline/non-blocking)
   +-- privacy/consent/session/telemetry ports
```

## What to reuse, not rebuild
- LiveKit media transport, room and participant lifecycle; inspect official supported turn/interruption mechanisms and client/agent audio handling first.
- Browser mic, echo controls and audio permission; validate actual behavior on physical G50 matrix.
- Existing FastAPI API/application/domain/infra layers, session endpoints and Playwright scaffolding. Preserve layer direction.
- Existing Ollama/Edge TTS adapters **only after identifying and exercising their actual entrypoints and versions**.
- Do not build custom VAD, SFU, transport, reconnection scheduler or streaming queue before documented library reuse/rejection analysis.

## Code audit observations at branch tree b09af7135a502fad12b8836d374aee09432ea9fd
| Surface | Verified by source inspection | Gap / danger |
|---|---|---|
| `apps/web/src/features/voice/VoicePage.tsx` | Web Speech recognition, transcript forwarding through `lk.chat`, mic published via LiveKit | `shouldDropFinalTranscript` during agent speaking and `turnPending` guard may suppress legitimate barge-in; full duplex NOT proven |
| `apps/backend/scripts/livekit_agent.py` | AgentSession with Silero VAD and `audio_input=True`; optional server STT URL; PocketTTS class; OpenAI-compatible LLM base URL default references llama.cpp | Ollama + Edge TTS migration NOT done; no server STT URL means VAD-only server path |
| `domain/voice/audio_pipeline.py` | fixed Qwen2.5 0.5B ID, `TUTOR_RUNTIME="llama.cpp"`, shared prompt | runtime constant conflicts with newly approved Ollama |
| `api/routers/v1/livekit_router.py` | token endpoint dispatches LiveKit agent | explicitly dev-only/no authentication; block production |
| `apps/web/e2e/voice-livekit.e2e.ts` | browser integration with stub Room and fake SpeechRecognition | synthetic L2, NOT physical E2E or real interruption proof |

## Critical ADR questions not yet closed
1. How browser STT events and server audio/VAD align, sequence, authenticate and handle echo/interrupt without transcript-only bypass.
2. Whether LiveKit Agents' supported cancellation/turn handling meets real barge-in/echo requirements on both speakers and headphones.
3. Whether Ollama 0.5B via approved orchestration path provides viable coaching quality and p95 responsiveness.
4. Edge TTS terms/privacy/consent, streaming format, cancellation/flush and data leaving server.
5. Per-session identity authorization, retention/deletion, event-order semantics for timer/pause/early end/disconnect.
6. Score rubric/evidence calibration; pronunciation N/A until approved acoustic method; no fabrication.

## Candidate ADR disposition
- **APPROVED owner technology direction:** LiveKit + Ollama + Edge TTS.
- **NOT APPROVED:** specific SDK architecture, STT design, provider call pattern, latency/quality or security claims.
- **Fallback:** text-only mode may remain explicitly degraded for diagnosis/rollback; it does NOT satisfy full-duplex acceptance.
- **Next:** isolated spikes + Gate T contract, then present evidence and request separate ADR approval.

## 2026-11-07 evidence reconciliation: owner confirms prior minilab

- Owner has already made the **LiveKit + Ollama Qwen2.5 0.5B + Edge TTS** technology-selection decision from prior minilab experience. This ADR does not reopen engine/model/provider comparison.
- [Qwen Ollama-vs-llama.cpp runtime minilab](GATE-R-EXISTING-MINILAB-EVIDENCE.md) is frozen, reusable CPU-only evidence: Ollama warm TTFT median 48ms and total median 392ms, 30 requests per engine. This benchmark is **not** proof of real-audio first audible latency or coaching quality.
- Historical [LiveKit fake-microphone demo](../research/voice-demo-e2e-2026-11-04.md) verifies a previous synthetic media route using Pocket/Zipformer, **not** current Edge TTS production integration or genuine device-level barge-in.
- Existing [Edge TTS draft ADR](../tickets/voice-v2/adr-010-edge-tts-draft.md) and `infra/tts/edge_tts.py` document an available adapter, but streaming, cancellation, service terms/privacy and audible playout remain unverified.
- **Architecture work may proceed in draft form**: preserve approved technology, reuse LiveKit core audio/turn features, define boundary adapters and state/epochs; isolate actual remaining compatibility risks in ADR, not repeat broad tech-selection minilabs.
- Owner has not signed this ADR as final architecture. Gate T remains pending for acceptance-oracle blockers; physical tests NOT RUN, production Executor NOT AUTHORIZED.

## STT authority and streaming research disposition (2026-11-07)

See [ADR-STT-001 Streaming STT / resilience research](STT-STREAMING-RESILIENCE-RESEARCH.ADR-DRAFT.md). The research recommends **one server-side streaming-native STT via LiveKit AgentSession** for robust turn ownership, observable latency and centrally controlled worker capacity. Browser Web Speech remains the **previously owner-selected Gate 50 STT baseline**, however: switching transcript authority to server STT **REQUIRES EXPLICIT OWNER APPROVAL**, and this ADR does not authorize that migration. Do not run browser and server STT as independent final-commit sources.

`StreamAdapter` is VAD-segmented batch recognition, not incremental streaming. Horizontal agent workers can admit/process jobs but do not automatically scale shared Ollama/Edge/STT dependencies. Backpressure is bounded admission + per-stream cleanup/overload status, not unlimited audio buffering. Network retries and STT fallback may change transcript/data provenance; require a separate vetted provider and consent review. Integration / physical G50 tests remain OPEN, no production code changed.

## 2026-11-07 owner-selected browser-first STT clarification

The owner prefers **Chrome Web Speech STT** to avoid running a further speech recognition model on the approximately 4 GiB local server and requests a replaceable provider interface for future server/model STT. **Edge TTS remains the separate, approved speech-output technology.** [ADR-STT-002](STT-BROWSER-FIRST-PLUGGABLE-ADR.DRAFT.md) is the active *draft* interface design; its proposed exact signature is not production approved.

This owner decision **supersedes the earlier engineering preference for immediate server-streaming STT** in [ADR-STT-001](STT-STREAMING-RESILIENCE-RESEARCH.ADR-DRAFT.md), while retaining its useful research on bounded streams, timeouts and session epochs. Current default transcript authority: **browser Web Speech final**; future model STT must implement a canonical transcript contract and be approved before activation. Never run both providers as independent final-commit authorities. Physical duplex, browser-cloud processing disclosures, echo control, retries, throughput and latency remain unverified. No production code edits permitted yet.
