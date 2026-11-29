# ML-02 — Edge TTS → decoded PCM → LiveKit playout, cancellation, failure and 4 GiB memory

**Date:** 2026-11-08  
**Status:** `SPEC_DRAFT_FOR_EXTERNAL_RUNNER__NOT_RUN`  
**Workstream responsibilities:** this workstream owns minilab/spec and independent evidence review **only**; external implementation party owns isolated spike code, experiments, instrumented measurements and fixes once authorized. No product-code edits or runtime execution in this spec session.
**References:** [ML-01](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md), [architecture](../ARCHITECTURE-V2.REVIEW.md), [Acceptance v2](../ACCEPTANCE-V2.REVIEW.md), [review handoff](../MINILAB-TO-SPEC-REVIEW-HANDOFF.md).

## 1. Research goals and invariants

**Question:** Can the owner-selected **online Edge TTS** supply a responsive and **cancellable** stream of decoded audible audio through the selected LiveKit Agents Python SDK while Ollama fixed Qwen2.5 0.5B operates on the ~4 GiB CPU-only WSL host?

Success in this isolated research requires **real audio bytes decoded from their actual transport encoding**, monotonic response epochs, cancellation propagation from tutor interruption through synthesis/decoder/LiveKit/output, bounded resource consumption, truthful errors, and non-content timing records. A single completed MP3 file, successful async iterator or `emitter.push` without real playback **does not** establish low-latency physical speech output.

Do not reselect PocketTTS or another TTS as an unapproved fallback. Do not run an additional local STT model. Online service terms/privacy must be reviewed before any rollout, and availability/rate limits are not presumed.

### Owner-selected vs minilab open

| Item | Already decided | Research not proved |
|---|---|---|
| Synthesizer | Edge TTS online | service permissions/terms, runtime reliability and throughput |
| Tutor | Ollama fixed Qwen2.5 0.5B | current agent compatibility / interleaved text chunks / contention |
| Orchestration | LiveKit Agents, reuse native TTS interface | exact supported `tts.TTS`, `AudioEmitter`, cancellation semantics for installed version |
| Initial STT | Chrome Web Speech | no server-side STT compute contention, no dual final authority |
| latency target | p95 speech-end→**first physically audible** <=2s (Gate V) | no current Edge streaming/L3 timing data |
| interruption | intentional >=95%, old audible stop p95 <=500ms (Gate V) | whether remote synthesis, buffered decoder and playout can actually stop |
| memory | ~3917 MiB RAM, 3 vCPU historic minilab | max safe concurrent sessions, decoder RSS and queue/overload behavior |

## 2. Observed current repo paths and explicit gaps

| Path | Source inspection at design time | Risk to investigate |
|---|---|---|
| `apps/backend/src/english_learning_api/infra/tts/edge_tts.py` | `EdgeTts.synthesize()` returns `bytes`, iterates `edge_tts.Communicate(...).stream_sync()`, concatenates every audio chunk in a bytearray; catches any exception and returns `b""` | synchronous/full-response buffering and silent error success; not a real cancellable, incremental LiveKit TTS path |
| `apps/backend/scripts/livekit_agent.py` | LiveKit worker `VoiceTutor` uses custom `PocketTTS` + `_PocketChunkedStream`, sends whole WAV response as PCM; LLM uses OpenAI-compatible adapter with llama.cpp-oriented default `LLM_URL` | stack drift and incorrect claim Edge TTS already integrated |
| `apps/backend/pyproject.toml` | dependencies `edge-tts>=6.1` and `livekit-agents[openai,silero]>=1.8,<2` | semver ranges do not prove actual installed API behavior; external runner must capture lock/install versions |
| `docs/research/qwen-runtime-minilab/report.md` | prior Qwen runtime selection on WSL ~4 GiB, 30 warm per engine | plain-text model benchmark cannot establish speech synthesis, audio decode, playout or p95 voice end-to-end |

**External primary source observation:** `edge-tts` project async example exposes `Communicate.stream()` and chunks with `type=audio` or boundary metadata. Its source currently configures **`audio-24khz-48kbitrate-mono-mp3`**, **not raw PCM**. An MP3 network chunk **need not align to a complete MP3 frame**; decoding each chunk separately is unsafe. Pin exact library version, inspect its negotiated output format and validate a **stateful streaming decoder** against real chunks. Project/source version may change; this is a reference, not pinned runtime proof.

## 3. Architectural hypothesis (to verify, not assume)

```mermaid
sequenceDiagram
    participant L as Ollama TextStream
    participant C as Sentence Chunker
    participant E as edge_tts.Communicate.stream()
    participant D as Stateful MP3 Decoder
    participant F as PCM frame adapter
    participant A as LiveKit Agent AudioEmitter
    participant B as Chrome audio output
    L->>C: tokens in fixed response epoch
    C->>E: bounded complete prosodic phrase
    E->>D: streamed encoded audio bytes (MP3)
    D->>F: decoded PCM samples
    F->>A: framed PCM at required sample rate/channels
    A-->>B: WebRTC playout
    Note over B: first playable PCM != first physically audible
    Note over L,A: on response epoch change, cancel LLM/TTS/decoder/queue and reject stale frames
```

**Three buffering alternatives for isolated comparison:**
- **A. Full-answer synthesis:** wait for full tutor text then generate audio; simple and legible but risks speech-end→audio latency, and cancellation occurs after expensive pending synthesis.
- **B. Bounded clause/sentence synthesis (recommended for experiment):** flush complete sentence or short clause with max buffered characters/time and limited in-flight requests; balance prosody vs response time.
- **C. Raw token-by-token synthesis:** potentially early first chunk but inefficient requests/prosody artifacts; likely reject except as controlled comparison.

Do not treat 'recommended B' as owner approval of exact chunk size or concurrency. Experiment/QA selects thresholds based on measured quality and memory within the already selected stack.

### Proposed external adapter boundary (design, not implementation)

```python
class SynthesisRequest:
    session_id: str
    response_epoch: int
    text_stream: object
    cancellation: object

class SpeechOutputPort:
    async def synthesize_to_pcm(self, request: SynthesisRequest):
        # yields frame envelopes with exact sample rate/channels/timestamps
        ...
    async def cancel(self, session_id: str, response_epoch: int) -> None:
        ...
```

**LiveKit nuance:** actual `tts.TTS` subclass, `tts.ChunkedStream` vs `tts.SynthesizeStream`, `AudioEmitter.initialize`, `push` and `end_input` contract must be checked in the **installed exact LiveKit SDK**. The sketch above is an application port, not a promise that SDK accepts that class directly.

## 4. Specific minilab hypotheses

| ID | Claim to verify | Evidence needed |
|---|---|---|
| H-01 | `edge-tts` async iterator provides audio before synthesis is complete | first-byte vs last-byte timing, chunk count, actual format, exact installed version |
| H-02 | MP3 stream can be decoded incrementally to playable PCM under chosen buffering bound | decoder name/version, output sample rate, channels, bit depth, no incomplete-frame artifacts |
| H-03 | LiveKit TTS integration sends *correct* PCM to native agent playout | pinned SDK interface proof, playback at listener, no MIME/encoding mismatch |
| H-04 | Cancel old response epoch halts synthesis, decoder, output queue and player | four cancellation timestamps + independent last audible sound; no stale PCM |
| H-05 | 4 GiB host remains stable for approved candidate concurrency | CPU, current RSS, peak RSS, swap, job/admission queue, OOM/overload events |
| H-06 | Errors from Edge service, decode and client transport are typed and observable | forced network disconnect, HTTP/WS error, malformed audio, decoder termination, user-visible failure |
| H-07 | Online TTS service terms and data transfer are acceptable | independent current-service legal/privacy/terms assessment, data-flow inventory |
| H-08 | Decoder / synchronous wrapper does not block LiveKit agent event loop | event-loop lag, heartbeat, backpressure under concurrent voices |

## 5. Isolated test matrix / positive and negative controls

| Test ID | Action/fixture | Required oracle | Evidence layer |
|---|---|---|---|
| ML02-01 | short original tutor answer through Edge, stream audio chunks | chunk types, byte counts, first/last timing, nonempty valid output | L2 isolated |
| ML02-02 | long original answer with phrase boundaries | phrase grouping, bounded queue, decoder flush on end, no truncation | L2 |
| ML02-03 | deliberately split an MP3 frame across two ingress chunks | **stateful decoder** handles it; no raw byte push as PCM, no per-chunk stateless decode | L1 |
| ML02-04 | decoder receives malformed/truncated MP3 stream | actionable typed error; no silent `b""`, no success state | L1+L2 |
| ML02-05 | instant cancel before first Edge byte | abort request, no emitted PCM or stale audible sound | L1+L2 |
| ML02-06 | cancel while MP3 pending decoded/playout queued | stop/discard frames for old `response_epoch`, verify queue drains; no continued stale response | L2; L3 audio stop needed |
| ML02-07 | cancel during actual Chrome audible speech, then new turn | old audible stops, new response distinct; measure physical old-audio stop | L3 |
| ML02-08 | Edge WS timeout, DNS failure, service throttling / invalid response | precise errors and bounded retry, visible unavailable state, no unlimited buffering | L1+L2 |
| ML02-09 | 2+ candidate simultaneous voice sessions on 4 GiB CPU (admission bounded) | peak RSS/CPU/queue and failure/overload report; no invented supported concurrency | isolated load |
| ML02-10 | Ollama generation + Edge decode + LiveKit playout overlap | event loop not blocked; instrument first token/first MP3/first PCM/first audible | L2+L3 |
| ML02-11 | end/mute/pause during buffered text & audio | terminal/paused output excludes old epoch, no stale chunks after resume | L1+L2 |
| ML02-12 | opt-out storage and third-party content boundary | no learner audio persistence, only intended tutor text sent out, provider notice/terms reviewed | audit |

**Do not interpret ML02-03 fake split frames as end-to-end audio success.** Mock audio tests prove decoder contract only. Physical L3 in ML02-07/10 must use actual mic/playback with device/observer protocol; final Gate V includes owner-selected 200 attempted turns and specialized barge-in cohorts.

## 6. Metrics + resource budget to report, NOT performance claims

```yaml
run_id: "<external runner fills>"
code_sha: "<exact isolation branch commit>"
sdk_version: "<installed livekit-agents version>"
edge_tts_version: "<installed edge-tts version>"
model_digest: "<fixed qwen model digest>"
host: {os: "WSL Debian", vcpu: 3, ram_mib: 3917}
request_id: "<pseudonym>"
session_id_hmac: "<non-content identifier>"
response_epoch: 0
text_chunk_policy: "<A|B|C and measured limits>"
edge_first_encoded_byte_ms: null
edge_last_encoded_byte_ms: null
decoder_first_pcm_ms: null
livekit_first_frame_published_ms: null
browser_first_audible_observer_ms: null
cancel_request_ms: null
cancel_adapter_ack_ms: null
cancel_last_frame_emitted_ms: null
actual_audible_stop_observer_ms: null
server_rss_peak_mib: null
server_cpu_peak_percent: null
swap_peak_mib: null
active_sessions: null
decoder_queued_pcm_frames_peak: null
edge_error_code: null
failed_attempts: null
timebase_id: null
status: NOT_RUN
```

**Cross-clock rule:** do not subtract server timestamp from browser audible observation without independently calibrated clocks. **No raw learner audio, transcript or saved synthetic voice files** in product/QA artifacts. For isolated decoder fixtures use generated deterministic audio bytes held only ephemerally; publish metadata/hash instead of protected recordings.

### Candidate acceptance for the isolated spike

- **Research ACCEPT** only if H-01–H-08 evidence applicable to tested scope has complete data, no unbounded queue, no event-loop blocking, actual decoded PCM verified by SDK, cancellation and errors are observable; H-07 compliance separately signed where necessary.
- **CHANGES REQUESTED** if partial pipeline works but at least one negative control fails or code uses full-response buffering while claiming streaming.
- **BLOCKED** if provider terms prohibit use, native SDK compatibility unresolved, unobserved L3 stop, no resource/clock provenance or network condition not reproducible.
- **REJECT** if decoder blindly treats MP3 bytes as PCM, source stores learner raw audio, ignores response epochs, silently substitutes PocketTTS or makes fake PASS claims.
- The owner-selected **p95≤2s speech-end→audible** and **p95≤500ms audible stop** belong to subsequent **Gate V independent real-device testing**; minilab data informs design and cannot waive the approved thresholds.

## 7. External runner handoff and review rubric

External runner provides:
1. `ML02-RUN-MANIFEST.yaml`: exact versions, environment, permissions, baseline/head SHA, branch and tools, audio/voice parameters, test cases and counts.
2. SDK compatibility matrix: pinned `livekit-agents` TTS interfaces and audio types, decode/conversion and cancellation APIs; link exact source/docs revisions.
3. Typed error table: network/DNS/WebSocket/service limit/malformed audio/decoder/queue/timeout/mute/pause/end, detection and expected state.
4. Red/green fixture output per ML02-01..12, non-content timestamp metrics and raw run exit status, including failures.
5. Event trace of cancellation propagation with **independent last-audible observation** if L3 actually run.
6. CPU/RSS/swap traces on ~4 GiB machine with load/admission profile; no invented maximum number of sessions.
7. Service terms/privacy/usage evidence (Edge online platform and `edge-tts` client) for security/legal reviewer.
8. ADR recommendation for text chunking/decoder/PCM and rollback/failure strategy; do not commit to production without separate Gate E authorization.

**Reviewer outputs:** `REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE | CHANGES_REQUESTED | BLOCKED_MISSING_EVIDENCE | REJECTED` with exact SHA and issue reproduction. **Spec authoring ≠ minilab ran.**

## 8. Primary sources to verify at external run

- `edge-tts` upstream Python async streaming example: https://github.com/rany2/edge-tts/blob/master/examples/async_audio_streaming_with_predefined_voice_and_subtitles.py
- `edge-tts` upstream implementation (configured MP3 source format on presently reviewed code): https://github.com/rany2/edge-tts/blob/master/src/edge_tts/communicate.py
- `edge-tts` upstream README / third-party service description: https://github.com/rany2/edge-tts
- LiveKit Python Agents and TTS reference: https://docs.livekit.io/reference/python/livekit/agents/tts/index.html
- LiveKit text input and reply path: https://docs.livekit.io/agents/multimodality/text/

All docs/source semantics must be confirmed against installed pinned version; unpinned `main/master` may change.
