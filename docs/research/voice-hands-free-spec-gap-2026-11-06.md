# Hands-free voice tutor — specification gap analysis — 2026-11-06

**Scope:** one-user, hands-free English tutor on `E:\idea\english-learning`. Browser Web Speech STT → LiveKit `lk.chat` text → local LLM (Qwen2.5-0.5B default / LFM2.5-350M option) → Pocket 7M TTS over LiveKit audio. Debian WSL server, Tailscale access.
**Method:** read `AGENTS.md`, `docs/voice-agent-skill-instructions.md`, handoff `docs/superpowers/plans/2026-11-06-voice-agent-completion-handoff.md`, spec `docs/superpowers/specs/2026-11-04-single-topic-web-voice-tutor-design.md`, prior MVP design `docs/superpowers/specs/2026-10-17-voice-agent-mvp-architecture-design.md`, research reports (2026-11-04/05 series), and current code (`VoicePage.tsx`, `webSpeech.ts`, `livekit_agent.py`, `voice_router.py`, `voice_application.py`, e2e). Checked LiveKit official docs and MDN/Chrome lifecycle docs via `webfetch` in this session (fallback per `reading-livekit-docs` skill: `lk docs` CLI / MCP not available here). No code, service, setting, or session was changed.
**Prior decisions respected (not re-litigated):** browser STT; one user server-first; Qwen/LFM choice; Pocket 7M; RAG deferred until single-topic web evaluation passes; visual redesign awaits user reference.

## 1. What is proven in current code (verify by reading, not by old reports)

1. **Text-only LiveKit path, no server audio STT.** `apps/backend/scripts/livekit_agent.py:146-150` constructs `AgentSession(stt=None, vad=None, llm=..., tts=...)` with `RoomOptions(audio_input=False)`. Browser mic audio is never published to LiveKit; learner text arrives via `lk.chat` (`VoicePage.tsx:199-200` `sendText(transcript,{topic:"lk.chat"})`) or WS fallback (`VoicePage.tsx:461-501`). This supersedes Zipformer/server-audio descriptions.
2. **Barge-in is currently disabled by design in the client.** `VoicePage.tsx:18-24,158-164` drops any final transcript while `agentSpeaking` is true or within `AGENT_SPEAK_GRACE_MS=300ms` (`shouldDropFinalTranscript` in `webSpeech.ts:18-24`). The visible label "You can interrupt" (`VoicePage.tsx:602-608`) therefore contradicts implemented behavior. Handoff § Review Focus already flags this.
3. **Application-level echo protection drops transcripts.** E2E `voice-livekit.e2e.ts:115-145` verifies that finals during `activeSpeakersChanged(agent)` and the 300ms tail are suppressed. No explicit application-level AEC or echo classifier was identified; browser and device processing are unverified. Tutor playback leaking into recognition could become a false learner turn after the grace window. No headphone/no-headphone evidence exists.
4. **Session lifecycle is split-brain with best-effort reconciliation.** API in-memory `active_session_id` guard (`voice_router.py:53-65`) returns 409 if set; `end_session` clears it (`voice_router.py:159-170`); WS `session_end` also clears (`voice_router.py:206-216`); browser `pagehide` + unmount sends `beaconEndVoiceSession` (`VoicePage.tsx:579-596`, `api.ts:153-155`); agent `on_session_end` POSTs `/voice/sessions/{room}/end` (`livekit_agent.py:59-67`). `voice-session-lifecycle-2026-11-05.md:43-60` records: lifecycle E2E 2/2 + backend 9/9 pass, but the stale-409 incident (older API process memory vs empty LiveKit rooms) proves the guard can orphan without API restart. Full browser close→reopen without restarting API/services remains unverified on the Tailscale route.
5. **Teacher prompt exists in two places with different wording.** Agent prompt (`livekit_agent.py:48-56`: London travel, 1–2 sentences, one correction, ask-to-repeat on nonsense, no AI self-description, no phoneme claims from text) vs application fallback prompt (`voice_application.py:141-157`: generic tutor vs London-specific branch when `model is not None`, history only appended when `model is not None`). No scripted 10-turn quality evaluation has passed; handoff P1 requires ≥8/10 relevant turns.
6. **Model switch is client-published, server-acked.** `VoicePage.tsx:267-285,637-647` publishes `{type:"model_select"}`; agent allow-lists two models (`livekit_agent.py:44-47`), replies `{type:"model_selected"}` (`livekit_agent.py:137-144`); UI shows confirmed vs switching (`VoicePage.tsx:654-663`). Only Qwen and LFM Q4_K_M are accepted; WS path rejects others (`voice_router.py:226-229`).
7. **STT wrapper is thin and honest about gaps.** `webSpeech.ts:64-148` sets `lang="en-US"`, `continuous=true`, `interimResults=true`, `maxAlternatives=1`, with `shouldDropFinal` gate, `onerror` (only `aborted`/`no-speech` tolerated, else disables recognition and surfaces `sttError`), `onend` auto-restart. Hard-coded `en-US` means Vietnamese-learner support (MVP C12/ML2b) is not implemented in this path. `isSpeechRecognitionSupported` excludes Firefox by UA (`webSpeech.ts:36-45`).

## 2. Historical / stale evidence — must NOT be cited as current

| Claim in older docs | Why stale | Current truth |
|---|---|---|
| Spec §17: "LiveKit detects turn endings, Zipformer transcribes, learner can interrupt at any point" (`2026-11-04-single-topic-web-voice-tutor-design.md:17`) | Predates browser-STT decision; code uses `stt=None,vad=None,audio_input=False` | No server VAD/endpointing; interruption drops turns |
| Spec §41: "Replace raw-room spike and browser Web Speech route with AgentSession worker" | That replacement happened but kept browser-STT text path, not audio pipeline | `livekit_agent.py:146-150` is text+TTS session, not STT-LLM-VAD pipeline |
| `voice-demo-e2e-2026-11-04.md:3-12`: continuous mic publication, AgentSession turn/interrupt, Zipformer INT8, fake-mic barge-in smoke | Describes different audio-input path; handoff P0 explicitly marks it superseded | Current E2E stubs `livekit-client` Room and never publishes mic audio; physical mic/speaker + second tailnet device untested |
| `voice-demo-e2e-2026-11-04.md:24-33`: 2.54s/3.06s send-to-complete-WAV latencies | WebSocket recorded-audio path, excludes 8.5s capture, measures full-file not first-audible | Not comparable to proposed p50 ≤1.0s / p95 ≤1.5s speech-end→first-audio target |
| Isolated LLM/TTS/STT CPU benchmarks (Qwen TTFT ~84–133ms, Pocket TTFA ~16–61ms, Zipformer RTF ~0.17) | Component medians on different configs, no full `STT→LLM→TTS→browser audio` chain | Handoff correctly forbids summing medians as E2E evidence |

## 3. Gaps ranked by priority (P0 = blocks hands-free claim)

### P0-1. Genuine barge-in does not exist; spec and UI over-claim it
- **LiveKit norm:** framework pauses agent speech on user-speech signal; text input interrupts and generates a reply; `session.interrupt()` / `allow_interruptions` control it; adaptive mode distinguishes backchannel vs true interruption; false-interruption resume exists. Sources: [Turns overview — Interruptions](https://docs.livekit.io/agents/logic/turns/), [AgentSession lifecycle/states](https://docs.livekit.io/agents/logic/sessions/).
- **Current gap:** with `stt=None,vad=None`, the only interruption signal would be `lk.chat` text, but the client suppresses exactly the finals that arrive while the tutor speaks. `on_user_turn_completed` only refreshes LLM model (`livekit_agent.py:116-117`); no `interrupt()` call path from text is wired. `activeSpeakersChanged` drives `agentSpeaking` from remote-speaker state, not from VAD confidence.
- **Echo/backchannel unknown:** no measurement of (a) tutor loudspeaker → browser recognizer leakage rate, (b) false learner turns from echo past 300ms, (c) backchannel ("uh-huh", "yeah") handling. LiveKit adaptive interruption needs audio/VAD; text path has no equivalent.
- **Needed:** failing E2E (tutor-speaking + new learner phrase → `sendText` → audio stops → next reply → recognition resumes), echo test (play tutor audio into mic, assert no learner turn), documented audio setup (headphones required?) if echo cannot be distinguished. Do not claim full-duplex without this.

### P0-2. End-of-turn is browser-heuristic, not LiveKit turn detection
- **LiveKit norm:** turn-detector model (default), VAD-only, STT-endpointing, realtime-LLM, or manual `commit_user_turn`; `endpointing min/max_delay`, `transcription_timeout`, `preemptive_generation`; text input path detailed at [Text and transcriptions](https://docs.livekit.io/agents/multimodality/text/). Sources: [Turns overview](https://docs.livekit.io/agents/logic/turns/), [Agent sessions — text input/turn handling](https://docs.livekit.io/agents/logic/sessions/).
- **Current gap:** end-of-turn = whatever Chrome's SpeechRecognition finalizes + client `continuous` restart loop. No `endpointing` tuning, no `user_transcription_timeout` equivalent (silence/noise handling is `no-speech` ignore + 15s `LIVEKIT_TURN_TIMEOUT_MS` fallback error "Coach did not respond"). Unclear/noisy input policy exists only as prompt text ("ask to repeat"), with no scored evidence it is followed; `handle_turn` sends any non-empty text to LLM.
- **Needed:** define expected finalization latency distribution on target browser; add `nomatch`/empty/noise → clarification test; log speech-end, transcript-ready, first-token, first-audio per turn (handoff P1 latency sheet).

### P0-3. Single-session guard can strand the learner (409 forever)
- **LiveKit norm:** room auto-closes after last non-agent participant leaves; unexpected agent disconnect redispatch ~15s; `close_on_disconnect` default closes session when linked participant leaves; `shutdown(drain)` / `aclose()` / shutdown callbacks for cleanup. Sources: [Server lifecycle](https://docs.livekit.io/agents/server/lifecycle/), [Job lifecycle — ending/cleanup](https://docs.livekit.io/agents/server/job/), [Sessions — clean-up options](https://docs.livekit.io/agents/logic/sessions/).
- **Current gap:** app-level `active_session_id` lives in API process memory only; reconciled only if browser beacon or agent `on_session_end` reaches the same process. Prior 409-with-empty-LiveKit-rooms incident required API restart. `VOICE_API_URL` defaults to `127.0.0.1:8000` (fails if agent and API are on different hosts). No lease/expiry; `visibilitychange→hidden` correctly does NOT end (per product scope), but frozen/discarded pages may never fire `pagehide`/beacon.
- **Browser lifecycle constraint:** `pagehide` + `sendBeacon` are best-effort, unordered, no response; `true` = queued, not delivered; 64 KiB limit; `unload`/`beforeunload` unreliable and bfcache-hostile; `visibilitychange→hidden` is last reliable signal on mobile but must not end per scope. Sources: [MDN `sendBeacon()`](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/sendBeacon), [Chrome Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api), [MDN `pagehide`](https://developer.mozilla.org/en-US/docs/Web/API/Window/pagehide_event), [MDN `visibilitychange`](https://developer.mozilla.org/en-US/docs/Web/API/Document/visibilitychange_event).
- **Needed:** backend failing test (abrupt disconnect → new start without restart); reconcile app registry with LiveKit participant/agent-close event or add server lease; make end idempotent across pagehide+explicit+agent callback overlap (already partially done); verify full close→reopen over Tailscale with services left running.

### P0-4. No warm E2E latency proof on the target route
- **Target (not achievement):** warm speech-end → first audible tutor audio p50 ≤1.0s / p95 ≤1.5s; cold load reported separately (handoff P0 + spec §46).
- **What exists:** isolated LLM TTFT/total medians (e.g., Qwen Q4 133/385ms WSL-Ollama; LFM Q4 84/350ms), Pocket TTFA 16–61ms, all CPU-only, no network/browser audio. Prior 2.5–3.7s figures are send-to-complete-WAV on deprecated WS path. Zero warm turns measured on Debian WSL + Tailscale browser route with mic→`lk.chat`→Ollama→Pocket→`trackSubscribed`→`<audio>.play()`.
- **Needed:** ≥20 warm turns/model on declared browser/device/network, columns: speech-end, transcript-ready, first token (if available), first audible audio, full completion; report p50/p95 + raw rows + env; state pass/fail vs target. Do not infer from component sums.

## 4. P1 gaps

### P1-1. Browser STT support, quality, and privacy are unverified on target
- **Platform facts:** `SpeechRecognition` has limited browser availability; support and recognition processing vary by browser and version. Some implementations send audio to a recognition service. On-device recognition is available only where the browser supports and configures it. Verify the actual target browser and version. Sources: [MDN SpeechRecognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition), [MDN Using the Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API).
- **Current gap:** no 10-phrase real-mic sample, no browser/version/network-requirement record, no unsupported/denied/error/silence/restart matrix; `lang` fixed `en-US`; recognition requires network is undisclosed to user; privacy policy for voice sent to Google/server third parties (flagged in 2026-10-17 MVP §10) still missing.
- **Needed:** handoff P1 checklist + transcript attachment; visible listening/muted/error must mirror actual recognizer state; document Chrome/Edge-only + network dependency; add privacy notice before mic grant.

### P1-2. Tutor quality unscripted and unscored
- 10 scripted turns (greeting, on-topic answer, one grammar error, topic drift, unclear speech, pronunciation question) not run; ≥8/10 relevant + zero invented acoustic diagnoses required. Risks observed in prior one-shot benchmarks: Qwen gave wrong/repetitive ship/sheep explanation; LFM drifted London→regions, role-swapped clerk/customer, duplicated questions — but those were short-prompt CPU tests, not tutor-quality verdicts. `voice_application.py:132-201` history/context/TTS wiring differs from agent path, so WS-path quality does not transfer.
- Pronunciation: transcript→G2P/IPA describes target spelling, never proves the sound spoken; transcript can be right while pronunciation is wrong. Current prompt correctly forbids text-only phoneme claims; any future diagnosis needs recorded audio + minimal-pair set + false-positive/negative rates before learner-facing grading (handoff P2; `llm-rag-tutor-cpu-2026-11-04.md:51-61` proposal: audio→posterior/alignment/GOP→evidence→retrieval→LLM phrasing).

### P1-3. Error recovery states incomplete
- Covered: unsupported browser message, `sttError` display, 15s turn timeout, send-failure retry, LiveKit join-failure message.
- Missing: recognizer `network`/`not-allowed`/`service-not-allowed`/`language-not-supported` copy + recovery buttons; mid-turn model-switch guard is UI-disabled but server `model_select` mid-turn behavior untested; TTS fetch failure inside `_PocketChunkedStream._run` raises (no fallback audio/text); `el.play()` autoplay rejection shows generic error; no offline/UDP-blocked diagnosis (see §5).

### P1-4. Accessibility — voice-only flow excludes users
- No captions/transcript alternative styling beyond raw turns; `aria-live polite` only on status; timer-free auto-advance may violate timing-adjustable needs; mic control is `min-h-11` but no keyboard shortcut documented, no reduced-motion consideration for audio-wave UI, no visible focus for `<audio>` fallback. If claiming WCAG 2.2 AA, need: per-turn text equivalent, pause/stop/hide for auto-audio, name-role-value on mic/model/end, error identification + suggestions, and no keyboard trap. (WCAG is a new citation for this repo — verify against release target before promising conformance.)
- Needed: keyboard-operable start/mute/end/model-select, screen-reader announcements for listening/thinking/speaking/error, text transcript always available even if audio fails.

### P1-5. Security — token mint and media exposure
- `fetchLivekitToken` POSTs `{user_id, room: sessionId}` with no auth (`api.ts:56-75`); any holder can join; room name = session UUID (unpredictable but bearer). Funnel serves page+signaling publicly; LiveKit ICE TCP 7881 is tailnet-only per demo report — consistent with [LiveKit ports/firewall](https://docs.livekit.io/transport/self-hosting/ports-firewall/) (API 7880 behind LB, ICE/TCP 7881, UDP 50000-60000 or mux 7882, TURN 3478/5349). No audit that public Funnel cannot reach media ports; no token TTL/audience check documented.
- Per-turn audio upload (`webSpeech.ts:214-230`, `voice_router.py:82-141`) enforces 5 MiB cap + UUID check, but retention/deletion job for `sessions/{id}/{turn}.webm` (MVP C1″ 7–30 days) is not evidenced in current router.
- Needed: authN/Z on session+token endpoints (or documented single-user exception + expiry), token TTL/scope review, retention cron + privacy notice, TURN/TLS decision if UDP blocked on user network.

## 5. WSL / Tailscale deployment unknowns

- Proven: Debian WSL worker re-registers after restart; 2 synthetic Tailscale create/end cycles returned 200 after API restart; `Test-NetConnection 100.105.19.50:7881` passed on host; Funnel URL serves page/signaling.
- Unknown: advertised SFU address vs tailnet client route for a second device; UDP 50000-60000 vs TCP 7881 fallback behavior on target network (LiveKit uses TCP 7881 when UDP fails — verify which path the learner actually takes); Ollama (`127.0.0.1:11435`), API (`127.0.0.1:8000`), Pocket (`18765`), speech bridge (`18766`) all loopback — cross-host `VOICE_API_URL` and Tailscale Serve TCP proxy mapping must be documented; concurrent LLM+TTS CPU/RAM under one 2–4 GiB WSL allocation with LiveKit resident is unmeasured (prior `docker stats` 1.41 GiB snapshot was LLM-only idle).
- Needed: deployment diagram (ports, proxies, which process binds where), cold-start order (Vite, API, agent, Pocket, Ollama, LiveKit), `wsl -d Debian` resource flags at time of each measurement, and a second-device run before any latency/quality claim.

## 6. Acceptance scenarios (hands-free = all must pass on target browser over Tailscale)

1. Start → grant mic once → speak naturally → reply audible without Send; 5 consecutive turns stay on London travel with one follow-up question each.
2. While tutor speaks, start a new phrase → tutor audio stops, new phrase becomes the learner turn, next reply arrives, recognition resumes (P0-1).
3. Tutor loudspeaker at normal volume with no headphones → no ghost learner turn; state the supported audio setup otherwise (P0-1).
4. Noisy/unclear utterance → tutor asks to repeat, invents no correction or phoneme diagnosis (P1-2).
5. Browser without Web Speech / denied permission / recognizer error → recoverable message, never stuck "listening" (P1-1/P1-3).
6. Close tab/navigate away → session ends; switch tab/minimize → session survives; reopen → new session starts without API/agent restart (P0-3).
7. Model switch Qwen↔LFM between turns applies next turn with server ack; mid-turn switch blocked with explanation.
8. Warm 20-turn latency sheet meets or explicitly misses p50 ≤1.0s / p95 ≤1.5s speech-end→first-audio (P0-4).
9. Keyboard + screen-reader pass: all controls reachable, status announced, transcript readable without audio (P1-4).
10. Token/media audit + retention notice present; no secret in repo; second tailnet device completes 1–7 (P1-5/§5).

## 7. Decisions and open questions

1. **Audio setup for echo:** require headphones, or fund AEC/noise-cancellation work? (LiveKit BVC/noise-cancellation applies to audio-input pipeline which is currently disabled.)
2. **Interruption semantics:** should any speech-start cut the tutor, or only final transcripts? How to treat backchannels?
3. **STT fallback:** if Chrome network STT fails or user is on Firefox/Safari, is "unsupported" acceptable, or should Whisper WASM/server STT return (rejected earlier for cost/complexity)?
4. **Session scope:** keep in-memory single-session guard (with lease fix) or move to DB/room-observed registry for multi-process safety?
5. **Topic + latency targets:** confirm "Travel in London" and p50 ≤1.0s / p95 ≤1.5s as acceptance thresholds.
6. **Pronunciation evidence:** browser-recorded audio acceptable, or separate acoustic assessment service allowed (which reintroduces server audio path)?
7. **Privacy/retention:** per-turn audio retention days, deletion job owner, and user-facing voice-processing disclosure text.
8. **UI reference:** user to supply replacement Voice page visual; until then shadcn tokens only.

## 8. Verification and disclosure

- Created file only: `docs/research/voice-hands-free-spec-gap-2026-11-06.md` (this file). No existing file modified; no service/setting/session changed.
- Verify: `git status --porcelain -- docs/research/voice-hands-free-spec-gap-2026-11-06.md` shows single untracked file; cross-check `VoicePage.tsx`, `webSpeech.ts`, `livekit_agent.py`, `voice_router.py`, `voice_application.py` line refs above against working tree before executing handoff P0.
- Primary-source fetch status (2026-11-06): LiveKit sessions/turns/text/job/lifecycle + ports pages fetched OK; MDN SpeechRecognition / Using Web Speech API / sendBeacon fetched OK; Chrome Page Lifecycle fetched OK (via developer.chrome.com canonical). `lk docs` CLI and LiveKit MCP were unavailable in this worker; per `reading-livekit-docs`, web-fetch fallback was used — treat SDK-version-sensitive claims as docs-current, not installed-version-verified.
- No latency, quality, or success claim in this report beyond what the cited code/tests/measured reports evidence. All P0/P1 measurements are listed as unknowns until run on Debian WSL + target browser over Tailscale.

## 9. References (direct URLs)

- Handoff: `docs/superpowers/plans/2026-11-06-voice-agent-completion-handoff.md`
- Current spec (needs reconciliation): `docs/superpowers/specs/2026-11-04-single-topic-web-voice-tutor-design.md`
- MVP architecture (historical constraints): `docs/superpowers/specs/2026-10-17-voice-agent-mvp-architecture-design.md`
- Session lifecycle: `docs/research/voice-session-lifecycle-2026-11-05.md`
- Prior E2E (stale path, see §2): `docs/research/voice-demo-e2e-2026-11-04.md`
- Benchmarks: `docs/research/voice-model-benchmark-wsl-2026-11-04.md`, `docs/research/voice-model-benchmark-2026-11-04.md`, `docs/research/voice-llm-benchmark-handoff-2026-11-04.md`, `docs/research/llm-rag-tutor-cpu-2026-11-04.md`, `docs/research/stt-cpu-2026-11-04.md`, `docs/research/light-tts-cpu-2026-11-04.md`, `docs/research/cosyvoice-cpu-2026-11-04.md`
- LiveKit: [Agent sessions](https://docs.livekit.io/agents/logic/sessions/), [Turns overview](https://docs.livekit.io/agents/logic/turns/), [Text and transcriptions](https://docs.livekit.io/agents/multimodality/text/), [Job lifecycle](https://docs.livekit.io/agents/server/job/), [Server lifecycle](https://docs.livekit.io/agents/server/lifecycle/), [Ports and firewall](https://docs.livekit.io/transport/self-hosting/ports-firewall/)
- Web platform: [MDN Using the Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API), [MDN SpeechRecognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition), [MDN sendBeacon](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/sendBeacon), [Chrome Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api), [MDN pagehide](https://developer.mozilla.org/en-US/docs/Web/API/Window/pagehide_event), [MDN visibilitychange](https://developer.mozilla.org/en-US/docs/Web/API/Document/visibilitychange_event)
- Skill instructions: `docs/voice-agent-skill-instructions.md`
