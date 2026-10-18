# Voice Agent MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship v1 of the AI Voice & Memory Coach (Features 1–4, Feature 5 deferred) on the existing 3 vCPU / 2GB box: browser STT → server LLM → server TTS, with FSRS memory, smart patience, PREP enforcer, and a text-based IPA X-Ray scorecard. No Whisper in v1.

**Architecture:** Clean layers (api → application → domain, share adapters) per `.agent-workflow/conventions.md` Lock VOICE-1. Shared AI ports live in a single leaf `domain/ai_ports.py`. New domains `voice` (F1–F3) and `xray` (F4). Shared DB in `libs/db` (uv workspace member). Audio captured in browser, uploaded per turn, stored with retention for replay only. IPA is text-based (Web Speech transcript → G2P).

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Alembic, `fsrs`, `edge-tts` (behind OpenAI-compatible HTTP), React/TS (Vite), Web Speech API, Vitest, pytest.

**Spec:** `docs/superpowers/specs/2026-10-17-voice-agent-mvp-architecture-design.md`

## Global Constraints

- Cost: $0 recurring. No cloud STT/TTS/LLM that bills per minute/request. LLM and TTS are self-hosted behind OpenAI-compatible HTTP.
- Hardware: 3 vCPU, 2GB RAM, 100GB SSD, no GPU, one box. One active session at a time (C10). No concurrent heavy runs.
- Session length: ~40 min (~300+ turns). Prompt budget ≤ 1500 tokens (rolling window + summary).
- Browser: desktop Chrome/Edge only in v1. Web Speech API requires HTTPS outside localhost (accepted risk; out of scope).
- Languages: accept both English and Vietnamese trigger phrases.
- Layers: api → application → domain; share adapters implement Protocol; no domain → share. Ports shared via leaf `domain/ai_ports.py`. No `lib/` inside `apps/backend`; `libs/` is a workspace member.
- Audio: captured in browser, uploaded per turn, stored on VPS disk with retention (7–30 days), never persisted beyond retention. Only text + analysis results persisted long-term.
- Feature 5 (Shadowing Drill) and acoustic pronunciation scoring: deferred. Port `WordTiming`/`PronunciationAssessment` defined, adapter empty/text-based.
- Minilabs ML1–ML3 must pass (evidence gate) before feature tasks ship. ML4/ML5 gate F4 only.

## Review Focus

- Vietnamese-accented English recognition WER — Web Speech API accuracy on L2 speakers affects WPM, hesitation, and IPA red-flags. Pin with ML2 + a WER measurement in Task 16.
- Long-session context growth → LLM latency (A2). Pin with a turn-300 latency assertion in Task 15.
- Concurrent sessions on a 2GB box → OOM (C10). Pin with a single-session guard test in Task 14.
- Browser-in-app / non-Chrome → no STT, revenue risk. Pin with a capability-detection test in Task 16.
- `edge-tts` outage → TTS SPOF (C7). Pin with a fallback test in Task 9.

---

### Task 1: Minilab 1 — LLM latency and context growth (evidence gate)

**Files:**
- Create: `docs/superpowers/evidence/2026-10-17-ml1-llm.md`
- Create: `apps/backend/scripts/ml1_llm.py` (throwaway benchmark script)

**Interfaces:** none (standalone).

- [ ] **Step 1: Write the benchmark script** in `apps/backend/scripts/ml1_llm.py`: load the self-hosted LLM via its OpenAI-compatible endpoint, send N turns with a rolling context window capped at 1500 tokens, measure TTFT at turn 1 and turn 300, tokens/s, and JSON validity rate for the X-Ray prompt (20 trials). Record peak RSS.
- [ ] **Step 2: Run on the mock VPS** (`wsl -d Debian`): `python3 apps/backend/scripts/ml1_llm.py`. Expected: TTFT turn 1 ≤ 1.5s, turn 300 ≤ 2.5s, JSON valid ≥ 95%, recast accepted ≥ 3/5.
- [ ] **Step 3: Record numbers** in the evidence file with date, environment (mock VPS specs), and pass/fail per §12.1. If fail on latency growth → complete context budget before Task 15. If fail on quality → cut F3/F4 scope.
- [ ] **Step 4: Commit** (script + evidence file).

### Task 2: Minilab 2 — Web Speech API stability, WER, bilingual (evidence gate)

**Files:**
- Create: `docs/superpowers/evidence/2026-10-17-ml2-webspeech.md`
- Create: `apps/web/src/lib/speech/webSpeechProbe.ts` (throwaway probe)

**Interfaces:** none (standalone).

- [ ] **Step 1: Write the probe** that runs continuous recognition for 40 min on desktop Chrome, counts auto-disconnects, measures interim latency, and computes WER against a reference transcript for Vietnamese-accented English. Also test `lang` switching (`en-US` ⇄ `vi-VN`) and detection of the trigger phrase "Gợi ý giúp mình".
- [ ] **Step 2: Run on desktop Chrome** (not the mock VPS — this is a browser test). Expected: ≤ 1 disconnect/40 min, WER ≤ 20%, trigger phrase detected.
- [ ] **Step 3: Record numbers** and pass/fail. If fail → switch STT adapter to Whisper WASM and re-run.
- [ ] **Step 4: Commit**.

### Task 3: Minilab 3 — TTS round-trip (evidence gate)

**Files:**
- Create: `docs/superpowers/evidence/2026-10-17-ml3-tts.md`
- Create: `apps/backend/scripts/ml3_tts.py`

**Interfaces:** none (standalone).

- [ ] **Step 1: Write the script** that calls the self-hosted TTS endpoint (`POST /v1/audio/speech`) for a 200-char string, measures TTFB to first audio byte, total time, quality (manual), and fallback behavior when the Microsoft edge endpoint is blocked.
- [ ] **Step 2: Run on the mock VPS**. Expected: TTFB ≤ 1.2s, fallback activates ≤ 5s.
- [ ] **Step 3: Record numbers** and pass/fail.
- [ ] **Step 4: Commit**.

### Task 4: Minilab 4 — Client timing accuracy (evidence gate)

**Files:**
- Create: `docs/superpowers/evidence/2026-10-17-ml4-timing.md`
- Create: `apps/web/src/lib/speech/timingProbe.test.ts`

**Interfaces:** none (standalone).

- [ ] **Step 1: Write a test** that feeds recorded audio with known pauses (1.0s, 1.6s, 2.5s) through the client timing logic and asserts the estimated hesitation count and pause durations within 0.5s.
- [ ] **Step 2: Run** `corepack pnpm --filter web run test`. Expected: PASS.
- [ ] **Step 3: Record numbers** and pass/fail.
- [ ] **Step 4: Commit**.

### Task 5: Scaffolding — `libs/db` + uv workspace wiring

**Files:**
- Create: `libs/db/pyproject.toml`
- Create: `libs/db/db/__init__.py`
- Create: `libs/db/db/models.py`
- Modify: `pyproject.toml` (root) — add `libs/db` to `[tool.uv.workspace] members`
- Test: `apps/backend/tests/test_libs_db_import.py`

**Interfaces:**
- Produces: `libs/db` importable as `db` package; models `VocabCard`, `GrammarHabit`, `PronunciationRedflag`, `Session`.

- [ ] **Step 1: Write the failing test** `apps/backend/tests/test_libs_db_import.py`: `from db.models import VocabCard, GrammarHabit, PronunciationRedflag, Session` and assert each is a SQLAlchemy declarative class.
- [ ] **Step 2: Run test** — expect FAIL (module not found).
- [ ] **Step 3: Create `libs/db/pyproject.toml`** with name `db`, version, requires-python >=3.12, dependencies (sqlalchemy). Create `libs/db/db/__init__.py` and `libs/db/db/models.py` with the four models (columns per PRD §4: `vocab_cards`, `grammar_habits`, `pronunciation_redflags`, `sessions`).
- [ ] **Step 4: Modify root `pyproject.toml`** — add `"libs/db"` to `[tool.uv.workspace] members`.
- [ ] **Step 5: Run `uv sync`** then `uv --directory apps/backend run --frozen --group dev pytest -q -k libs_db_import`. Expected: PASS.
- [ ] **Step 6: Commit** `git add libs/ pyproject.toml apps/backend/tests/test_libs_db_import.py`.

### Task 6: Domain leaf `domain/ai_ports.py`

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/ai_ports.py`
- Create: `apps/backend/tests/test_ai_ports.py`

**Interfaces:**
- Produces: Protocols `TextToSpeech`, `LanguageModel`, `ConversationMemory` (and empty `WordTiming`, `PronunciationAssessment` for future); dataclasses `MissionBriefing`, `Scorecard`, `FluencyMetrics`, `SentenceUpgrade`, `GrammarHabitEntry`, `PronunciationRedflagEntry`.

- [ ] **Step 1: Write the failing test** `test_ai_ports.py`: import the Protocols and dataclasses; assert `TextToSpeech` and `LanguageModel` are `typing.Protocol` subclasses with the expected method names (`synthesize`, `complete`); assert dataclasses are frozen.
- [ ] **Step 2: Run test** — expect FAIL.
- [ ] **Step 3: Implement `domain/ai_ports.py`** — Protocols with method signatures only (no bodies), dataclasses with fields. `SpeechToText` is documented as a client-side contract (not implemented server-side).
- [ ] **Step 4: Run test** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 7: ServiceVoice (Feature 1 + Feature 3)

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/voice/service_voice.py`
- Create: `apps/backend/src/english_learning_api/domain/voice/__init__.py`
- Create: `apps/backend/tests/test_service_voice.py`

**Interfaces:**
- Consumes: `ConversationMemory` protocol, `MissionBriefing` dataclass.
- Produces: `ServiceVoice.generate_briefing(user_id, topic_id) -> MissionBriefing`; `ServiceVoice.enforce_structure(turn_text) -> StructureResult` (follow_up: str | None).

- [ ] **Step 1: Write failing tests** — (a) `generate_briefing` with a fake memory returning 3 phrases + 1 habit returns a `MissionBriefing` with exactly those; (b) `enforce_structure("Yes.")` returns a follow-up containing "elaborate" or "example"; (c) `enforce_structure("I think X because Y. For instance, Z. So X.")` returns `follow_up=None`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement `ServiceVoice`** — pure logic: briefing assembly (no IO), structure check (word count < 20 OR missing reason/example → follow-up with signposting phrases). No imports from `share`.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 8: ServiceXray (Feature 4, text-based IPA)

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/xray/service_xray.py`
- Create: `apps/backend/src/english_learning_api/domain/xray/__init__.py`
- Create: `apps/backend/tests/test_service_xray.py`

**Interfaces:**
- Consumes: `g2p: Callable[[str], str]` (from Task 12), transcript list, target phrases.
- Produces: `ServiceXray.build_scorecard(transcript, target_phrases, ipa_converter) -> Scorecard`.

- [ ] **Step 1: Write failing tests** — (a) upgrades exactly 3–5 sentences; (b) grammar habits only includes errors with count ≥ 2; (c) WPM computed as words / speaking seconds × 60; (d) hesitation count counts gaps > 1.5s; (e) target-phrase hit rate; (f) pronunciation red-flags list words whose IPA differs from target, using the injected converter.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement `ServiceXray`** — pure logic, no IO, no imports from `share`. Accept a `g2p: Callable[[str], str]` (Task 12).
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 9: Share adapters — TTS HTTP + LLM HTTP

**Files:**
- Create: `apps/backend/src/english_learning_api/share/tts_http.py`
- Create: `apps/backend/src/english_learning_api/share/llm_http.py`
- Create: `apps/backend/tests/test_share_tts_llm.py`

**Interfaces:**
- Consumes: `TextToSpeech`, `LanguageModel` protocols.
- Produces: `HttpTts(base_url, api_key)`; `HttpLlm(base_url, api_key, model)`.

- [ ] **Step 1: Write failing tests** using `httpx.MockTransport` — TTS returns audio bytes for a text input; LLM returns completion text; both raise on HTTP error.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement adapters** — httpx clients, OpenAI-compatible `/v1/audio/speech` and `/v1/chat/completions`. No retries beyond one. Fallback flag for TTS (C7).
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 10: Share adapter — SQLite memory + FSRS

**Files:**
- Create: `apps/backend/src/english_learning_api/share/memory_sqlite.py`
- Modify: `libs/db/db/models.py` — ensure tables match
- Create: `apps/backend/tests/test_share_memory.py`

**Interfaces:**
- Consumes: `ConversationMemory` protocol, `libs/db` models.
- Produces: `SqliteMemory(session_factory)` implementing `ConversationMemory` (get_due_phrases, get_top_habit, record_usage, record_habit, record_pronunciation, save_session_transcript).

- [ ] **Step 1: Write failing tests** (in-memory SQLite) — due phrases returned by FSRS; habit count increments; session transcript saved.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** using `fsrs` library + SQLAlchemy sessions from `libs/db`.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 11: Share adapter — audio storage + retention

**Files:**
- Create: `apps/backend/src/english_learning_api/share/audio_store.py`
- Create: `apps/backend/tests/test_share_audio_store.py`

**Interfaces:**
- Produces: `AudioStore(root_dir, retention_days)` with `save(session_id, turn_index, audio_bytes) -> Path`, `path_for(session_id, turn_index) -> Path`, `purge_expired()`.

- [ ] **Step 1: Write failing tests** (tmp_path) — save writes file; path_for returns existing path; purge_expired deletes files older than retention.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** — write to `root_dir/sessions/{id}/{turn}.webm`; purge by mtime.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 12: Share adapter — text-to-IPA (G2P)

**Files:**
- Create: `apps/backend/src/english_learning_api/share/ipa_g2p.py`
- Create: `apps/backend/tests/test_share_ipa.py`

**Interfaces:**
- Produces: `g2p(text: str) -> str` (space-joined IPA per word), using `espeak-ng` subprocess or `g2p-en` if available. Returns "" on failure (never raises).

- [ ] **Step 1: Write failing tests** — `g2p("think")` contains "θ"; `g2p("hello world")` returns two IPA tokens; empty input returns "".
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** — prefer `g2p-en` if installed, else shell out to `espeak-ng -q --ipa`. Wrap in try/except.
- [ ] **Step 4: Run tests** — expect PASS (skip if neither backend available, marked `@pytest.mark.skipif`).
- [ ] **Step 5: Commit**.

### Task 13: Application façades

**Files:**
- Create: `apps/backend/src/english_learning_api/application/application_voice.py`
- Create: `apps/backend/src/english_learning_api/application/application_xray.py`
- Create: `apps/backend/tests/test_application_voice.py`
- Create: `apps/backend/tests/test_application_xray.py`

**Interfaces:**
- Consumes: all share adapters + ServiceVoice/ServiceXray.
- Produces: `ApplicationVoice(session_factory, tts, llm, memory)` with `start_session(user_id, topic_id) -> (MissionBriefing, session_id)`, `handle_turn(session_id, user_text) -> (reply_text, follow_up)`, `end_session(session_id) -> None`. `ApplicationXray(session_factory)` with `build_scorecard(session_id) -> Scorecard`.

- [ ] **Step 1: Write failing tests** (fake adapters) — start_session returns briefing; handle_turn calls LLM and returns reply; end_session persists transcript.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** — open session, new adapters, construct Service*, call one use-case. Sentence cache policy stays in Application. No parse/select/download logic.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 14: API routers — voice (WebSocket) + xray (HTTP)

**Files:**
- Create: `apps/backend/src/english_learning_api/api/routers/voice.py`
- Create: `apps/backend/src/english_learning_api/api/routers/xray.py`
- Modify: `apps/backend/src/english_learning_api/api/main.py` — register routers, single-session guard (C10)
- Create: `apps/backend/tests/test_voice_http.py`
- Create: `apps/backend/tests/test_xray_http.py`

**Interfaces:**
- Produces: `POST /api/voice/sessions` (start), `WS /api/voice/sessions/{id}` (turns), `POST /api/voice/sessions/{id}/audio` (per-turn upload), `POST /api/voice/sessions/{id}/end`, `GET /api/xray/{session_id}`.

- [ ] **Step 1: Write failing tests** (TestClient) — start session returns briefing JSON; single-session guard returns 409 on second concurrent session; scorecard endpoint returns Scorecard JSON.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement routers** — validate + map errors only; no domain imports. Single-session guard via an in-process lock (C10).
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 15: Context management (rolling window + budget)

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/voice/context.py`
- Create: `apps/backend/tests/test_context.py`

**Interfaces:**
- Produces: `ContextWindow(max_tokens=1500)` with `add(turn)`, `prompt() -> str`, `summary() -> str`. Rolling window + cumulative summary.

- [ ] **Step 1: Write failing tests** — after 300 turns, `prompt()` length ≤ 1500 tokens; turn-300 TTFT ≤ 2.5s (asserted via mock LLM timing in Task 1).
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** — rolling window of last N turns + running summary; trim by priority.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 16: Frontend — client STT + timing/patience logic

**Files:**
- Create: `apps/web/src/lib/speech/webSpeech.ts`
- Create: `apps/web/src/lib/speech/patience.ts`
- Create: `apps/web/src/lib/speech/webSpeech.test.ts`
- Create: `apps/web/src/lib/speech/patience.test.ts`

**Interfaces:**
- Produces: `startRecognition(lang, onInterim, onFinal)`, `computePatience(lastWord, interimAgeMs) -> 'short' | 'long'`, `isBargeIn(interimText) -> boolean`.

- [ ] **Step 1: Write failing tests** (Vitest) — patience returns 'long' for trailing connector words; barge-in true when interim text grows; capability detection returns false on Firefox.
- [ ] **Step 2: Run** `corepack pnpm --filter web run test` — expect FAIL.
- [ ] **Step 3: Implement** — Web Speech API wrapper with `interimResults`, language switching, MediaRecorder per turn, audio upload helper.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 17: Frontend — voice practice page + scorecard UI

**Files:**
- Create: `apps/web/src/features/voice/VoicePage.tsx`
- Create: `apps/web/src/features/voice/MissionBriefing.tsx`
- Create: `apps/web/src/features/voice/XRayScorecard.tsx`
- Create: `apps/web/src/features/voice/api.ts`
- Modify: `apps/web/src/App.tsx` — add route
- Create: `apps/web/src/features/voice/VoicePage.test.tsx`

**Interfaces:**
- Consumes: Task 16 speech lib, Task 14 API.

- [ ] **Step 1: Write failing test** — renders Mission Briefing with 3 phrases; shows follow-up when structure enforcer triggers; renders scorecard sections.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** — page wiring, audio replay from client memory (C1″), scorecard fetch.
- [ ] **Step 4: Run tests + build** — `corepack pnpm --filter web run test` and `run build`. Expected: PASS.
- [ ] **Step 5: Commit**.

### Task 18: Integration + retention job + docs

**Files:**
- Create: `apps/backend/src/english_learning_api/share/retention_job.py`
- Modify: `apps/backend/src/english_learning_api/api/main.py` — register startup retention sweep
- Modify: `docs/monorepo-map.md` — already has libs/db row
- Create: `apps/backend/tests/test_retention.py`

**Interfaces:**
- Produces: `purge_expired_audio(root_dir, retention_days)` invoked on startup.

- [ ] **Step 1: Write failing test** — expired files deleted, fresh files kept.
- [ ] **Step 2: Run test** — expect FAIL.
- [ ] **Step 3: Implement** retention sweep using `AudioStore.purge_expired`.
- [ ] **Step 4: Run full gate** `make check`. Expected: PASS.
- [ ] **Step 5: Commit**.

---

## Execution notes

- Run minilabs (Tasks 1–4) first; they are evidence gates. If any fails, adjust scope before feature tasks.
- Task 5 (libs/db) must land before Tasks 10–13 (adapters depend on models).
- Task 6 (ai_ports) must land before Tasks 7–8 (domains import the leaf).
- Frontend tasks (16–17) can run in parallel with backend tasks 9–15 once interfaces are stable.
- Commit after every task. Stage explicit paths only.
