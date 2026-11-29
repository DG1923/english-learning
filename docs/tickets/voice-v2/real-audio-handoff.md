# Handoff — real-audio Slice 1 complete (historical snapshot; acceptance blocked at L3)

> Historical runtime note: this snapshot records the earlier llama.cpp decision and observed environment as of 2026-11-07. The current owner decision is Qwen 2.5 0.5B via Ollama; use the current production spec, ADR-005, and `agent-sdlc-handoff.md` for active work. The environment observations below are not rewritten as if Ollama had been tested on the L3 path.

Date: 2026-11-07 · Branch: `feature/livekit-web-integration` · No commit (reviewable diff only)
Skills used: brainstorming, tdd, testing-livekit-agents, reading-livekit-docs,
code-review-expert (all installed; none missing). agent-evaluation deferred to
Slice 3+ (needs live audio); diagnose not needed (no bug assigned).

## What Slice 1 did
Server audio-input contract + single fixed Qwen 2.5 0.5B via llama.cpp, web mic
publish, deterministic L0/L1 tests. Full detail: `real-audio-slices.md`.

Files (new): `domain/voice/audio_pipeline.py`, `tests/test_voice_audio_pipeline.py`,
`docs/tickets/voice-v2/real-audio-slices.md`, this file.
Files (modified): `domain/voice/__init__.py`, `application/voice_application.py`
(+`VOICE_MODELS` re-export, api must not import domain directly),
`api/routers/v1/voice_router.py`, `scripts/livekit_agent.py`,
`web/src/features/voice/VoicePage.tsx`, `web/e2e/voice-livekit.e2e.ts`.

Key behavior changes (all behind honest status, no fakes):
- Agent: `audio_input=True` + Silero VAD + pluggable OpenAI-compatible STT
  (`VOICE_STT_URL`, empty = VAD-only, `realtime_voice_ready=False` logged).
- Model switch packets rejected server-side (`model_rejected`); LFM removed
  everywhere (router allowlist, agent, web UI).
- Web publishes mic track on join (`setMicrophoneEnabled(true)`); mute toggles
  the track too; echo-drop gate kept and labelled until server VAD proves
  otherwise (AUD-02 NOT claimed).

## Evidence (run IDs: local, this worker)
- L0/L1 (new): `uv run --frozen pytest -q tests/test_voice_audio_pipeline.py` →
  6 passed (was 6 failed before implementation = TDD red→green). Covers
  single-model allowlist, pipeline options, stale-epoch discard (INT-04/05/07),
  STT reordering (TURN-08), agent↔contract prompt/allowlist parity (BASE-04).
- Backend full: 157 passed, 7 failed — 4 translate + 2 xray in untouched areas
  (pre-existing), 1 `test_voice_http.py::test_websocket_turn` environmental:
  ignored root `.env` points `LLM_API_URL` at `127.0.0.1:11435` with no llama.cpp
  server running here; pristine-HEAD worktree run fails the same test.
  No failure is attributable to this diff.
- Web: `vitest` 15 passed; `vite build` pass; `lint` exit 0 (warnings only,
  pre-existing); synthetic Playwright `voice-livekit.e2e.ts` 1 passed with new
  mic-publish assertion (`__micCalls == [[true]]`). File is labelled
  SYNTHETIC — never real E2E (QA pack §2).

## Gate status (honest)
- G0: partial — BASE-03 (no-shortcut audit: no fake mic/transcript paths added;
  status honestly reported) and BASE-04 (shared prompt pin) supported by tests;
  BASE-01/02 need frozen run + CI report → INCONCLUSIVE.
- G1: BLOCKED — AUD-01/02/03, INT-01/02/03/08/09, TURN-01..07/09, ECHO-01..05
  need physical mic, audible TTS, Tailscale route, LiveKit + llama.cpp + TTS
  servers. None available (ports 11435/7880/8000/18766 CLOSED here).
- No PASS/approval/latency filled anywhere. No learner audio collected.

## Remaining slices (next worker)
1. Slice 2 — STT selection (Deepgram vs local Whisper), ADR, `VOICE_STT_*`
   settings via pydantic (no raw `os.environ` outside settings/load + agent
   entrypoint), L1 streaming tests. Then re-run Slice 1 suite.
2. Slice 3 — barge-in/VAD tuning + `agent-evaluation` turn sets (text-level only,
   labelled) + 10-phrase/10-turn quality sets.
3. Slice 4 — L3/L4 supervised device runs + manifest (BLOCKED until hardware,
   second Tailnet client, consented storage, independent QA).
4. Slice 5 — G4 soak/failure-injection, auth/privacy signoff (SEC-01..09).

## Rollback
Revert the 9 files above (all additive except 3-line router/app const changes
and UI selector removal). No migrations, no secrets, no committed artifacts.
`test_websocket_turn` env failure resolves when llama.cpp serves 11435 or the
local `.env` is unset for unit runs — not a code defect.

---

## Addendum 2026-11-07 (dispatch ctx_bf512d3689e1) — WSL self-host inventory

User clarified a server runs in WSL. Inventory found (all observed, not assumed):

- Debian WSL: `english-learning-livekit-1` (livekit/livekit-server 1.13.11, REAL
  SFU, keys `devkey` / `devsecretDEVSECRETdevsecret12345678`, node-ip flag
  `100.105.19.50`, `advertiseInternalIP: false`), `english-learning-ollama-1`
  (ollama/ollama, published as host 11435 → container 11434). Containers were
  bounced repeatedly during the run (observed `Up 1s` / `Up 22s` three times) —
  moving target, owned by the user, left untouched.
- `11435` is **Ollama-in-Docker, not llama.cpp** (`/health` 404s; `/v1/models`
  lists ollama-style IDs incl. `qwen2.5:0.5b`). Same weights, wrong runtime for
  acceptance — any use must be labelled runtime-substitution, never Qwen-llama.cpp.
- Missing everywhere: STT service, llama.cpp server, TTS (18766), physical
  mic/speaker/human runner, Tailscale on Windows (`NoState`). No learner audio
  captured at any point.

### Runs (strict tiering; nothing upgraded to L3, nothing called production)

- R-live-01 (L2, HTTP API, real backend + real LiveKit keys): backend started with
  `LIVEKIT_URL/PUBLIC_URL=ws://172.18.245.242:7880`; `POST /voice/sessions` 200
  (sid `bd6a0001-…`), `POST /livekit/token` 200 with
  `url=ws://172.18.245.242:7880`, `POST .../end` 200 slot freed. PASS
  (transport mechanics only).
- R-live-02 (L1, deterministic): `uv run --frozen pytest -q
  tests/test_voice_audio_pipeline.py tests/test_voice_http.py
  tests/test_application_voice.py tests/test_share_tts_llm.py
  tests/test_livekit_token.py` → 44 passed, 1 failed (`test_websocket_turn`,
  `LLM request failed: Connection error` — 11435 flapped refused while the
  ollama container restarted mid-run; environmental, same class as before).
  Note: had to stop the running uvicorn first — a concurrent `uv run` half-removed
  `multidict` in the venv (locked .pyd); repaired via `uv sync --frozen` after
  stopping the server. Backend left STOPPED afterwards; no stray processes.
- R-live-03 (L2 ATTEMPTED, browser→LiveKit real transport, fake mic): new probe
  `apps/web/e2e/voice-transport-live.e2e.ts` (gated: skips unless
  `LIVE_TRANSPORT=1`, so CI stays green). 3 runs, all FAIL at join with
  `room.connect` → `could not establish signal connection: Failed to fetch`.
  Root causes isolated with evidence:
  1. livekit-client v2 fetches `/rtc/validate` pre-WS; bare path HANGS from
     Windows (`curl` timeout) while 401-fast inside Debian and 401-fast from
     Windows *with* `?protocol=16…` params — route/stack quirk, plus cross-origin
     fetch from the page origin has no CORS headers to rely on;
  2. Chromium (Playwright) cannot fetch or WS-connect to the WSL IP at all while
     curl/Python on the same host can (DIAG matrix all-FAIL in page context);
  3. even if signaling joined, RTC media could not flow: server advertises
     NAT1To1 `100.105.19.50` (unreachable, no Tailscale on Windows) and TURN is
     disabled. Verdict: L2 browser-transport INCONCLUSIVE/BLOCKED, environment
     fault — not a product-code verdict. No PASS claimed.
- R-live-04 (diagnostic, not a QA case): Chromium connectivity matrix, deleted
  afterwards (`zz-diag-connectivity.e2e.ts` removed; it was scratch).

### Missing evidence for any L3 claim (all still BLOCKED)
Physical mic + audible-output capture + WebRTC stats + human runner + consented
storage + second device + stable (non-churning) infra + STT/TTS/llama.cpp +
Tailscale route. AUD-01/02/03, INT-01/02/03/08/09, TURN-01..07/09, ECHO-01..05,
CONV/COACH human-review suites: no attempts made, none passed.

### Gate status after this dispatch
G0 partial (unchanged) · G1 BLOCKED (audio path proven only to token-mint;
browser join blocked by env; STT Slice 2 still open) · G2/G3/G4/G5 not entered.
Overall: code-complete Slice 1 stands; acceptance remains blocked.
Next: re-run R-live-03 when the Debian stack is stable AND a media route exists
(Tailscale up on Windows or LAN-advertised ICE); then Slice 2 (STT).
