# Real-audio slices — Qwen 2.5 0.5B via Ollama only (no LFM/model switching)

Product decision (2026-11-07): single fixed tutor model Qwen 2.5 0.5B served via
Ollama. This supersedes the earlier same-day llama.cpp choice. For application
API integration, use LangChain/LangGraph where appropriate rather than a direct
provider SDK. Ollama compatibility/minilab does not establish voice acceptance.
QA pack (`docs/scenarios-testing/voice-agent/voice-agent-qa-pack/`) is the test
scope source; tiers L0/L1/L2 can never satisfy L3.

## Slice 1 (this change, IN PROGRESS) — audio-pipeline contract + single model
- Domain: `domain/voice/audio_pipeline.py` — single source for
  `TUTOR_MODEL_ID`, `TUTOR_RUNTIME="ollama"`, `AUDIO_PIPELINE_VERSION`,
  `TUTOR_POLICY_VERSION` + shared `TUTOR_SYSTEM_PROMPT`, fixed allowlist
  `{qwen2.5:0.5b}`, pipeline options (`audio_input=True`, `vad="silero"`,
  `allow_interruptions=True`, `model_switching=False`), epoch guard for
  stale-turn suppression (INT-04/05/07, TURN-08 lineage, deterministic).
- Agent: `scripts/livekit_agent.py` imports the contract (no drift, BASE-04);
  `audio_input=True` + Silero VAD; STT pluggable, explicit fail when
  unconfigured (never fake transcript); model-switch packets rejected.
- Router: `VOICE_MODELS` = contract allowlist (LFM rejected).
- Web: remove LFM option (single fixed model label); publish mic track on
  LiveKit connect (`setMicrophoneEnabled(true)`); keep echo-drop gate until
  server VAD proves full duplex (labeled, AUD-02 NOT claimed).
- Tests (TDD, L0/L1 only, honest labels): `tests/test_voice_audio_pipeline.py`.
  Existing mocked Playwright spec updated to assert mic publish; it stays
  synthetic and is NOT real E2E (QA pack §2).

## Slice 2 (OPEN) — STT for server audio path
Select STT (LiveKit Inference Deepgram vs local Whisper service), ADR, wire
into agent factory, L1 streaming tests. Missing: vendor decision + credentials.

## Slice 3 (OPEN) — barge-in/turn-taking against real audio
VAD tuning, `min_interruption_duration`, epoch-cancel verification with real
mic (INT-01/02/03/09, TURN-01..05, ECHO-01..05). Needs Slice 2 + hardware.

## Slice 4 (BLOCKED) — L3 supervised device runs + L4 quality
Needs: physical mic/headset, audible-output capture, Tailscale route,
LiveKit server, Ollama Qwen endpoint, TTS service, second device (G4).
None available in this worker. Mark every L3 case BLOCKED/INCONCLUSIVE.

## Environment observed 2026-11-07 (this worker)
- OPEN: Ollama 11434 (has `qwen2.5:0.5b` Q4_K_M) — selected runtime; availability is not an E2E pass.
- CLOSED: 11435 (llama.cpp, superseded), 7880 (LiveKit), 8000 (backend), 18766 (speech).
- Installed: livekit-agents 1.8.10, silero VAD plugin, openai plugin (STT),
  livekit-client web ^2.23.0, LangChain OpenAI adapter.
