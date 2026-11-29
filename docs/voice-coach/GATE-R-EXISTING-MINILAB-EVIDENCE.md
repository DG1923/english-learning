# Gate R — Existing Minilab Reuse & Evidence Ledger (2026-11-07)

**Owner decision:** the existing minilab is the basis for the **already selected LiveKit + Ollama + Edge TTS** stack; do NOT re-run model/runtime selection as a prerequisite to architecture planning.
**Status:** `GATE_R_EXISTING_EVIDENCE_RECONCILED__INTEGRATION_GAPS_OPEN`. This is not `GATE_R_PASS` or production acceptance.
**Source priority:** latest owner-approved Blueprint > owner decisions > current code observations > historical reports.

## Existing evidence, correctly scoped

| Evidence | Directly supported findings | Cannot be claimed |
|---|---|---|
| [Qwen runtime minilab](../research/qwen-runtime-minilab/report.md), [contract](../research/qwen-runtime-minilab/contract.md) | Ollama 0.40.13 vs llama.cpp 0.8.0-dev with **same Qwen2.5 0.5B Q4_K_M GGUF**, 30 warm requests + 3 cold each; Ollama warm total median 0.392s, warm TTFT median 0.048s, warm p95 total 1.153s; llama.cpp corresponding 0.505s, 0.285s, 1.121s; 0 infra failures among 60 warm attempts | No full speech pipeline latency/quality, proof of Edge TTS compatibility, speaker/mic barge-in, or production suitability |
| [Older WSL model benchmarks](../research/voice-model-benchmark-wsl-2026-11-04.md) | Multiple model candidates explored in CPU-only WSL; selection tradeoffs recorded | Does not authorize model switching; fixed Qwen/Ollama owner decision supersedes shortlist |
| [Historical browser voice demo](../research/voice-demo-e2e-2026-11-04.md) | Chromium fake-mic + LiveKit/Zipformer/Qwen/Pocket historically completed a WebRTC path and synthetic barge-in smoke; old WS audio path returned complete WAV | Current branch architecture, actual physical full-duplex, Edge TTS, 200 real-turn latency; old media path was later superseded |
| [Hands-free gap analysis](../research/voice-hands-free-spec-gap-2026-11-06.md) | Browser STT lk.chat route had dropped finals during tutor speech, no verified physical full duplex; historical pipeline changes documented | Current implementation truth without source verification; this older document predates some code revisions |
| [VOICE-001 reuse review](../research/VOICE-001.md) | Existing LangChain OpenAI-compatible adapter and Ollama endpoint; LiveKit bridge needs streaming/cancel verification, LangGraph package was not declared; Python Edge TTS adapter buffers audio and masks errors | Verified compatible LiveKit ↔ LangGraph ↔ Ollama ↔ Edge streamed voice route; validated service terms |

## Evidence disposition (not re-litigating selected tech)

1. **Ollama fixed Qwen2.5 0.5B — REUSE MINILAB**: model-runtime selection is **OWNER_DECIDED**, and technical comparison has a frozen historical benchmark. No repeat candidate showdown before an ADR. Remaining questions are app integration quality, cancellation and timing.
2. **LiveKit — OWNER_SELECTED**: historical synthetic media-route smoke exists; no proof of current browser/agent full-duplex path meeting Gate 50 device matrix. Reuse native media/turn/interrupt APIs; don't implement custom SFU/VAD just for selection.
3. **Edge TTS — OWNER_SELECTED**: existing `infra/tts/edge_tts.py` adapter and ADR-010 are research inputs; no proven streaming-to-LiveKit/cancel/privacy production contract. Do not substitute Pocket just because earlier fake-mic demo used it.
4. **LangChain/LangGraph orchestration — DESIGN-CANDIDATE**: follow prior owner direction where valid, but a compatible streaming LiveKit adapter is not proven. Record API and tracing compatibility as ADR constraint.
5. **STT topology — OPEN INTEGRATION DECISION**: browser Web Speech and server audio events need one identity/epoch/turn ordering contract, and physical barge-in/echo test. Do not infer old server-zipformer path is the current truth.

## Concrete architecture-ready boundaries (evidence + next work)

| ADR section | Reuse decision | Required evidence before implementation/release |
|---|---|---|
| Runtime | Ollama 0.40.13 historical minilab; fixed Qwen2.5 0.5B | current pinned versions, streaming/cancellation with actual agent |
| Live voice | LiveKit AgentSession + browser room; native turn/audio first | current SDK API/version review, physical audio provenance and true interruption |
| Speech output | Edge TTS existing adapter | first-audible stream/cancel/flush isolated integration evidence; service terms/privacy |
| Coaching | deterministic learner-controlled topic/level; post-turn correction+retry | independent human conversation-quality/scoring oracle |
| Auth & data | FastAPI session and LiveKit token endpoint | auth/authorization and room scoping; retention/deletion/consent |
| Diagnostics | code SHA, event epochs, non-content timing | no raw-audio persistence, L3 measurements across approved 4 configurations |

## Important gate distinction

The owner has **approved tech selection and proceeding to architecture planning on existing minilab evidence**, NOT automatically waived the acceptance contract's remaining network/latency/echo/scoring/privacy blockers. Those blockers should be worked as **verification/acceptance definitions**, not reopened as runtime selection decisions.

### Gate state
- Model/runtime selection: **DECIDED; historical CPU-only minilab reviewed**.
- Current LiveKit + Ollama + Edge end-to-end readiness: **NOT VERIFIED**.
- Gate T: explicit v0.2 values approved, remaining blockers OPEN.
- Gate R: existing minilab reuse evidence reconciled; compatibility and security/terms validation OPEN.
- Gate P/Architecture: draft may progress for owner review, **no automatic PASS**.
- Production implementation/deploy: **NOT AUTHORIZED**.

## Minilab review-only process (owner direction 2026-11-08)

The owner's latest instruction delegates **all implementation and execution of new technical spikes to a separate workstream**; this reviewer **only scopes new minilab contracts, reuses existing experiments, evaluates reported evidence, updates plan/spec and reviews external PRs**. Existing model-selection benchmark is not rerun. Future targeted integration minilabs ML-01..ML-06 are **SPEC NEEDED / NOT RUN** and defined in [Minilab → Spec → External Implementation → Review](MINILAB-TO-SPEC-REVIEW-HANDOFF.md). Gate R integration proof remains OPEN; no production code modification here.
