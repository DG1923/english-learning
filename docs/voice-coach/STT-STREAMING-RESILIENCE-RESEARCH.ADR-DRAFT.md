# ADR-STT-001 — Streaming STT, turn authority, overload and failure recovery

**Date:** 2026-11-07  
**Status:** RESEARCH CONCLUDED / ARCHITECTURE RECOMMENDATION DRAFT; **OWNER SIGN-OFF PENDING**  
**Scope:** voice speaking coach on Chrome Desktop, LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS. This ADR **does not reopen the approved three-part stack**.  
**Product authority:** latest owner-approved Voice Coach Blueprint; T-01..T-10 specific acceptance values approved, remaining OPEN unchanged.
**No runtime code change or new minilab performed in this research.** Public docs describe latest SDK; verify each selected API on pinned `livekit-agents >=1.8,<2` before implementation.

## Executive decision recommendation

1. **Recommended target architecture:** LiveKit room audio (single authoritative microphone stream) -> session-scoped VAD/turn detector -> **one server-side streaming STT provider** via LiveKit `stt.STT.stream()` -> interim hypotheses as UI-only -> **one committed final transcript per turn** -> coaching/LLM/TTS. The first STT model/provider is **NOT selected here**, nor is its license/cost/accuracy assumed.
2. **Important product-decision conflict:** earlier owner Gate 50 **selected Chrome Desktop browser-provided Web Speech STT and permits browser-cloud processing**. Switching the authoritative transcript source to server-side STT is a *proposed change* requiring explicit owner ADR approval. Until that approval, **browser STT remains the approved baseline** and no code can silently replace it.
3. For existing browser-STT baseline, use one authoritative browser transcript with explicit `turn_id` and reliability envelope over LiveKit data/text. LiveKit server audio/VAD **must not independently commit a second transcript**. Browser recognition errors cannot be silently replaced by fabricated results; show degraded/unavailable status. This interim option does not prove full duplex, latency, load control or echo safety.
4. Prefer LiveKit-native turn/interruption/worker/dispatch primitives over custom VAD/SFU/job schedulers. Accept no new custom audio queue until an isolated reuse spike demonstrates a need.
5. Choose **graceful refusal under overload** (new session unavailable/retryable error) over unbounded queued audio and infinite latency. No silent dropped final turns.

## Options and trade-offs

| Option | Transcription authority | Streaming characteristics | Scaling / resilience | Disposition |
|---|---|---|---|---|
| A. Browser Web Speech final + LiveKit `lk.chat` | Browser only | Browser interim/final can be updated while recognition runs; backend receives only text when browser sends; third-party recognizer availability, output timing and processing controlled by browser | STT CPU load mostly outside agent but per-browser outages, echo and interim reliability are difficult to bound | **Existing owner-approved Gate 50 STT baseline**; keep as baseline until changed |
| B. LiveKit server audio + streaming-native STT | LiveKit AgentSession STT only | continuous audio frames and provider interim/final events; configurable turn handling; no double-commit | centralized capacity, provider availability, retries, bounded concurrency and consistent tracing possible; adds provider/network cost and dependency | **Architecture recommendation pending owner decision** |
| C. Server audio + VAD/StreamAdapter wrapping batch recognizer | LiveKit AgentSession STT only | audio buffered until utterance complete then batch request; **NOT true incremental streaming STT** | easier reuse of existing batch model, but added turn-end delay, memory pressure and tail latency; no interim output guarantees | Degraded fallback only after acceptance; not default for streaming-first goal |
| D. Browser + server STT independently | Two authorities | duplicated partial/final turn events | duplicate turns, race/echo/misattribution | **REJECT** |

LiveKit Python `stt.STT.stream()` and `RecognizeStream` support streaming. `stt.StreamAdapter` wraps non-streaming STT with VAD-based segmentation but cannot make the underlying model incremental. `stt.FallbackAdapter` exists; switching providers does not guarantee identity-preserving final results for the interrupted utterance; dedupe/turn ownership remains mandatory.

## Recommended target component/data flow (if owner approves Option B)

```text
Chrome getUserMedia (mic permission, hardware echo cancellation)
       |
       v WebRTC audio track (not per-turn file uploads)
LiveKit room / participant identity / Agent dispatch
       |
       v
AgentSession (per-session audio input, Silero VAD, turn handling)
       |
       +---- speech_start/interrupt ----> cancel old response epoch
       |
       v audio frames
STT.stream() -- streaming-native recognizer -- interim hypotheses
       |                                          |
       |                                          +--> UI captions only (replaceable, non-authoritative)
       v FINAL transcript + session/turn/seq/epoch
TurnCommitter: exactly one commit per logical turn
       |
       v
Coaching state/LLM (Ollama) -> Edge TTS -> LiveKit audible playback
```

### Transcript and turn invariant

- `session_id` identifies a session; `participant_id` authorizes audio owner; `stream_epoch` increments whenever a recognizer reconnects or is replaced; `turn_id` is assigned when a new VAD/user-turn begins; `revision` increases for interim updates; `response_epoch` invalidates stale LLM/TTS after barge-in.
- Interim transcript: mutable/non-durable/display only; **never** trigger permanent coaching correction, scores or retry. The provider must not be trusted to produce word-level timestamps unless capability verified.
- Final transcript: at-most-once commit for `(session_id, turn_id)` with authoritative provider identity, monotonic revision and turn boundary confirmation. One final does not imply success until recognized/acknowledged in the state machine.
- Out-of-order/duplicate finals are ignored by commit dedupe; *missing* final is surfaced as `STT_UNAVAILABLE` / `TURN_UNCERTAIN`, not invented.
- Reconnect on a **new stream epoch** invalidates all pending old interim/final events. Do not automatically replay old utterances: no persisted raw audio by design.
- Exactly-once cross-process processing cannot be guaranteed just by LiveKit; implement idempotent logical commits and explicit acknowledgement at controlled boundaries.
- STT transcript source is selected once per active session; **never** mix both sources as equally authoritative. Any provider fallback must issue an observed source-change event with privacy disclosure and versioned transcript provenance.

### Audio mechanics / latency

- PCM frames / sample rate and resampling requirements are provider-specific; validate capability and conversion rather than inventing a universal sample rate.
- Audio should move incrementally via WebRTC → LiveKit STT stream, not be accumulated in MediaRecorder for entire utterance in the normal target path.
- Separate **VAD speech end**, provider finalization, `turn_committed`, Ollama first token, Edge first decoded PCM, and **browser first audible** timestamps. Do not substitute LLM TTFT for speech-end-to-audible latency.
- Endpointing has latency/accuracy trade-offs. LiveKit's default min/max delay and any STT-side end-of-utterance delay can add up; select values only with approved G50 real-device tests. The p95 <=2 s target is **not yet demonstrated**.
- Adaptive interruption and false-interruption handling are existing LiveKit capabilities in docs. Whether installed version and selected STT can meet T-04/T-05 must be proven with physical headphones and built-in speakers.

## Throughput, backpressure, overload

### Separation of concerns
- **Agent worker admission:** use LiveKit `AgentServer.load_fnc/load_threshold`, per-job process isolation, prewarm, dispatch capacity and autoscaling where deployment supports them. On self-host, the threshold must reflect simultaneous CPU/RAM/active streams and Ollama contention, not only HTTP request count.
- **STT provider admission:** limit **active concurrent recognizer streams** per worker/provider; pending session joins are bounded with timeout and retryable status; on saturation reject new sessions or enter explicit text-only degraded mode *only if owner-approved*. Do not buffer unlimited continuous microphone audio in RAM.
- **Per-stream load:** use SDK streaming backpressure semantics and cancel stream during disconnect/interrupt/terminate. Do not drop in-progress audio chunks silently because it corrupts recognition. Where provider cannot keep up, surface overload, stop/close stream cleanly and re-establish a new epoch. **No invented fixed buffer size** until model/provider test determines safe frame budget.
- **Recovery:** isolate faults by session; no global mutable STT stream. Restarting the agent may recover infrastructure, but must NOT resurrect an ended user session or replay a stale response.
- **Scaling caveat:** worker horizontal scale does not imply Ollama/Edge/STT downstream scale. Provision model concurrency, shared CPU/RAM and external provider limits independently. Per 3vCPU WSL CPU-only box, **capacity is UNKNOWN** until load tests; do not promise N concurrent sessions.

### Failure and recovery matrix

| Fault | Behavior | Invariant / observable evidence |
|---|---|---|
| Browser mic denied/unplugged | visible actionable error; do not start fake STT | no fabricated learner turn |
| Streaming STT no first/any events | bounded deadline, `STT_UNAVAILABLE`; terminate/reconnect new epoch only when safe | no infinite pending spinner |
| STT disconnect mid-utterance | reject incomplete turn/ask learner to repeat once recognizer healthy; no hallucinated final | no replay without audio, stream epoch advanced |
| STT bad partial after good final | discard stale update | exactly one committed turn |
| STT fallback provider switch | if approved provider exists, emit source-change, reset epoch; re-transcription only for legitimately retained in-memory current segment if separately allowed | avoid double correction, disclose privacy boundary |
| Ollama busy | backpressure at turn/admission boundaries; expose `busy` or retryable status | no silent unbounded queue |
| Edge TTS fails after partial audio | avoid restart of spoken response mid-utterance without explicit policy | stale audio cancelled, no duplicate spoken reply |
| User interrupts AI | LiveKit interruption + response epoch cancellation (LLM/TTS/audio) | new turn processed and old audio stops |
| User disconnects/ends | close STT stream and worker job, cancel old epochs | old session never resumes automatically |
| Worker dies | agent server lifecycle handles worker availability; app session state must still reconcile disconnect and avoid old-session resurrection | one logical session authority |

### Fallback safety

LiveKit fallback adapters are SDK mechanisms, not blanket approval to invoke a new cloud STT processor. Before enabling a fallback, approve its provider, data residency/disclosure, price/limits, output compatibility and per-session source switch semantics. If there is **no owner-approved fallback**, choose `STT_UNAVAILABLE` + retry/new session; avoid silent browser transcript substitute.

## Capacity verification plan (L2/L3; values pending)

- Test isolated streaming STT adapter with real/representative audio frames, controlled injected delays, jitter, packet loss, timeout and provider disconnect.
- Sweep concurrency **1, 2, 4, 8, ... only while safe**, watching CPU, RSS, per-provider streams, event-loop lag, queue depth/age, memory and end-to-end turn latency. Stop at first unsafe saturation; do not assume 8 users supported.
- Run sustained-soak sessions and churn (joins/disconnects) separately; verify no leaked jobs/streams or stale room/token identities.
- Record `active_sessions`, `stt_active_streams`, `stt_stream_reconnects`, `interim_to_final_delay`, `vad_end_to_final`, `turn_duplicate_suppressed`, `session_rejected_overload`, `stt_errors_by_code`, `speech_end_to_first_audible_p50/p95`, and per-worker CPU/RSS.
- Do not persist raw audio or unconsented transcripts. Instrument only metadata and privacy-approved text evidence.
- Gate T owner values: 50 attempts per G50-W1–W4; target speech-end→first audible p95 <=2 s; T-04 barge-in >=95% and audio stop p95 <=500ms; T-05 echo false-turn prevention >=95%; full layer-3 measurements **NOT RUN**.
- **OPEN:** exact STT provider, deployment topology, maximum concurrent sessions, STT WER/accuracy thresholds by learner accent and noise, queue/timeout sizing, provider failure ceiling, network profile, and session fallback UX. Do not silently manufacture acceptance targets.

## Implementation boundaries (future only; NOT AUTHORIZED)

1. `apps/backend/scripts/livekit_agent.py`: adapt chosen STT plugin/stream via LiveKit; reuse native AgentSession; no competing browser-originated final turn commits after transition approval.
2. `apps/web/src/features/voice/VoicePage.tsx` and `apps/web/src/lib/speech/webSpeech.ts`: remove/disable competing browser-final commit **only if owner approves Option B**; keep UI captions and mic controls consistent with single-source behavior.
3. `apps/backend/src/english_learning_api/domain/voice/audio_pipeline.py`: provider-neutral turn/epoch/idempotency contract; never hardcode source-agnostic 'ready' from VAD alone.
4. `apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py`: authenticated, session-scoped room tokens; no client-controlled arbitrary user_id/room in production.
5. Dedicated provider adapter / observability / fault injection tests; respect FastAPI clean architecture. Do not create a new custom SFU or upload path.

## Actual repo observations, 2026-11-07

- `livekit_agent.py`: `AgentSession(stt=build_stt(),vad=silero.VAD.load(),allow_interruptions=True)`; `RoomOptions(audio_input=True)`. `build_stt()` returns `None` if `VOICE_STT_URL` empty. When unconfigured, audio input/VAD **does not mean STT-ready**; default model/TTS path still conflicts with chosen Ollama/Edge.
- `VoicePage.tsx`: browser Web Speech finals sent via `lk.chat`; `turnPending` and `shouldDropFinalTranscript` suppress finals while AI speaks, which blocks true app-level barge-in; microphone also publishes to LiveKit.
- `webSpeech.ts`: `SpeechRecognition` uses `continuous=true`, `interimResults=true`, but the provider controls actual recognition timing and is not a server-stream API; `shouldDropFinalTranscript` intentionally drops finals during agent speech.
- Python deps: `livekit-agents[openai,silero]>=1.8,<2`; `edge-tts>=6.1`. The latest online docs may describe APIs beyond the pinned installed SDK; validate at implementation time.
- Prior Qwen minilab: CPU LLM only; does not prove streaming speech load/latency.

## Authoritative primary references (read 2026-11-07)

- LiveKit Python STT contracts: https://docs.livekit.io/reference/python/livekit/agents/stt/index.html
- LiveKit STT model guide, VAD/StreamAdapter: https://docs.livekit.io/agents/models/stt/
- LiveKit turn detection/interruption: https://docs.livekit.io/agents/logic/turns/
- LiveKit session and per-component metrics: https://docs.livekit.io/agents/ops/logging/
- LiveKit STT fallback behavior: https://docs.livekit.io/agents/logic/fallback-strategies/
- LiveKit AgentServer worker load/health: https://docs.livekit.io/agents/server/options/
- LiveKit self-hosted dispatch/autoscaling: https://docs.livekit.io/deploy/custom/deployments/
- MDN Web Speech recognition (browser/service limitations): https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- MDN Web Speech usage: https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API

## Self-review / caveats

- **Do not conflate transport streaming with STT streaming**: browser WebRTC publishing is continuous even if no STT is configured, and `StreamAdapter` buffers batch recognition.
- **Do not conflate LiveKit fallback with guaranteed transcript continuity**: partial utterances, versioned final events and privacy need separate contracts.
- **Do not claim "exactly once" delivery** over networks; require logical idempotency and finite bounded state.
- **Do not claim scale from worker count**: Ollama/Edge/STT provider shared bottlenecks remain.
- **Do not violate earlier owner browser-STT choice**: Option B changes an explicit product decision and needs explicit sign-off.
- **Do not mark Gate R/P/Architecture or physical acceptance PASS** because docs were reviewed.

## Subsequent owner direction — browser-first default

**Superseding product choice:** user prefers browser-native STT now because server RAM is approximately 4 GiB and requires a replaceable STT interface. See [ADR-STT-002 Browser-first / Pluggable](STT-BROWSER-FIRST-PLUGGABLE-ADR.DRAFT.md). This research's server-streaming option remains a **future migration candidate**, NOT the selected default. STT model/provider is not chosen; Edge TTS is unchanged; all related testing gates remain pending.
