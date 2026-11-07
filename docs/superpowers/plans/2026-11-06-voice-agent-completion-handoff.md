# Voice Agent Completion Handoff

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this handoff task by task. Keep the repository's WIP = 1 rule.

**Goal:** Finish and verify the one-user, hands-free English voice tutor on the Debian WSL server before adding RAG or expanding capacity.

**Architecture:** The browser uses Web Speech recognition and sends recognized text through LiveKit `lk.chat`; the Debian WSL LiveKit agent uses the selected local Ollama model and Pocket 7M TTS. The web client and media path are exercised through the existing Tailscale setup. This is the current code path, not the older Zipformer audio path described in earlier reports.

**Tech Stack:** React/Vite, browser Web Speech API, LiveKit Agents/JS, FastAPI, Ollama (`qwen2.5:0.5b` default and LFM2.5-350M Q4_K_M option), Pocket 7M TTS, Debian WSL.

**Spec:** `docs/superpowers/specs/2026-11-04-single-topic-web-voice-tutor-design.md` (reconciled 2026-11-06; review draft, no product code changed — user review only, do not pause for design approval per task).

**Status taxonomy for this handoff:** Implemented = code exists (refs below); Proven = measured/passed; Unverified = no target-route evidence yet; Deficient = blocks hands-free claim; Proposed target = acceptance threshold, not achievement. The spec now carries the full taxonomy, state machine, turn-taking/echo analysis, error-recovery table, deployment unknowns, measurement protocol, and acceptance cases; this handoff keeps only execution deltas. Do not cite superseded Zipformer/server-audio reports as current evidence (history preserved in spec §Further Notes).

## Global Constraints

- Validate on Debian WSL and the actual target browser over Tailscale; host-only timing is not acceptance evidence.
- Keep the scope to one learner and the existing Travel in London lesson until that web lesson is reviewed.
- Keep browser STT and the Qwen/LFM model switch unless a measured blocker requires a separate decision.
- Do not add RAG or server embeddings before the single-topic web evaluation passes.
- Do not claim pronunciation errors from transcript text alone.
- Keep the existing project color tokens; defer the full Voice page redesign until the user supplies the replacement UI reference.

## Current State and Evidence

- The current web implementation uses browser `SpeechRecognition`; `VoicePage` sends final transcripts over LiveKit `lk.chat` or the text WebSocket fallback. LiveKit `AgentSession` is configured with `audio_input=False` in `apps/backend/scripts/livekit_agent.py`.
- The agent is configured with a fixed Travel in London instruction, Qwen2.5-0.5B default, an LFM2.5-350M option, and Pocket TTS. Model-switch plumbing exists; tutor quality has not passed a scripted evaluation.
- `VoicePage` drops final transcripts while the tutor is speaking and during a short grace period. Thus current UI text saying the learner can interrupt is not supported by this implementation. The previous LiveKit fake-microphone barge-in report describes a different audio-input path and must not be treated as current evidence.
- The browser STT path has not been accepted with the user's physical microphone/speaker on the target device. Browser support, transcript quality, and recognition error recovery remain unverified there.
- Pronunciation coaching is limited to explaining/modeling target sounds. Acoustic pronunciation diagnosis is not implemented on the current text-only input path.
- Session cleanup is best effort via browser page lifecycle and the agent end callback. The API's active-session guard remains in process memory. A fresh create/end cycle through the Tailscale API returned 200 on 2026-11-05, but the user has reported the active-session error more than once; the full browser close/reopen path still needs verification without restarting the API.
- Earlier docs are stale where they describe Zipformer transcription, continuous mic publication, or verified barge-in. In particular, reconcile `docs/research/voice-demo-e2e-2026-11-04.md` and the spec before using them as current evidence.
- State machine (browser): `idle → starting → ready ⇄ (listening | turnPending | agentSpeaking) → ending → ended | error`; `turnBusy = turnPending || agentSpeaking` gates the model `<select>` (`VoicePage.tsx:600-601,636`). Agent norm (verified 2026-11-06 via webfetch fallback per `reading-livekit-docs`): `initializing → listening → thinking → speaking → listening`, interrupt returns to `listening` ([Agent sessions](https://docs.livekit.io/agents/logic/sessions/), [Turns overview](https://docs.livekit.io/agents/logic/turns/)); with `stt=None, vad=None` the `user_state_changed`/`transcription_timeout` paths do not fire. Text-input norm: agent monitors `lk.chat` and by default interrupts current speech to reply; custom handling via `session.interrupt()` + `generate_reply(user_input=…)` ([Text and transcriptions](https://docs.livekit.io/agents/multimodality/text/)) — not wired here because the client drops the text first. Browser lifecycle: `pagehide`+`sendBeacon` best-effort (queued-not-delivered, ≤64 KiB); `visibilitychange→hidden` must not end (tab switch keeps session; `voice-lifecycle.e2e.ts:31-44`); LiveKit server norm: room auto-closes after last non-agent participant leaves, agent crash redispatch ~15 s ([Server lifecycle](https://docs.livekit.io/agents/server/lifecycle/)).

## Review Focus

- Learner speech that starts while Pocket TTS is playing must interrupt the tutor rather than being discarded or transcribed as tutor echo.
- A browser without Web Speech support, or one that loses recognition permission/network, must show a recoverable state and must not claim to be listening.
- Closing/navigating away and reopening through Tailscale must not leave the API's single-session guard stuck.
- A noisy or unclear transcript must lead to a clarification request, not an invented correction or pronunciation diagnosis.
- Warm end-to-end latency must include recognition, model generation, first audible audio, and network path; isolated model timings are insufficient.

---

## P0 — Make the current implementation and its spec agree

**Files:**
- Modify: `docs/superpowers/specs/2026-11-04-single-topic-web-voice-tutor-design.md`
- Modify: `docs/research/voice-demo-e2e-2026-11-04.md`
- Reference: `apps/web/src/features/voice/VoicePage.tsx`
- Reference: `apps/backend/scripts/livekit_agent.py`

- [ ] Record the current browser-STT → `lk.chat` → local LLM → Pocket TTS path and mark Zipformer/server audio STT as superseded for this demo.
- [ ] Separate verified mocked/local checks from unverified physical-device and Tailscale browser acceptance.
- [ ] Keep the declared one-topic, one-user scope and the existing proposed warm latency target: speech-end to first audible audio p50 ≤ 1.0 s and p95 ≤ 1.5 s. Mark these as targets, not achieved results.
- [ ] Review the changed spec and reports for any remaining claims that contradict the current code.

**Verification:** Compare the docs against `VoicePage.tsx` and `livekit_agent.py`; there should be no claim that current production code publishes microphone audio to LiveKit or uses Zipformer.

## P0 — Restore real barge-in for browser STT

**Files:**
- Modify: `apps/web/src/features/voice/VoicePage.tsx`
- Reference: `apps/web/src/lib/speech/webSpeech.ts`
- Test: `apps/web/e2e/voice-livekit.e2e.ts`

- [ ] Add a failing E2E case where the tutor is speaking and the learner begins a new phrase.
- [ ] Make the recognized learner phrase reach the LiveKit text input while tutor audio is active so AgentSession can interrupt its current reply. Do not drop all finals merely because `agentSpeaking` is true.
- [ ] Preserve echo protection; test that tutor playback does not create a learner turn. If the browser recognizer cannot distinguish echo reliably, document the supported audio setup and surface the limitation rather than claiming full-duplex behavior.
- [ ] Verify that interruption stops current audio, processes the learner phrase, produces the next tutor reply, and resumes recognition.

**Verification:** `corepack pnpm --filter web exec playwright test e2e/voice-livekit.e2e.ts`; then repeat with a real microphone and speaker in the target browser.

## P0 — Prevent orphaned active sessions
**Files:**
- Modify: `apps/backend/src/english_learning_api/api/routers/v1/voice_router.py`
- Modify if needed: `apps/backend/src/english_learning_api/api/app.py`
- Reference: `apps/backend/scripts/livekit_agent.py`
- Test: `apps/backend/tests/test_voice_http.py`
- Test: `apps/web/e2e/voice-lifecycle.e2e.ts`

- [ ] Add a failing backend/lifecycle case for an abrupt client or agent disconnect followed by a new session start.
- [ ] Reconcile the in-memory active-session slot with the LiveKit session lifecycle so a lost browser beacon or missed callback does not require an API restart to recover.
- [ ] Keep end operations idempotent when pagehide, explicit end, and agent shutdown overlap.
- [ ] Do not end a session merely because a page becomes hidden; switching browser tabs must keep the session alive.
- [ ] Verify the full browser start → close/navigate → reopen cycle through the Tailscale URL, with API and agent left running throughout.

**Verification:** Backend voice HTTP tests and lifecycle E2E pass; start a new session after normal end and after the tested abrupt-disconnect path without restarting WSL services.

## P1 — Validate browser STT and recoverable listening states

**Files:**
- Modify: `apps/web/src/lib/speech/webSpeech.ts`
- Modify: `apps/web/src/features/voice/VoicePage.tsx`
- Test: `apps/web/src/features/voice/VoicePage.test.tsx`
- Test: `apps/web/e2e/voice-livekit.e2e.ts`

- [ ] Run at least 10 known phrases through the target browser's real microphone; save expected text, actual transcript, and whether the tutor response remained on-topic.
- [ ] Cover unsupported browser, denied permission, recognizer error, silence, and recognizer restart after the tutor reply.
- [ ] Make visible listening/muted/error state match the actual recognition state.
- [ ] Record browser name/version and whether recognition requires network access; do not promise local-only recognition.

**Verification:** Unit/E2E checks cover each recovery state; manual transcript sample is attached to the voice demo report.

## P1 — Improve and score tutor conversation quality

**Files:**
- Modify: `apps/backend/scripts/livekit_agent.py`
- Add/modify: `docs/research/voice-demo-e2e-2026-11-04.md`
- Test: focused prompt/agent tests if the prompt is extracted into a testable unit.

- [ ] Keep the teacher role and Travel in London topic for this milestone; ask one relevant follow-up at a time.
- [ ] Create 10 scripted turns covering a natural greeting, relevant answers, one clear grammar error, topic drift, unclear speech, and a pronunciation question.
- [ ] Score meaning preservation, correction accuracy, natural spoken English, topic adherence, and clarification behavior for Qwen and LFM separately.
- [ ] Tune the instruction using failures from those samples; avoid a fixed correction template on every turn and do not respond with generic AI self-description.
- [ ] Do not report phoneme-level errors from browser transcript text.

**Verification:** Record all 10 prompts/replies and model choice; require at least 8/10 turns to be relevant and natural, all explicit corrections to preserve intended meaning, and zero invented acoustic diagnoses before calling the demo tutor-quality ready.

## P1 — Measure real end-to-end latency on the target path

**Files:**
- Modify: `docs/research/voice-demo-e2e-2026-11-04.md`
- Reference: `apps/web/src/features/voice/VoicePage.tsx`
- Reference: `apps/backend/scripts/livekit_agent.py`

- [ ] On Debian WSL and the actual Tailscale browser route, collect at least 20 warm turns per selected model.
- [ ] Record speech-end, transcript-ready, first model token when available, first audible tutor audio, and full turn completion.
- [ ] Report cold model startup separately from warm p50/p95. Do not infer first-audio latency from component benchmarks or complete-audio response time.
- [ ] Compare results to the proposed p50 ≤ 1.0 s / p95 ≤ 1.5 s target and state whether the current implementation meets it.

**Verification:** Report contains environment, browser/device, network route, model, sample count, p50/p95, and raw per-turn measurements.

## P2 — Add actual pronunciation diagnosis only with audio evidence

**Current state:** Not supported by the current browser-text → `lk.chat` path. This is separate from teaching a target sound or giving a model pronunciation.

- [ ] First decide whether the browser should provide recorded audio evidence or whether a separate acoustic assessment service is allowed. Do not silently reintroduce the removed server STT model as a pronunciation assessor.
- [ ] Define an evaluation set with known learner sound contrasts and native/reference audio.
- [ ] Only show a detected pronunciation error when the audio assessment supports that specific claim; otherwise give target pronunciation guidance without grading the learner.

**Verification:** The report includes false-positive and false-negative results on the fixed audio set before enabling learner-facing diagnosis.

## Deferred / blocked by user input

- **Voice page visual redesign:** Wait for the replacement UI/reference the user said they will send. Then apply it using the project's existing shadcn color tokens and preserve the controls/states above. Do not treat the current token cleanup as approval of the overall UI.
- **RAG and embeddings:** Start only after the one-topic web tutor passes conversation-quality and latency review.
- **Multi-user capacity:** Out of this demo handoff; current acceptance is one concurrent learner.

## Acceptance cases (concrete; hands-free = all pass on target browser over Tailscale)

1. Start → grant mic once → speak naturally → reply audible without Send; 5 consecutive turns stay on London travel with one follow-up each.
2. While tutor speaks, start a new phrase → tutor audio stops, new phrase becomes the learner turn, next reply arrives, recognition resumes (currently fails by design — P0 barge-in).
3. Tutor loudspeaker at normal volume, no headphones → no ghost learner turn; otherwise document the supported audio setup.
4. Noisy/unclear utterance → tutor asks to repeat; invents no correction or phoneme diagnosis.
5. No Web Speech / denied permission / recognizer error → recoverable message, never stuck "listening".
6. Close tab/navigate away → session ends (beacon); switch tab/minimize → session survives; reopen → new session starts without API/agent restart.
7. Model switch Qwen↔LFM between turns applies next turn with server ack (`model_selected`); mid-turn switch blocked with explanation. Only the two allow-listed models accepted (`livekit_agent.py:44-47`, `voice_router.py:226-229`).
8. Warm 20-turn latency sheet per model meets or explicitly misses p50 ≤1.0 s / p95 ≤1.5 s speech-end→first-audio.
9. Keyboard + screen-reader pass: controls reachable, status announced, transcript readable without audio.
10. Token/media audit + retention notice present; no secret in repo; second tailnet device completes 1–7.

## E2E measurement protocol (no results yet — do not claim)

Per model, ≥20 warm turns on Debian WSL + declared browser/device/network over Tailscale. Columns: speech-end, transcript-ready, first token (if available), first audible audio, full completion. Report p50/p95 + raw rows + env (browser/version, WSL resources, commit, model runtime); state pass/fail vs target. Cold load reported separately. `agent-evaluation` contract: freeze case set + revision, baseline/candidate identities, repeat budget, decision criteria; retain every attempt (run ID, outcome, reason, latency); critical failures separate from mean score; unresolved harness fault ⇒ inconclusive. 10/10 ≈ Wilson 95% `[0.72, 1]` — report intervals.

## Priorities and open design decisions

P0: (1) real barge-in or corrected claim + "You can interrupt" label (`VoicePage.tsx:602-608`); (2) end-of-turn contract + `nomatch`/empty/noise test (Chrome-finalization heuristic today); (3) session-guard lease or LiveKit-reconciled registry + abrupt-disconnect test; (4) warm E2E latency proof. P1: 10-phrase STT sample + privacy notice (network dependency, Google/server disclosure); 10-turn tutor scoring (≥8/10, zero invented acoustic diagnoses); error-recovery matrix; a11y pass; token/media audit (no-auth `fetchLivekitToken`, bearer room UUID, TTL/scope, Funnel-vs-media reachability, 5 MiB audio cap, retention job missing). P2: pronunciation diagnosis only with recorded-audio evidence + minimal-pair set + FP/FN rates.
Open decisions for user: (1) headphones required vs AEC/BVC work (BVC needs audio-input pipeline, currently `audio_input=False`); (2) interruption semantics (speech-start vs final-only; backchannel); (3) STT fallback ("unsupported" vs Whisper-WASM/server STT); (4) registry (in-memory+lease vs DB/room-observed); (5) confirm topic + latency targets; (6) pronunciation evidence source; (7) retention days + deletion owner + disclosure text; (8) UI reference awaited — shadcn tokens only until then.

## Evidence, verification limits, and code-review notes

- `code-review-expert` (applied 2026-11-06, review-only, no code changed): P0 — stale-409 guard strands learner (in-memory `active_session_id` without lease/reconciliation); P0 — UI "You can interrupt" contradicts drop gate; P1 — unauthenticated token mint + bearer room names, TTL/scope unreviewed; P1 — `_PocketChunkedStream._run` raises with no TTS fallback; P2 — dual prompts (`livekit_agent.py:48-56` vs `voice_application.py:141-157`) can drift; history only appended on WS `model is not None` path. Residual risks not covered: full close→reopen over Tailscale, echo leakage measurement, second-device media route.
- LiveKit facts above verified 2026-11-06 via webfetch fallback (`reading-livekit-docs`: `lk` CLI/MCP unavailable in this worker — treat SDK-version-sensitive claims as docs-current, not installed-version-verified). Web-platform facts (sendBeacon limits, pagehide/visibilitychange, SpeechRecognition variance) reuse the 2026-11-06 fetches in `docs/research/voice-hands-free-spec-gap-2026-11-06.md:§8-9`.
- Verification for this docs-only task: `git status --porcelain -- <two files>` shows in-place modifications only; `git diff --stat -- <two files>`; line anchors above cross-checked against working tree before handoff P0 execution. No services run, no sessions touched, no commit made.

## Completion Gate

- [ ] Current docs match the running browser-STT implementation.
- [ ] A learner can speak hands-free, interrupt tutor playback, and receive a relevant reply in the target browser.
- [ ] Unclear/incorrect transcripts are handled safely and the tutor passes the 10-turn quality set on the chosen model.
- [ ] Normal and abrupt session endings both allow the next session without restarting API/agent services.
- [ ] Physical-device/Tailscale E2E and 20-turn warm-latency results are recorded on Debian WSL.
- [ ] Pronunciation diagnosis remains explicitly unsupported until its audio-evidence evaluation passes.
