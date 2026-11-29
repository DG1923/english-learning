# Voice agent E2E scenarios

Status: test plan only. These scenarios describe real user-visible paths; current Playwright stubs do not satisfy them. Passing a mocked browser test must never be reported as audio-pipeline acceptance.

## E2E-01 — real microphone turn to audible tutor response

**Setup:** Run the web app, backend, LiveKit, streaming STT/VAD, Ollama serving only Qwen 2.5 0.5B, and TTS. Browser uses a real or explicitly virtual audio input with a recorded English fixture. Capture audio and distributed traces.

**Steps:** Start a topic session; grant mic permission; speak the fixture; wait without clicking Send.

**Pass:** Browser publishes a continuous WebRTC mic track; server receives audio; partial/final STT events carry confidence and timestamps; one turn reaches the configured Qwen model through Ollama; tutor audio is streamed and becomes audible; caption matches that response; trace links session, turn, model and response IDs. No Web Speech API result, injected transcript, mocked LiveKit room, or HTTP-only success may satisfy this case.

## E2E-02 — full duplex barge-in and stale audio cancellation

**Steps:** Let tutor speak a response long enough to span multiple TTS chunks; speak an interrupt question while audio plays; interrupt during both TTS playback and model generation in separate runs.

**Pass:** Mic capture continues during tutor playback; intentional speech stops audible playback within the measured target; one new user turn is accepted; response epoch advances; no cancelled chunk or transcript is replayed or attached to the new turn. Record speech-start and audible-stop timestamps.

## E2E-03 — pause, backchannel, echo and uncertain STT

Run separate fixtures for 0.5s/1s/2s pauses, fillers/stutters, “mm-hmm/yeah”, tutor audio leakage into the mic, background noise/cough, empty and low-confidence STT.

**Pass:** Pauses do not cause premature cutoff; backchannels and echo do not create destructive turns; low-confidence or empty recognition asks for clarification; no transcript or phoneme error is invented. Report headphones and speakerphone separately.

## E2E-04 — recovery and lifecycle

During an active conversation, separately disconnect network, close the tab, deny microphone permission, and restart the agent/backend component.

**Pass:** UI reports the actual degraded state and offers retry; reconnect does not duplicate turns/audio; close/disconnect releases the session lease; a new session starts without API restart or stale 409.

## E2E-05 — single-model enforcement and authorization

Request the configured Qwen model and then request an unsupported model through each public selection path; attempt a token/session operation without authorization.

**Pass:** Server confirms Qwen 2.5 0.5B served by Ollama; unsupported model is rejected with an explicit response and cannot reach another provider; unauthorized operations are rejected and audited. No UI-only model selection is sufficient evidence.

## E2E-06 — conversation and coaching quality

Run the frozen travel-topic script for at least 15 minutes and 20 meaningful learner turns; include grammar errors, a request to repeat/slower/rephrase, a hint request, and a pronunciation question without an acoustic assessor.

**Pass:** Tutor follows meaning and topic branches, offers selective accurate corrections, honors explicit requests, provides a hint that returns the turn to the learner, and never claims an ungrounded acoustic diagnosis. Score against labeled cases and preserve raw rows, prompt/model/runtime versions and reviewer.

## Current bypasses and implementation tasks

- `voice-livekit.e2e.ts` replaces the LiveKit room, WebSocket, SpeechRecognition and media playback, then injects transcript events. This tests UI coordination only, not microphone-to-agent audio.
- `voice-lifecycle.e2e.ts` stubs the API and microphone and returns 503 for LiveKit; it verifies client cleanup fallback only.
- `voice-model.e2e.ts` injects a fake recorded audio blob; mocked browser coverage cannot establish single-model enforcement or real provider routing.
- Agent uses `stt=None`, `vad=None`, and `audio_input=False`; browser Web Speech turns speech into text, and Pocket TTS advertises `streaming=False`. Therefore E2E-01/02 cannot pass against the current architecture.

Breakdown before claiming end-to-end completion: (1) replace text-only input with published mic track and server audio IO; (2) integrate and trace real streaming STT/VAD; (3) route only Qwen through Ollama and reject other model IDs; (4) implement interruptible streamed TTS with response epochs; (5) add real audio fixture/device harness; (6) run E2E-01…06 and attach raw evidence. Each step needs its own failing test first and a review before completion.
