# Voice Coach — Architecture v2 (OWNER REVIEW DRAFT)

**Date:** 2026-11-08  
**Status:** `ARCHITECTURE_REVIEW_DRAFT` — **NOT APPROVED / NOT IMPLEMENTED**  
**Authority:** latest owner Voice Coach Blueprint + dated `docs/documents/DECISIONS.md` decisions. The four vNext deliverables are mutually referenced; existing repo documents remain historical.
**Target:** 1:1, hands-free, coaching-first conversation on Windows 11 25H2 x64 / Chrome Desktop newest and preceding Stable.
**Selected:** LiveKit; Ollama fixed `qwen2.5:0.5b`; Edge TTS; **Chrome Web Speech STT by default through replaceable provider interface**.
**Constraints:** ~4 GiB Debian WSL CPU-only backend; do **not** host an additional STT model for initial release. Browser recognition may process speech remotely. All production code is unchanged.

## 1. Decisions and non-goals

| ID | Decision / rationale | Status |
|---|---|---|
| A-01 | Browser `SpeechRecognition` / `webkitSpeechRecognition` is authoritative transcript producer for initial voice mode; canonical `SttProvider` lets future server-model STT replace it without altering coaching policy | OWNER DIRECTION SELECTED; exact API pending ADR sign-off |
| A-02 | LiveKit owns WebRTC transport, room, agent playout and supported interruption primitives; avoid custom SFU/VAD/transport | SELECTED REUSE; compatibility check pending |
| A-03 | Single `TurnCoordinator` commits a learner turn once and owns `turn_id`, `response_epoch` and ordering; browser partials never call LLM | PROPOSED DESIGN |
| A-04 | Ollama fixed Qwen2.5 0.5B via an existing LangChain/OpenAI-compatible boundary where viable; no runtime model switch; avoid LangGraph dependency unless state complexity is justified in isolated spike | OWNER RUNTIME SELECTED; adapter option pending |
| A-05 | Edge TTS is selected; introduce cancellable stream-to-PCM-to-LiveKit adapter, not full-WAV blocking synthesis; preserve TTS provider boundary | OWNER TTS SELECTED; integration pending |
| A-06 | Backend server is authority for authenticated learner/session identity, timer/expiry and persistence/consent; browser is a projection (and locally schedules UX), not session owner | PROPOSED DESIGN |
| A-07 | **No additional server-hosted STT** initially, no raw-audio persistence, no silent provider fallback, no second final transcript source | OWNER DIRECTION + POLICY |
| A-08 | No score unless evidence supports it; pronunciation numeric N/A without approved acoustic assessor; reporting outside critical audio response path | OWNER POLICY; validation pending |

**Non-goals:** re-selecting model/runtime; building own WebRTC; adding server STT by stealth; cloud fallback without consent; production readiness assertion; handling multi-user rooms as an accepted feature.

## 2. Component responsibilities

| Component | Owns | Must NOT own |
|---|---|---|
| Chrome Voice UI | mic permission, STT provider lifecycle, interim captions, aural UX, user intents | authoritative persistent session status or independent model selection |
| `BrowserSpeechRecognitionProvider` | Web Speech events, error mapping, controlled restart | coach state, storing audio, emitting synthetic finals |
| `SttCoordinator` | active-provider identity, epoch, interim revision, canonical final and dedup | two concurrent final authorities |
| LiveKit SDK client/room | media publish/subscription, remote playout, connection events | private auth policy or final text adjudication |
| FastAPI Session API | user authentication, scoped token minting, session owner, approved timer boundaries, deletion/consent | media transport, fake evidence |
| LiveKit agent / turn gateway | map canonical browser finals to LiveKit `lk.chat` **or a verified supported text-input interface**, interruption and stale epoch cancellation | duplicate browser/server STT commits |
| Conversation/Coaching policy | deterministic state transitions, selective correction, learner-controlled retry/level/topic, prompt context | infer pronunciation from transcripts or force retry |
| LLM adapter | fixed Ollama Qwen 0.5B generation/cancel, metrics | provider-specific policy decisions |
| TTS adapter | Edge online synthesis, decode/resample, stream/cancel, errors | hide provider failure as empty bytes |
| Score/report service | evidence-qualified six-skill report after ordinary expiry, opt-in storage | gate active speech or invent missing scores |
| Telemetry | non-content event metadata, latency measurements, failure denominators | raw audio persistence, unauthorized text logs |

## 3. Integration contracts (PROPOSED)

### 3.1 STT source: future-swappable, no runtime model today

```ts
type SttEvent =
  | { kind: 'status'; sessionId: string; providerId: string; epoch: number; state: 'starting'|'listening'|'recovering'|'unavailable'|'stopped' }
  | { kind: 'interim'; sessionId: string; providerId: string; epoch: number; turnId: string; revision: number; text: string }
  | { kind: 'final'; sessionId: string; providerId: string; epoch: number; turnId: string; revision: number; text: string }
  | { kind: 'error'; sessionId: string; providerId: string; epoch: number; code: string; recoverable: boolean };

interface SttProvider {
  readonly id: string;
  supported(): Promise<boolean>;
  start(args: { sessionId: string; lang: string; emit: (e: SttEvent) => void }): Promise<void>;
  stop(): Promise<void>;       // intentional stop suppresses restart
  dispose(): Promise<void>;    // releases listeners/handles
}
```

**AudioSource is separate**: browser recognizer controls its own capture/session and may use browser cloud processing; a future server recognizer consumes authenticated LiveKit audio. A shared STT *output* interface does not mean shared *audio input*.

### 3.2 Turn and response event envelope

```ts
type CanonicalTurn = {
  schemaVersion: 1;
  sessionId: string;
  participantId: string;       // server-bound identity, not client-authorized
  turnId: string;
  providerId: string;          // browser-web-speech initially
  sttEpoch: number;
  revision: number;
  text: string;
  submittedAtMonoMs: number;  // only comparable within same timebase
};
type TurnAck = { sessionId: string; turnId: string; status: 'accepted'|'duplicate'|'rejected' };
type ResponseControl = { sessionId: string; responseEpoch: number; action: 'start'|'cancel'|'end' };
```

**Caveat:** LiveKit `lk.chat` is an existing text channel, not by itself an application ACK/idempotency protocol. Either confirm supported server handling for the envelope + ACK, or provide a separate authenticated control channel; never assert `sendText()` success equals accepted tutoring turn. Reject text from non-owning participant or an ended/paused session. No client-chosen arbitrary participant/room authority.

### 3.3 TTS and LLM ports

- `TutorPort.generate(turn, state, abortSignal)` should stream text chunks or bounded sentence units; preserve correct cancellation semantics across session changes.
- `SpeechSynthesisPort.speak(textChunks, responseEpoch, abortSignal)` emits **decoded playable PCM frames** (resampled to SDK-required format), timestamps, and explicit errors. Edge TTS client may emit compressed chunks; do not treat a compressed chunk as PCM or claim it is immediately audible.
- `cancelResponse(responseEpoch)` stops tutor tokens, Edge network synthesis and LiveKit playout and prevents any stale chunks from being published. Cancellation ACK is distinct from actual browser audible-stop observation.
- Text buffering to short sentence boundaries is an implementation trade-off **OPEN**: raw token→TTS may make prosody worse; whole answer→TTS hurts first-audible latency.

## 4. Turn authority, state and timing

Source of truth: authenticated FastAPI session record + monotonic server timer; text final authority browser STT while active. LiveKit connection and agent job are **not** the persistent session owner.

- `turn_id` unique per session, monotonically allocated or collision-resistant, and idempotently committed; `stt_epoch` invalidates callbacks after recognizer restart/provider replacement; `response_epoch` invalidates old AI output on interruption.
- `interim` is volatile UI text only; `final` triggers one validated logical turn after session/permission checks.
- Timer starts on an observed *first audible agent speech* handshake (not on `session.start` or first token). Exact cross-client handshake, disconnect debounce and clock sync are **OPEN**.
- Pause suspends timer and conversation, resume restores remaining time; manual end immediate with no report; confirmed disconnect terminates with no report; normal expiry produces visual-only report after safe current-turn boundary.
- Overlap priority (OWNER-APPROVED): **manual end > confirmed disconnect > expiry > new turn**. Edge cases during agent-speaking/retry remain OPEN and must be tested before freeze.
- Learner can interrupt AI; app's current `shouldDropFinalTranscript` prevents genuine browser-final barge-in. Never fix this by blindly accepting AI echo as learner speech; require physical AEC/false-trigger tests.

## 5. Failure, overload and operational policy

| Failure | Desired deterministic behavior | Bound / open |
|---|---|---|
| mic permission/device lost | surface error and stop voice intake; no fake final | permission handling test |
| browser recognition unsupported/network/offline | enter `STT_UNAVAILABLE`, controlled restart only if active/unmuted, actionable retry UI | retry budget/backoff OPEN; don't silently switch server STT |
| browser STT final arrives twice/out of order | one accepted turn; stale epochs ignored | durable idempotency & ACK transport OPEN |
| LiveKit disconnect | mark reconnecting briefly only within approved policy; confirmed disconnect ends session, no stale restore | debounce/open |
| LLM slow/overloaded | bounded response deadline, visible failure, admission throttle | timeout/error-rate OPEN |
| Edge online streaming fails | cancel active audio, display failure; no empty-audio success | service terms/format/retry OPEN |
| AI echo vs learner interruption | require genuine user interruption, prevent echo false-turn and stale audio | real G50 acceptance pending |
| memory saturation ~4GiB | bound active jobs/LLM concurrency by measured RSS, reject new joins with explicit reason | capacity load test OPEN |

**Privacy:** browser-hosted STT may send audio to external service; Edge TTS sends synthesis text online. Require service-specific disclosure, opt-in text/report retention OFF by default, separate calibration opt-in OFF, max 30-day retained text/report and delete app-controlled stores/caches within seven calendar days of authenticated request. No persisted raw learner audio.

**Observability:** session/turn/epoch, browser STT events/error code, LiveKit media state, Ollama TTFT, TTS first decodable PCM, first browser audible playback, CPU/RSS/queue depths, approved G50 device metadata. No fabricated cross-clock subtraction: calibrate clock sources and use local observer instrumentation.

## 6. Reuse matrix / inspected branch gaps

| Repo location | Observed at source | Disposition |
|---|---|---|
| `apps/web/src/lib/speech/webSpeech.ts` | Web Speech wrapper, browser final suppression while AI speaks | wrap behind provider port; adjust only after echo/interrupt oracle |
| `apps/web/src/features/voice/VoicePage.tsx` | `lk.chat` finals, microphone publishes to LiveKit, turnPending guard | unify STT turn authority, status UX and stable ACK |
| `apps/backend/scripts/livekit_agent.py` | AgentSession + Silero VAD + optional server STT; currently PocketTTS and llama.cpp-labelled LLM | preserve native session/room; align single browser STT input, Ollama and Edge when implementation authorized |
| `apps/backend/src/english_learning_api/domain/voice/audio_pipeline.py` | single model constant but `TUTOR_RUNTIME='llama.cpp'`; London-specific prompt | align selected runtime, adaptable topic-level coaching policy |
| `apps/backend/src/english_learning_api/infra/tts/edge_tts.py` | buffers returned online data, catches all errors and returns empty bytes | cancellable Edge TTS stream port, error propagation and decoding |
| `apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py` | dev-only unauthenticated token for arbitrary body-provided room/user | **hard production blocker**: authenticated room ownership and bounded grants |
| `apps/web/e2e/voice-livekit.e2e.ts` | mocked Room and browser recognition | L2 only; cannot replace physical L3 |

## 7. Alternatives, trade-offs, rollback

- **Keep browser STT initially**: saves server STT model RAM, works with current code and decision. Risk: Chrome-specific API/cloud dependence, inconsistent timing, echo. Mitigate via provider abstraction, truthful status and G50 tests.
- **Server streaming-native STT later**: improves server-owned event observability, but consumes extra memory/network/provider capacity and needs new owner/provider/privacy approval.
- **Dual browser+server STT**: reject as default due to duplicate-final/turn ambiguity.
- **Custom VAD/media/session queue**: reject unless LiveKit native APIs cannot meet acceptance and isolated evidence documents why.
- **Rollback:** only to previously *verified* text-only/degraded mode as expressly labeled; not a voice acceptance PASS. No runtime/provider swap without new decision.

## 8. Review blockers and sign-off

1. STT final→agent accepted turn ACK, idempotency and interruption sequence.
2. Echo/barge-in owner-visible behavior proven on real microphone/headset/speakers (not required to *write* ADR, required before release).
3. Edge TTS chunk format/decode/stream cancellation compatibility and provider terms/privacy; isolated spike pending.
4. Authenticated token minting, room mapping and consent boundaries.
5. First-audible timing and state-machine races for timer/pause/expiry/disconnect.
6. Coaching & scoring quality with fixed Qwen, human rubric validity and permitted metrics.
7. Acceptance open thresholds and independent owner architecture approval.

**Gate status:** Gate T incomplete (values approved, blockers OPEN), Gate R existing minilab reused but compatibility unknown, Gate P documentation pending review; ADR **NOT APPROVED**, implementation **NOT AUTHORIZED**. Read [flows/state](FLOWS-STATE-V2.REVIEW.md), [acceptance v2](ACCEPTANCE-V2.REVIEW.md), [task DAG v2](IMPLEMENTATION-DAG-V2.REVIEW.md).
