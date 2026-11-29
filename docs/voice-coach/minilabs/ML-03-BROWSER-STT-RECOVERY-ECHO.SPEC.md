# ML-03 — Chrome Browser STT recovery, error taxonomy, echo and true interruption

**Date:** 2026-11-08  
**Status:** `SPEC_DRAFT_FOR_EXTERNAL_RUNNER__NOT_RUN`  
**Authoring owner:** Voice Coach planning / independent review workstream.  
**Execution owner:** separate owner-assigned minilab/implementation workstream. No source-code changes or tests executed by this document.
**Product stack remains fixed:** Chrome Web Speech browser-first STT through a replaceable `SttProvider` / `SpeechRecognitionProvider`, one authoritative final transcript per session; LiveKit, Ollama fixed Qwen2.5 0.5B, Edge TTS, approximately 4 GiB server. No alternate server STT fallback is authorized.
**Dependencies:** [ML-01](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md), [Acceptance v2](../ACCEPTANCE-V2.REVIEW.md), [Q-01..08 protocol](../GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), [minilab handoff](../MINILAB-TO-SPEC-REVIEW-HANDOFF.md).

## 1. Objective / key research decision

Determine whether Chrome Web Speech recognition can be safely restarted after normal `onend`, permission/network/service errors, device changes, pause and AI talk, without losing an intentional learner interrupt, accepting an echo of the tutor as a learner final, duplicating old turn results or blocking the session indefinitely. This is a **behavior/measurement** study, not a new STT vendor selection.

**Boundary:** `onend` is a recognizer lifecycle event, **not** proof of a LiveKit disconnect. `onerror` is an error event, **not** permission to fabricate a transcript. A browser's `continuous=true` request does **not** prove never-ending recognition; `interim` captions are never final turn commits.

### Source-observed baseline (not a run)

| Repo source | Existing behavior | Minilab risk |
|---|---|---|
| `apps/web/src/lib/speech/webSpeech.ts` | `startRecognition` uses `SpeechRecognition` or `webkitSpeechRecognition`; requests `continuous=true` and `interimResults=true`. `recognition.onerror` calls callback, `onend` calls callback, but `recognition.start()` exceptions are swallowed and a handle may still be returned. | False 'listening', silent start failure, no bounded recognition recovery guarantee |
| `apps/web/src/lib/speech/webSpeech.ts` | `shouldDropFinalTranscript(agentSpeaking, agentSpeakingUntil)` returns true while tutor speaks or in grace period. | AI echo is prevented at the cost of **dropping real human barge-in**, conflicting with owner acceptance |
| `apps/web/src/features/voice/VoicePage.tsx` | `STT_RESTART_MS=100`, `AGENT_SPEAK_GRACE_MS=300`; recognizer suspended while turn pending and restart conditioned on tutor state. | Restart storm, stale callbacks, intentional interruption blocked, mixed state transitions |
| `apps/backend/scripts/livekit_agent.py` | `AgentSession` with `allow_interruptions=True`, Silero VAD, `audio_input=True`; server STT optional and absent when URL not configured. | LiveKit VAD detecting published learner mic does not by itself distinguish speaker echo or confer authoritative transcription |

**Runner must pin exact branch SHA, Chromium build, Web Speech mode/provider, SDK version and hardware before comparing behavior.** Existing code alone is **L1 source observation**, not L3 proof.

## 2. Proposed research state model (design hypothesis)

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> STARTING: explicit start, consent and permissions
    STARTING --> LISTENING: recognizer ready
    STARTING --> UNAVAILABLE: unsupported or denied
    LISTENING --> RECOVERING: recoverable onerror/onend
    LISTENING --> SUSPENDED: pause/end/intentional bounded action
    RECOVERING --> LISTENING: restart accepted in same session epoch
    RECOVERING --> UNAVAILABLE: retry budget exhausted
    SUSPENDED --> LISTENING: explicit resume and valid session epoch
    LISTENING --> STOPPED: terminal session
    RECOVERING --> STOPPED: terminal session
    SUSPENDED --> STOPPED: terminal session
    UNAVAILABLE --> STOPPED: terminal session
    STOPPED --> [*]
```

`RECOVERING` is a **candidate state**, not an implementation claim. A genuine learner barge-in **must not be guarded away just because `tutor_speaking=true`**. Separately specify echo detection, participant attribution and cancel path, then verify against devices. False echo and missed true barge-in are **joint acceptance constraints**, not interchangeable fixes.

### Hypothesis-bound recovery policy for independent comparison

| Candidate | Behavior | Benefit / risk |
|---|---|---|
| A — Immediate | restart automatically after any `onend`, including errors, 100 ms delay | simple; may thrash Chrome service or disregard permission denial |
| B — Bounded classified (recommended **for testing**, not owner-selected new parameter) | classify `normal end / no-speech / network / service unavailable / permission denied / audio capture / aborted`, finite backoff/retry budget, explicit unavailable UI and manual retry | reproducible and respectful of permissions; exact count/timeouts and service rate limits OPEN |
| C — Manual only | stop on any recognizer end/error and ask learner to restart | predictable; can disrupt natural conversation and reduce hands-free usefulness |

**Do not freeze B retry delay, budget, or error mapping until runner produces pinned Chrome event traces and reviewer signs.** Never auto-restart on explicit abort, blocked permission or after terminal session. Do not auto-switch provider.

## 3. Research test matrix — required positive and negative cases

| ID | Trigger / condition | Expected oracle | Evidence layer |
|---|---|---|---|
| ML03-01 | Valid browser final from real utterance while tutor silent | one authoritative final → one accepted learner turn (ML-01 correlation required) | L2+L3 |
| ML03-02 | Interim hypothesis revised multiple times before final | interim-only captions; only final commits | L1+L2 |
| ML03-03 | Browser fires normal `onend` while session should listen | finite controlled restart; no permanent fake listening state | L1+L2; L3 for device behavior |
| ML03-04 | `no-speech` and `aborted` produced separately | no synthetic final; aborted deliberate stop does not loop | L1+L2 |
| ML03-05 | Mic permission denied, unavailable API or capture device unplug | explicit unavailable UI; no permission retry loop | L1+L2+L3 |
| ML03-06 | Network/recognition service error followed by recovery | bounded retry; expose failure and recovery; no silent model fallback | L1+L2+L3 |
| ML03-07 | Two `onend` callbacks + restart race | one current recognition instance; no overlapping recognizers | L1+L2 |
| ML03-08 | Result callback from disposed/stale `sttEpoch` | discard and record reason; no old response | L1+L2 |
| ML03-09 | Pause while interim exists; resume | pause blocks new finals; clear or restore according to reviewed explicit policy, never commits stale interim | L1+L2 |
| ML03-10 | Session ends/disconnect confirms during retry timer | zero post-terminal restarts/commits; no old session resurrection | L1+L2 |
| ML03-11 | AI speech audible over laptop speakers with **no learner speech** | zero phantom learner turns; tutor speech not interrupted by its own echo | **L3** |
| ML03-12 | Learner speaks while AI audibly speaking (headset) | intentional barge-in accepted; old audible playback stops, fresh turn correct | **L3** |
| ML03-13 | Same true barge-in with laptop speakers + room noise | accept learner despite ongoing tutor speech; echo not misattributed | **L3** |
| ML03-14 | Nonverbal ambient noise and AI-only loudspeaker input | no hallucinated final/coaching turn, fault visible in diagnostics | **L3** |
| ML03-15 | Short backchannel (“uh-huh”) vs genuine request to interrupt | independently labelled events, no indiscriminate discard; behavior per reviewed turn policy | L3 + observer |
| ML03-16 | Browser goes background/foreground / device switches | explicit recognition state, bounded restart and attribution; no duplicate final | L2+L3 |
| ML03-17 | Repeated quick user start/stop/end actions | no handle leak, timer leak, duplicate mic permission prompt or infinite restart | L1+L2 |
| ML03-18 | Chrome STT cloud endpoint unreachable while LiveKit remains connected | recognizer reports unavailable; LiveKit room may remain healthy; no fabricated transcript | L2+L3 |

**Physical test overlap:** owner already selected **40 real intentional interruptions + 40 echo/noise negative controls per audio route** (160 specialist L3 trials total), quiet/moderate-noise split. These are **not silently included** in the separate 200 attempted G50 latency turns. Exact Chrome-version balancing, noise-level calibration and observer instrumentation are Q-03 OPEN; use L3 trial IDs and report every attempt.

### L3 observer definitions

- True barge-in begins only when **human learner speech starts while tutor audio is physically audible**. `SpeechRecognition.onresult` is too late and not a speech-onset observer.
- Playback stop is the **last physically audible old response**, not a `cancel()` call or `isSpeaking=false` UI state. Report measured onset→stop, p95 ≤500 ms only when clock-calibrated.
- Echo negative-control has **no human learner utterance**. No false `turnId` and no agent cancellation. Candidate pass threshold ≥95% negative controls.
- True interruptions accepted ≥95%. Failed/invalid attempts remain in logged denominators with reason; independent evaluator adjudicates noisy/ambiguous cases.
- **No persisted raw learner audio**; use in-memory measurement where authorized, non-content timestamps and independent observer annotations.

## 4. Proposed provider-neutral error and lifecycle interface

```ts
type SttStatus = "idle" | "starting" | "listening" | "recovering" | "unavailable" | "suspended" | "stopped";
type SttErrorCategory =
  | "permission-denied" | "unsupported" | "audio-capture" | "network"
  | "service-unavailable" | "no-speech" | "aborted" | "unknown";
type SttDiagnosticEvent = {
  sessionId: string;
  providerId: "chrome-web-speech";
  epoch: number;
  recognizerInstanceId: string;
  status: SttStatus;
  error?: SttErrorCategory;
  eventTimestampMs: number;
};
```

This is a **port sketch for executor design review**, not a backward-compatible implementation promise. Browser-dependent error strings must be normalized and independently mapped to native Chrome events. Terminal events have precedence and old `epoch` callbacks are invalid. Browser interim transcript must not be persisted without valid consent.

## 5. Execution / evidence contract for external runner

```yaml
minilab: ML-03
status: NOT_RUN
runner: EXTERNAL_ASSIGNED_BY_OWNER
base_sha: "<exact repo sha>"
head_sha: "<isolated spike sha>"
platform: "Windows 11 25H2 x64"
chrome_versions: ["<exact current Stable>", "<exact previous Stable>"]
audio_routes: ["USB headset+mic", "laptop speakers+mic"]
server_ram_mib: 3917
stt_provider: "browser-web-speech"
fallback_stt: NONE
agent_stack: "LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS"
retry_policy_version: "<candidate A/B/C + exact limits>"
test_cases: "ML03-01..18"
evidence: {l1: NOT_RUN, l2: NOT_RUN, l3: NOT_RUN}
```

Runner returns: Chrome native `onresult/onerror/onend` timelines and exact messages (redacted), ordered session/recognizer epochs, attempts denominator, actual audio-route/Chrome-build manifest, echo and interruption observer labels, success/fail/error breakdown, retry counts/intervals, CPU/memory and timeout tails, PR/diff SHA and negative-control logs. No service token or persisted raw audio in artifacts.

## 6. Acceptance of minilab research (NOT Gate T/V approval)

- **REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE:** event lifecycle and errors demonstrated with run manifest, 18-case coverage/dispositions, dedupe/stale protections, reproducible echo/true-interruption evidence where run, explicit quantitative limits; unresolved vendor constraints flagged honestly.
- **CHANGES_REQUESTED:** restart leaks, false ‘listening’ state, misclassified errors, retries after stop, dropped human interruption or echo acceptance.
- **BLOCKED_MISSING_EVIDENCE:** no actual two-route microphone/speaker proof, no pinned Chrome build, uncalibrated onset/stop observer or missing provider remote-processing/privacy disclosure.
- **REJECTED:** no final authority boundary, silent alternate STT, raw voice retention, synthetic microphone labelled L3, or fabricated success statistics.

**Owner-approved L3 thresholds are not automatically PASSed by a successful unit harness.** Formal Gate T remains awaiting method/QA approvals; Gate E remains separately unauthorized.

## 7. References

- MDN SpeechRecognition: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- MDN recognition errors: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognitionErrorEvent/error
- MDN speech event results: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognitionEvent/results
- [ML-01 ACK and barge-in contract](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md)
- [Owner Gate T v0.3 accepted values](../ACCEPTANCE-V2.REVIEW.md)
