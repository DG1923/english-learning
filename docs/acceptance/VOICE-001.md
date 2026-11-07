# VOICE-001 Acceptance Contract

**Status:** Gate T in progress; draft, not frozen or approved for Executor. Owner approved Spec/Gate A completion and transition to T on 2026-11-07. First verification target is G4 private pilot; G5 starts only after G4 PASS and separate owner approval.  
**Requirements source:** [Voice Speaking Coach production spec](../documents/voice-speaking-coach-production-spec-v2.md), v2.0.4-draft.  
**Test catalog:** [Voice Agent QA Pack](../scenarios-testing/voice-agent/voice-agent-qa-pack/README.md).  
**Owner-decision record:** [DECISIONS.md](../documents/DECISIONS.md).  
**Runtime decision:** fixed Qwen 2.5 0.5B via Ollama (ADR-005).  
**Approval:** individual product choices are recorded in `DECISIONS.md`; this acceptance contract is not approved. Gates 30/36/50 choices are recorded; Gate A is owner-approved complete, Gate T is not frozen, and physical acceptance has not run.

## Test policy

- Test real browser microphone → WebRTC → voice pipeline → STT/VAD → Ollama Qwen → Edge TTS → audible playback for physical acceptance. Record the STT mode and Edge TTS service timing. No injected transcript, fake media, HTTP-only success, or mocked LiveKit room counts as L3 evidence.
- L0–L2 tests can prove deterministic logic, UI/API integration, and failure injection only. Keep their results separate from real-device L3 and human-quality L4 review.
- Every run records run ID, catalog/spec revision, code SHA, model tag and digest/quantization, Ollama version, prompt version, STT/VAD/TTS/LiveKit versions, Windows build, full Chrome Stable version, STT language/provider/mode, device, route/ICE protocol, raw samples, and all failures/timeouts.
- Benchmark thresholds in the spec remain targets until their approval gate is complete. Never infer E2E latency from the Qwen runtime minilab.

## Acceptance scenarios

| Scenario | AC | Layer | Primary oracle |
|---|---|---|---|
| E2E-01 Mic to audible tutor response | AC-01, AC-17 | L3 mandatory; L1/L2 supporting | On Windows 11 x64 + Chrome Desktop Stable, learner explicitly selects level and duration before session start (no defaults); continuous mic audio reaches the voice pipeline; Chrome browser STT events (browser cloud processing allowed) are correlated with trace IDs; raw audio/video is never recorded or persisted; one turn uses configured Qwen/Ollama and Edge TTS; matching TTS is audible without Send; Edge service and raw first-audible timing are captured. |
| E2E-02 Full-duplex barge-in | AC-02, AC-07 | L3 mandatory; L1/L2 supporting | Mic remains live during TTS; real learner speech interrupts; audible output stops within the approved target; new turn is accepted; response epoch prevents stale audio. |
| E2E-03 Pause, backchannel, echo, uncertainty | AC-03, AC-04, AC-05, AC-06 | L3 mandatory; L1/L2 supporting | Pause/filler does not cut off intent; backchannel/echo/noise does not create a destructive turn; uncertain/empty STT requests clarification and invents no transcript or phoneme diagnosis. |
| E2E-04 Session lifecycle and recovery | AC-13, AC-15, AC-18 | L2 + L3; second tailnet device mandatory for AC-18 | Permission/network/service failure, including unavailable Chrome browser STT, is clearly surfaced; no transcript injection or unapproved STT fallback; manual pause suspends the conversation and countdown, and resume preserves exactly the remaining time; early end and confirmed disconnect terminate without an automatic report; confirmed disconnect does not restore the old session; a new session opens without API restart or stale 409. Disconnect debounce and pause UI event boundaries remain OPEN. |
| E2E-05 Fixed model and authorization | AC-14, AC-16 | L1/L2 integration and security; provider evidence required | Server acknowledges configured Qwen 2.5 0.5B/Ollama; unsupported model and legacy `model_select` are rejected without generation/provider change; unauthorized token/session actions fail and are audited. |
| E2E-06 Coaching First and learner-controlled level | AC-08, AC-09, AC-10, AC-11 | L4 human review on actual voice route; L2 policy checks support | Follow learner-selected level; topic is level-appropriate; apply selective post-turn correction; preserve meaning; offer retry or continue; handle incorrect retry, decline and silence without forcing repetition; provide a hint when asked. Negative controls: no manufactured correction, no auto-level change, no repeated retry pressure. Cases: CONV-01…10, LEVEL-01, COACH-01…06, COACH-12, COACH-14…15. |
| E2E-07 Accessible controls | AC-19 | L2 plus manual keyboard and screen-reader audit | Start, mute, stop/end, transcript and playback controls are operable and announced; findings are recorded per criterion. |
| E2E-08 Privacy and retention | AC-20 | Storage/config audit + L2 integration | No raw audio/video is ever recorded or persisted, even with consent. Notice discloses browser-hosted Chrome STT processing and third-party Edge TTS; any retained text follows separate approved consent/retention rules. Storage/deletion/access audit matches deployed behavior. |
| E2E-09 Overall score with missing dimensions | AC-22 | L2 deterministic report test; L4 scoring validation remains separate | With validated scores 70, 80 and 60 and three `N/A` dimensions, Overall is 70 and displays `3/6`; `N/A` dimensions are excluded. The `n=0 → N/A` behavior remains a draft pending owner approval; no fabricated score is created. Cases: SCORE-01…04. Comparisons use only eligible, comparable sessions (same topic, rubric and model/rubric versions); exclude unsupported scores; the first eligible and immediately previous eligible sessions are the only references; if either is not comparable, suppress that comparison rather than selecting a later substitute; zero reference yields score-point delta and relative percent N/A. Eligibility minimum and n=0 display remain OPEN. |
| E2E-10 Pronunciation evidence honesty | AC-12 | L2 policy checks + L4 human review using actual voice route | Without a validated acoustic assessor, model a target sound or ask for a repeat; never claim measured phoneme/pronunciation error from transcript alone. Unclear recognition triggers clarification, not grammar correction. Cases: COACH-08…09. |
| E2E-11 Timer expiry and visual handoff | AC-21 | L2 deterministic timer-state checks + L3 real session expiry | For expiry during learner speech, let the learner finish; the coach may give one short acknowledgment, asks no new question and starts no new coaching cycle, then shows a visual report only. Gate 11 behavior during tutor speech or active retry has no frozen oracle pending owner approval. Exact timer-start event, acknowledgment length, review duration and pause/disconnect boundaries remain OPEN. Case: TIME-01. |
| E2E-12 Coaching explanation language | AC-23 | L4 human review on actual voice route | Default explanation is English; use Vietnamese only after an explicit request; any corrected English sentence stays in English. Negative control: do not switch explanation language merely because the learner used Vietnamese unless they request support. Cases: COACH-07, COACH-13. |

## Coverage and pending decisions

### AC-to-scenario traceability

| AC | E2E scenario | QA catalog coverage | Layer / negative control |
|---|---|---|---|
| AC-01 | E2E-01 | ONBOARD-01, AUD-01, AUD-03, AUD-06 | L3 real mic/WebRTC; manual/injected transcript rejected |
| AC-02 | E2E-02 | AUD-02, INT-01…03, INT-08…09 | L3 real interruption; echo and stop-button negative controls |
| AC-03 | E2E-03 | ECHO-03, TURN-01…06 | L3 real audio; backchannel/pause controls |
| AC-04 | E2E-03 | ECHO-01…05 | L3 headset and speakerphone echo controls |
| AC-05 | E2E-03 | TURN-01…09 | L3 timing and uncertainty; deterministic ordering support only |
| AC-06 | E2E-03/E2E-04 | TURN-07, ECHO-04, FAIL-03 | L3 noise/uncertainty; no invented transcript or correction |
| AC-07 | E2E-02 | INT-04…07 | L1/L2 cancellation races plus L3 audible stop |
| AC-08 | E2E-06 | CONV-01…10, LEVEL-01 | L4 topic/level review; no auto-level change or fixed-script shortcut |
| AC-09 | E2E-06 | COACH-01…05, COACH-12 | L4 correction quality; no correction/meaning-reversal controls |
| AC-10 | E2E-06 | COACH-14…15 | L4 incorrect retry, decline and silence; no forced repetition |
| AC-11 | E2E-06 | COACH-06 | L4 hint request; learner retains turn |
| AC-12 | E2E-10 | COACH-08…09 | L4 no acoustic overclaim; uncertain-STT negative control |
| AC-13 | E2E-04 | SESS-01…10 | L2/L3 lifecycle, early end and reconnect controls |
| AC-14 | E2E-05 | MODEL-01…03 | L1/L2 fixed Qwen/Ollama; reject unsupported-model fallback |
| AC-15 | E2E-04 | FAIL-01…08 | L2/L3 permission, network and service failure recovery |
| AC-16 | E2E-05 | SEC-01…05 | L2 security; unauthorized/cross-session negative controls |
| AC-17 | E2E-01/E2E-02 | AUD-01…03, INT-01…09, ECHO-01…05, PERF-01…02 | L3 Windows 11 + Chrome Stable, headset and speakerphone; capture non-content timing only; no audio recording |
| AC-18 | E2E-04 | SESS-08, FAIL-06…07 | L3 second tailnet device and network recovery |
| AC-19 | E2E-07 | A11Y-01…04 | Manual keyboard/screen-reader checks |
| AC-20 | E2E-08 | SEC-06…09 | Storage/config review; no raw-audio persistence and third-party notice |
| AC-21 | E2E-11 | TIME-01 | L2 timer transitions + L3 expiry; duration and handoff thresholds OPEN |
| AC-22 | E2E-09 | SCORE-01…04 | L2 arithmetic, missing-evidence suppression, eligible/comparable references and zero-reference handling; scoring rubric, speaking-time eligibility minimum and `n=0` display remain pending |
| AC-23 | E2E-12 | COACH-07, COACH-13 | L4 English-default and explicit Vietnamese support |

- AC-to-scenario coverage is mapped below for all AC-01…23. These mappings and the new catalog cases are still a Gate T draft; verify each oracle, run layer, negative control and mock boundary before owner approval.
- E2E-02 and E2E-03 must retain separate positive and negative controls (intentional speech vs echo/backchannel; pause vs end of turn).
- Gate 50 selects Chrome Desktop Stable and permits browser-hosted cloud STT; the current physical test host is Windows 11 x64 build 26200; record exact OS/browser versions, recognition language and observed mode/provider in each run. Other browsers are outside initial acceptance scope. The linked `chrome.tts` extension API is not evidence for STT in this web app. Both headset/speakerphone echo cases remain required.
- Edge TTS is an online third-party synthesis path; the notice must disclose that text sent for synthesis leaves the app server. Exact service behavior, terms, chunk streaming, cancellation, retention, and latency remain to be validated at Gate R.
- Browser STT/VAD/turn-detector behavior, retention, and latency feasibility must be validated or explicitly scoped before corresponding real-device cases are frozen.
- Gate T stays `IN_PROGRESS / DRAFT` until the owner approves this scenario revision, mock/real boundary, target setup, and numeric thresholds. Executor is not authorized by this draft.
