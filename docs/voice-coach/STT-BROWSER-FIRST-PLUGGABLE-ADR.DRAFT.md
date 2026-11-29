# ADR-STT-002 — Browser-first STT with replaceable provider contract

**Date:** 2026-11-07
**Owner direction:** Browser built-in STT is preferred because the target local server has around 4 GB RAM, making an additional locally hosted STT model impractical. Design an interface so a model/cloud STT provider can replace browser recognition later.
**State:** PRODUCT DIRECTION OWNER-SELECTED; **ADR DRAFT**, NOT ARCHITECTURE PASS. Provider migration/production code not authorized by this decision.
**Existing approved stack:** LiveKit + Ollama (fixed Qwen2.5 0.5B) + Edge TTS. **STT != TTS**: Edge TTS is speech output; browser Web Speech is transcription.
**Relationship to ADR-STT-001:** this owner decision resolves the architecture recommendation in favor of **Option A (browser STT)** now. The server-streaming STT design in ADR-STT-001 remains a future replaceable adapter option, NOT the currently chosen runtime.

## Decision

1. **Default STT:** Chrome Desktop `SpeechRecognition` / `webkitSpeechRecognition` through a replaceable `SpeechRecognitionProvider` (or `SttProvider`) abstraction. Allow interim/final events. Never run a second default server-side STT model on the constrained ~4GB server.
2. **Single authority:** one provider per session can commit final learner transcripts. No simultaneous browser + server final commit. Intermediate hypotheses are for UI only.
3. **Provider abstraction must not bake browser-specific assumptions into coaching:** event normalization, bounded lifecycle, status/diagnostic events, turn IDs, error categories, source provenance and idempotent final commit. For model STT migration, the transport/audio source may change, but the canonical transcript boundary and coaching code remain stable.
4. **LiveKit reuse:** LiveKit `lk.chat` text input is an existing path for the browser final; official docs note that text sent to `lk.chat` interrupts existing agent speech and triggers reply. Use native behavior unless a scoped custom handler is justified. Reconcile `VoicePage.tsx` suppression of finals while tutor speaks; do not solve echo by making barge-in impossible.
5. **Capacity:** server hosts LiveKit voice processing, Ollama and Edge TTS adapter, but *not* a local STT model by default. Browser STT reduces server-side ASR compute burden, not necessarily overall per-session load. On Chrome the recognition service may be network-backed (privacy notice required), and neither browser throughput nor availability is guaranteed.
6. **Resilience:** no automatic undocumented STT provider switch. Failure state is visible and bounded; user can retry/start a new session as policy allows. Local/server/cloud provider fallback requires explicit consent/privacy and approval. Never fabricate a transcript.

## Proposed provider-neutral contract (TypeScript for illustration, NOT IMPLEMENTED)

```ts
type SttProviderId = 'browser-web-speech' | 'server-streaming'; // extensible registry
type SttStatus = 'idle' | 'starting' | 'listening' | 'recovering' | 'unavailable' | 'stopped';
type SttErrorCode =
  | 'permission-denied' | 'unsupported' | 'network'
  | 'no-speech' | 'service-unavailable' | 'audio-device'
  | 'aborted' | 'overload' | 'unknown';

type SttEvent =
  | { kind: 'status'; sessionId: string; provider: SttProviderId; epoch: number; status: SttStatus }
  | { kind: 'interim'; sessionId: string; provider: SttProviderId; epoch: number; turnId: string; revision: number; text: string }
  | { kind: 'final'; sessionId: string; provider: SttProviderId; epoch: number; turnId: string; revision: number; text: string }
  | { kind: 'error'; sessionId: string; provider: SttProviderId; epoch: number; code: SttErrorCode; recoverable: boolean };

interface SpeechRecognitionProvider {
  readonly id: SttProviderId;
  isSupported(): Promise<boolean>;
  start(config: { sessionId: string; language: string; onEvent: (event: SttEvent) => void }): Promise<void>;
  stop(): Promise<void>;
  dispose(): Promise<void>;
}
// NOTE: a future server STT implementation also requires an AudioSource/Transport adapter.
// Do not assume browser and server share getUserMedia/PCM access or identical interim semantics.
```

### Responsibilities and boundaries

| Layer | Responsibility | Not allowed |
|---|---|---|
| `BrowserSpeechRecognitionProvider` | wraps browser Web Speech lifecycle, interim/final, permission/network errors, restart policy | mutates Coaching Engine directly; creates final based on partial |
| `SttCoordinator` client | chooses a provider once, assigns session/epoch/turn IDs, normalizes events, performs final dedupe, stops on explicit end | silently switches provider, stores raw audio, unbounded restart |
| LiveKit transport adapter | send canonical **final** using `lk.chat` existing path; map server ACK or semantic commit separately | assume transport send success means coaching turn committed; two final authorities |
| `ServerStreamingSttProvider` future | maps server LiveKit STT event stream to the same normalized contract; audio via WebRTC and service-side stream | starts concurrently with browser STT as equal authority |
| Coaching engine | consumes canonical validated final turn, learner level/topic and session state | processes mutable interim, manufactures pronunciation score from transcript |
| Operational policy | explicit degradation/permission/timeout UI; tracking | infinite spin, retry storms, raw-audio persistence |

### Event-flow rules

- `interim` can be superseded freely; do not push partials to tutor history or call Ollama.
- `final` is canonical only after validation/dedupe; exactly one logical commit for `(sessionId, turnId)`; transport delivery is at-least/at-most depending SDK route, so implement idempotent state rather than claiming network exactly-once.
- On `error` or recognizer `onend`, enter a bounded recovery state. `stop()` on user mute/end/pause must not accidentally auto-restart.
- Advance `epoch` on *actual recognizer replacement/restart*; stale callbacks from prior epoch cannot send final. Do not lose legitimate final if end/restart races: define owner-verified timing rules and test them.
- Provider changes only at an explicit safe session boundary, with source identity, approved privacy disclosure, and no double-commit.
- The browser provider is not assumed to support actual audio sample streaming or guaranteed continuous uptime; `continuous=true`/ `interimResults=true` request behavior, not provider-level SLA.
- Reconcile browser echo suppression and barge-in: old source currently discards finals while agent speaks. Distinguish intentional speech from echo (headset/speakerphone), and verify with G50 physical hardware. Do NOT simply remove suppression and call it solved.
- Pause/mute/expiry/early end/disconnect are governed by approved session lifecycle policy; complete race-oracle details remain OPEN.

## Streaming, load and failure criteria

- **Streaming user experience:** interim captions during recognition, final as soon as browser emits it, no file-per-turn upload. Do not claim low-latency finalization without instrumented G50 measurement.
- **Load:** no per-session local STT model. Bounded browser recognizer restarts, memory and listener cleanup, no duplicate event subscriptions. On backend, apply admission limits based on real concurrency of LiveKit jobs + Ollama + Edge TTS.
- **Failure codes:** map browser `not-allowed`, `service-not-allowed`, `network`, `no-speech`, `audio-capture`, `aborted`, unsupported and unknown to stable categories; user-visible UI must distinguish permission denial, transient failure and unavailable provider.
- **No silent fallback:** on browser STT outage, pause new voice turns / offer retry with a truthful degraded-state message; never mark session voice ready solely because WebRTC room is connected.
- **Recovery:** finite retry attempts with bounded backoff and only when session is active, unmuted and browser permissions valid. Exact retry budget and jitter to be measured/approved, not invented.
- **Observability:** non-content counters for recognizer starts, restarts, errors by code, interim→final delays, duplicate final suppression, turn-to-first-audible, session status; privacy-gated transcript persistence <=30 days opt-in, no persistent raw learner audio.
- **Acceptance:** physical G50 W1..W4 Chrome newest and preceding Stable, 50 attempts each, p95 speech-end-to-first-audible target <=2s, ≥95% intentional barge-in and no false echo turns, p95 stop <=500ms. These are approved **targets**, not verified results.
- **Capacity unknown:** do not infer concurrent session support or STT provider SLA from WSL/Ollama minilab.

## Existing source observations

- `apps/web/src/lib/speech/webSpeech.ts` already wraps Web Speech, but `shouldDropFinalTranscript(agentSpeaking, graceUntil)` rejects finals during tutor speech. It exports many aliases rather than a provider-neutral contract and currently also contains MediaRecorder upload helpers.
- `apps/web/src/features/voice/VoicePage.tsx` sends final text via `room.localParticipant.sendText(...,{topic:'lk.chat'})`, publishes mic audio through LiveKit, and guards with `turnPending`. These paths need one definitive transcript/turn commit policy.
- `apps/backend/scripts/livekit_agent.py` instantiates VAD + `build_stt()`, but if `VOICE_STT_URL` is absent, returns None; `audio_input=True` alone does not imply an active server STT or a duplex-ready route.
- `apps/backend/src/english_learning_api/domain/voice/audio_pipeline.py` still says llama.cpp and worker uses Pocket TTS: unrelated approved stack migration is pending, not changed by this STT ADR.

## Proposed implementation DAG (FUTURE / NOT AUTHORIZED)

1. STT-01 define `SpeechRecognitionProvider`, canonical event schemas, ownership and idempotency tests.
2. STT-02 wrap existing Web Speech as `BrowserSpeechRecognitionProvider`; parity tests for errors, interim/final and lifecycle.
3. STT-03 implement `SttCoordinator`, controlled restart/stop, structured diagnostics; negative tests for stale epoch and missing finals.
4. STT-04 adapt LiveKit `lk.chat` final transport, explicit turn ACK boundary, interruption handling; test no duplicate and no false barge-in.
5. STT-05 document `ServerStreamingSttProvider` adapter and audio source boundary for future upgrade only; do not choose/install a local model.
6. STT-06 capacity/failure matrix, Chrome on G50 physical devices, echo/barge-in benchmarks and accessibility/privacy review.

**Dependency:** STT-01 -> STT-02 + STT-03 -> STT-04 -> STT-06; STT-05 depends on STT-01 but no activation by default. Preserve T/R/architecture/production gates.

## Primary sources

- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/continuous
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/interimResults
- https://docs.livekit.io/agents/multimodality/text/
- https://docs.livekit.io/agents/logic/sessions/
- https://docs.livekit.io/agents/logic/turns/

## Decision / approval status

- **Owner-selected now:** Browser Web Speech STT preferred as low-server-memory default with pluggable interface, and preserve a future model STT migration path.
- **Not yet approved:** this precise interface signature, retry budgets, acoustic echo implementation, provider migration timing, network-dependent browser accuracy/availability claims.
- **Remaining blockers:** true full-duplex barge-in on real hardware, Chrome recognizer error recovery, sequence/ACK semantics, cloud recognition disclosure, exact latency and scalability, STT model/provider if migration happens.
- **Gate T:** pending open details. **Gate R:** research only. **Architecture ADR:** pending separate owner sign-off. **Production code:** not authorized.
