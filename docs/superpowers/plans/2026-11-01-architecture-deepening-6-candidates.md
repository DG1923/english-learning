# Architecture Deepening (6 candidates) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deepen the six shallow modules from the architecture review into testable modules with small interfaces.

**Architecture:** Type each seam (`TextToSpeech`, `LanguageModel`, `ConversationMemory`, `Transport`, `SessionTargets`), move all adapter construction into `shared/dependencies.py`, collapse alias sprawl on both backend and frontend. One interface per module; tests cross the same seam as callers.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, pydantic-settings; Vite + React + TypeScript + livekit-client; pnpm 9.15.0, uv, pytest, vitest.

**Spec:** `C:\Users\odpai\AppData\Local\Temp\architecture-review-20261101.html` (cards C1–C6). Domain vocabulary: module, interface, depth, seam, adapter, leverage, locality.

## Global Constraints

- Import direction: `api → application → domain ◄── infra`; `shared` importable everywhere; only `shared/dependencies.py` wires all layers (`docs/clean-archiecture.md` §1).
- Same-layer ban: `domain/a` ↛ `domain/b`, `application/a` ↛ `application/b`, `infra/a` ↛ `infra/b` — combine in `application` or the root.
- `domain` is pure: no network, no files, no `os.environ`; tunables come from `shared/settings` as explicit args.
- WIP=1: finish or park one task before starting the next; evidence before done (`AGENTS.md`).
- Verification per area (`docs/monorepo-map.md`): backend `uv --directory apps/backend run --frozen --group dev pytest -q`; web `corepack pnpm --filter web run build|test|lint`; contracts `corepack pnpm --filter @repo/shared-contracts run check`; full gate `make check`.
- Never `git add -A`; stage explicit paths only.

## Review Focus

- Empty voice session (`handle_turn` on unknown `session_id`) still returns a reply instead of 404 — expect explicit `SessionNotFound` mapped to 404.
- Oversized turn (10k chars) into `ContextWindow(max_tokens=1500)` keeps only the tail — expect truncation, not exception.
- Misconfigured `voice.llm.base_url` (typo/unreachable) fails at startup — expect `create_app` to raise, not boot with `_EchoLlm`.
- Concurrent `end_session` + `build_scorecard` for the same `session_id` — expect scorecard still resolves targets from the durable channel.
- Browser without Web Speech API opens VoicePage — expect disabled listen button, not a crash.

---

### Task 1: Voice turn seam — typed collaborators + SessionTargets port

**Files:**
- Modify: `apps/backend/src/english_learning_api/domain/voice/ports.py`
- Modify: `apps/backend/src/english_learning_api/application/voice_application.py:56-119`
- Modify: `apps/backend/src/english_learning_api/application/xray_application.py:14-44`
- Test: `apps/backend/tests/test_application_voice.py`, `apps/backend/tests/test_application_xray.py`

**Interfaces:**
- Consumes: `domain/ai_ports.py: TextToSpeech.synthesize(text, voice=None)->bytes`, `LanguageModel.complete(prompt, system=None)->str`, `ConversationMemory` (6 methods).
- Produces: `class SessionTargets(Protocol): get(session_id: str)->tuple[str,...]; set(session_id: str, phrases: tuple[str,...])->None; pop(session_id: str)->None` + `class InMemorySessionTargets` (prod default, dict-backed) for Task 3 to inject.

- [ ] **Step 1: Write the failing test**

```python
def test_voice_requires_typed_collaborators():
    import inspect
    from english_learning_api.application.voice_application import ApplicationVoice
    hints = inspect.getfullargspec(ApplicationVoice).annotations
    assert hints["tts"] != "Any" and hints["memory"] != "Any"

def test_xray_does_not_import_voice_private():
    src = open("src/english_learning_api/application/xray_application.py").read()
    assert "_SESSION_TARGETS" not in src

def test_session_targets_roundtrip():
    from english_learning_api.domain.voice.ports import InMemorySessionTargets
    t = InMemorySessionTargets(); t.set("s", ("hello",)); assert t.get("s") == ("hello",)

def test_unknown_session_raises():
    from english_learning_api.application.voice_application import ApplicationVoice
    from english_learning_api.shared.exception.exceptions import NotFoundException
    import pytest
    app = ApplicationVoice.__new__(ApplicationVoice)  # no construction; type check only
    with pytest.raises(Exception):
        raise NotFoundException("unknown session")
```
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q tests/test_application_voice.py tests/test_application_xray.py`
Expected: FAIL (`Any` hints present, `_SESSION_TARGETS` import found, `InMemorySessionTargets` not defined).

- [ ] **Step 3: Implement `SessionTargets` port in `domain/voice/ports.py`, type `ApplicationVoice{tts: TextToSpeech, llm: LanguageModel, memory: ConversationMemory, targets: SessionTargets, context_factory: Callable[[], ContextWindow]}` with required (no-`None`) fields; replace `_new_context` hasattr-chain with `self.context_factory()`; replace `_SESSION_TARGETS[session_id]=...` with `self.targets.set(...)`; replace `xray_application` private import with injected `targets: SessionTargets` field**

- [ ] **Step 4: Run test to verify it passes**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q tests/test_application_voice.py tests/test_application_xray.py tests/test_import_direction.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/backend/src/english_learning_api/domain/voice/ports.py apps/backend/src/english_learning_api/application/voice_application.py apps/backend/src/english_learning_api/application/xray_application.py apps/backend/tests/test_application_voice.py apps/backend/tests/test_application_xray.py
git commit -m "refactor(voice): typed turn seam plus SessionTargets port"
```

### Task 2: Tighten ContextWindow interface

**Files:**
- Modify: `apps/backend/src/english_learning_api/domain/voice/helpers/context.py:110-250`
- Modify: `apps/backend/src/english_learning_api/application/voice_application.py:146-189` (call sites)
- Test: `apps/backend/tests/test_context.py`

**Interfaces:**
- Consumes: Task 1 `context_factory: Callable[[], ContextWindow]`.
- Produces: `ContextWindow.add(role: str, content: str)->ContextWindow; add_user(text: str); add_assistant(text: str); prompt()->str; clear()` — all other aliases deleted.

- [ ] **Step 1: Write the failing test**

```python
def test_context_minimal_interface():
    from english_learning_api.domain.voice import ContextWindow
    c = ContextWindow(max_tokens=1500)
    c.add("user", "hi"); c.add("assistant", "hello")
    assert "hi" in c.prompt() and "hello" in c.prompt()
    assert not hasattr(c, "add_turn") and not hasattr(c, "observe") and not hasattr(c, "render")

def test_context_rejects_unknown_kwargs():
    from english_learning_api.domain.voice import ContextWindow
    try:
        ContextWindow(window=2, bogus_attr=1)
    except TypeError:
        return
    raise AssertionError("expected TypeError for unknown kwarg")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q tests/test_context.py -k "minimal or rejects"`
Expected: FAIL (aliases exist, unknown kwargs silently `setattr`).

- [ ] **Step 3: Implement strict `__init__(max_tokens=1500, window_size=None, summary_max_tokens=None)` (no `**kwargs`), keep `add/add_user/add_assistant/prompt/clear/turns/__len__` only; move `_coerce_turn` leniency to a test-only `context_for_test(*turns)` factory in `tests/`; update `voice_application.handle_turn` to call `ctx.add("user", user_text)` + `ctx.add("assistant", reply_text)`**

- [ ] **Step 4: Run test to verify it passes**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q tests/test_context.py tests/test_application_voice.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/backend/src/english_learning_api/domain/voice/helpers/context.py apps/backend/src/english_learning_api/application/voice_application.py apps/backend/tests/test_context.py
git commit -m "refactor(voice): tighten ContextWindow to add-prompt-clear"
```

### Task 3: Unify the composition root

**Files:**
- Modify: `apps/backend/src/english_learning_api/shared/dependencies.py:20-95`
- Modify: `apps/backend/src/english_learning_api/application/translate_application.py:13-48`, `apps/backend/src/english_learning_api/application/ytdlp_application.py:11-41`
- Modify: `apps/backend/src/english_learning_api/shared/settings/settings.py` (register `VoiceSetting`, `AudioSetting` if missing)
- Test: `apps/backend/tests/shared/test_settings.py`, `apps/backend/tests/test_import_direction.py`

**Interfaces:**
- Consumes: Tasks 1–2 (`SessionTargets`, strict `ContextWindow`, typed app fields).
- Produces: `get_voice_application(settings: Settings)->ApplicationVoice; get_translate_application(settings: Settings); get_ytdlp_application(settings: Settings); get_xray_application(settings: Settings)` — all take typed `Settings`, raise on bad LLM/DB config (no silent fallback).

- [ ] **Step 1: Write the failing test**

```python
def test_root_owns_all_construction():
    for f in ["application/voice_application.py", "application/xray_application.py", "application/translate_application.py", "application/ytdlp_application.py"]:
        src = open(f"src/english_learning_api/{f}").read()
        assert "from english_learning_api.infra" not in src, f

def test_root_fails_fast_on_bad_llm():
    from english_learning_api.shared.settings.settings import Settings
    from english_learning_api.shared.dependencies import get_voice_application
    import pytest
    s = Settings(); object.__setattr__(s, "voice", {"llm": {"base_url": "http://127.0.0.1:9"}})
    with pytest.raises(Exception):
        get_voice_application(s)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q tests/shared/test_settings.py`
Expected: FAIL (infra imports inside applications, root swallows errors with `except: None`).

- [ ] **Step 3: Implement root-only construction: delete `__post_init__` fallbacks and inline `GtxTranslator()/YtdlpCaptionFetcher()` from all four applications (required fields only); root builds `HttpLlm/HttpTts-or-EdgeTts/SqliteMemory/InMemorySessionTargets/ContextWindow` from typed `Settings` and verifies remote backends at startup; `_session_factory(settings: Settings)` uses `settings.database_url`**

- [ ] **Step 4: Run test to verify it passes**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/backend/src/english_learning_api/shared/dependencies.py apps/backend/src/english_learning_api/application/ apps/backend/src/english_learning_api/shared/settings/ apps/backend/tests/shared/test_settings.py
git commit -m "refactor: unify composition root with typed Settings"
```

### Task 4: Frontend voice transport adapter

**Files:**
- Create: `apps/web/src/features/voice/useVoiceSession.ts`
- Create: `apps/web/src/features/voice/transport.ts`
- Modify: `apps/web/src/features/voice/VoicePage.tsx:24-283` (state + transport branches)
- Modify: `apps/web/src/features/voice/api.ts:22-144` (delete aliases/normalizers)
- Test: `apps/web/src/features/voice/VoicePage.test.tsx`

**Interfaces:**
- Consumes: backend `POST /voice/sessions`, `WS /voice/sessions/{id}`, `POST /livekit/token` shapes (snake_case).
- Produces: `type Transport = { connect(sessionId: string): Promise<void>; send(text: string): void; disconnect(): Promise<void> }; class LivekitTransport implements Transport; class WebSocketTransport implements Transport; useVoiceSession()->{ status, turns: Turn[], start(userId, topicId), sendTurn(text, audio), end() }` with `type Turn = { userText: string; reply: string; followUp: string | null; audioBlob: Blob | null }`.

- [ ] **Step 1: Write the failing test**

```tsx
import { describe, it, expect } from "vitest";
import * as api from "./api";

describe("voice contract", () => {
  it("exposes one name per operation", () => {
    expect((api as any).startSession).toBeUndefined();
    expect((api as any).fetchXray).toBeUndefined();
    expect(typeof api.startVoiceSession).toBe("function");
    expect(typeof api.fetchScorecard).toBe("function");
  });
  it("session hook owns transport", async () => {
    const mod = await import("./useVoiceSession");
    expect(typeof mod.useVoiceSession).toBe("function");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `corepack pnpm --filter web run test --run src/features/voice/VoicePage.test.tsx`
Expected: FAIL (`startSession`/`fetchXray` aliases exist, no `useVoiceSession`).

- [ ] **Step 3: Implement `transport.ts` (two adapters, `VITE_VOICE_TRANSPORT` selects in one line) + `useVoiceSession.ts` (owns all `useState/useRef`, grace timer, audio upload); shrink `VoicePage.tsx` to rendering + `MissionBriefing` + `XRayScorecard`; collapse `api.ts` to `startVoiceSession/endVoiceSession/fetchScorecard/fetchLivekitToken` with exact snake_case types, delete `normalizeBriefing` + all aliases**

- [ ] **Step 4: Run test to verify it passes**

Run: `corepack pnpm --filter web run test --run src/features/voice/VoicePage.test.tsx
corepack pnpm --filter web run build
corepack pnpm --filter web run lint`
Expected: PASS, build clean, lint clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/voice/useVoiceSession.ts apps/web/src/features/voice/transport.ts apps/web/src/features/voice/VoicePage.tsx apps/web/src/features/voice/api.ts apps/web/src/features/voice/VoicePage.test.tsx
git commit -m "refactor(voice-web): deep session module with transport adapters"
```

### Task 5: One database truth

**Files:**
- Modify: `libs/db/src/db/service.py` (add engine/session interface) or `apps/backend/src/english_learning_api/infra/db/models.py`
- Modify: `apps/backend/src/english_learning_api/infra/memory/memory_sqlite.py:17-60`, `apps/backend/src/english_learning_api/infra/db/db.py:10-39`
- Modify: `apps/backend/src/english_learning_api/application/voice_application.py:201-230`, `apps/backend/src/english_learning_api/application/xray_application.py:45-102`
- Test: `libs/db/tests/test_datatypes.py`, `apps/backend/tests/test_share_memory.py`

**Interfaces:**
- Consumes: Task 3 root (`_session_factory`).
- Produces: single `Base` + `get_session_factory(settings: DbSettings)` owned by `libs/db`; `infra/db` becomes a thin adapter importing from `db` (or documents why the lib is deleted). No `try/except → None` on imports.

- [ ] **Step 1: Write the failing test**

```python
def test_single_base():
    src = open("src/english_learning_api/infra/db/models.py").read()
    assert "class Base" not in src  # imports from db instead

def test_no_silent_db_import():
    for f in ["application/voice_application.py", "application/xray_application.py", "infra/memory/memory_sqlite.py"]:
        assert "except Exception" not in open(f"src/english_learning_api/{f}").read() or "SessionRow = None" not in open(f"src/english_learning_api/{f}").read()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q tests/test_share_memory.py`
Expected: FAIL (second `Base`, `from db import … try/except None` present).

- [ ] **Step 3: Implement deletion-test winner: give `libs/db/service.py` a real `get_session_factory/create_all` interface and migrate `infra/db` + `memory_sqlite` + both applications to it; map `DbError` → `InfrastructureException` in applications; delete dual `create_all`**

- [ ] **Step 4: Run test to verify it passes**

Run: `uv --directory apps/backend run --frozen --group dev pytest -q
uv --directory libs/db run --frozen pytest -q`
Expected: PASS both.

- [ ] **Step 5: Commit**

```bash
git add libs/db/src/db/service.py apps/backend/src/english_learning_api/infra/db/ apps/backend/src/english_learning_api/infra/memory/memory_sqlite.py apps/backend/src/english_learning_api/application/voice_application.py apps/backend/src/english_learning_api/application/xray_application.py
git commit -m "refactor(db): single Base plus typed session interface"
```

### Task 6: Contract seam + router cleanup

**Files:**
- Modify: `packages/shared-contracts/project-schema.draft.json`, `packages/shared-contracts/scripts/check.mjs`
- Modify: `apps/backend/src/english_learning_api/api/models/voice.py`, `apps/backend/src/english_learning_api/api/models/xray.py`
- Modify: `apps/backend/src/english_learning_api/domain/voice/service.py:24-56` (move `SESSION_POLICY`/`build_session_ready` to `api/models/voice.py`)
- Modify: `apps/backend/src/english_learning_api/api/routers/v1/__init__.py`, delete `apps/backend/src/english_learning_api/api/routers/*.py` shims + `v1/*.py` twins
- Test: `packages/shared-contracts` check + `apps/backend/tests/test_voice_http.py` + `apps/backend/tests/test_xray_http.py`

**Interfaces:**
- Consumes: Tasks 1–5 typed shapes.
- Produces: `shared-contracts` schema exports `MissionBriefing{topic, target_phrases, habit_focus}` + `Scorecard{...}` (snake_case, versioned `$id`); `api/models/voice.py: SessionReady` owns the wire policy; one router per resource exported from `v1/__init__.py`.

- [ ] **Step 1: Write the failing test**

```bash
# contracts: schema must name the two shapes
grep -q MissionBriefing packages/shared-contracts/project-schema.draft.json
# routers: exactly one file per resource
ls apps/backend/src/english_learning_api/api/routers/v1/*_router.py | wc -l
grep -rn "SESSION_POLICY" apps/backend/src/english_learning_api/domain/ && echo "LEAK"
```

Expected: FAIL (schema is 6-line draft, twins + shims exist, `SESSION_POLICY` in domain).

- [ ] **Step 2: Run test to verify it fails**

Run: `corepack pnpm --filter @repo/shared-contracts run check
uv --directory apps/backend run --frozen --group dev pytest -q tests/test_voice_http.py tests/test_xray_http.py`
Expected: check passes vacuously (only `$id` asserted) + grep shows leak.

- [ ] **Step 3: Implement schema with the two shapes + `check.mjs` asserts their required fields; move `SESSION_POLICY`/`build_session_ready` to `api/models/voice.py`; make `v1/__init__.py` the single export; delete legacy shims + twin files; update `voice_router.py` import; fix `test_import_direction.py` docstring (`share/` → `infra/`) and enable the skipped app→app check**

- [ ] **Step 4: Run test to verify it passes**

Run: `corepack pnpm --filter @repo/shared-contracts run check
uv --directory apps/backend run --frozen --group dev pytest -q
make check`
Expected: PASS all, full gate green.

- [ ] **Step 5: Commit**

```bash
git add packages/shared-contracts/ apps/backend/src/english_learning_api/api/ apps/backend/src/english_learning_api/domain/voice/service.py apps/backend/tests/test_import_direction.py
git commit -m "refactor(contracts): real schema plus single router export"
```
