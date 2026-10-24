# Refactor Plan: Align Backend to Portable Layered Architecture

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the entire `apps/backend` to follow `docs/clean-archiecture.md` (portable layered architecture) and `docs/harness.md` (harness engineering), replacing the EL-8 conventions. Keep `make check` green after every task.

**Architecture:** Monorepo keeps `apps/backend/`, `apps/web/`, `libs/`, `packages/`. Backend internal layout changes from `api/application/domain/share/settings` to `api/application/domain/infra/shared` per the guide. `domain/<name>/` becomes `{models, ports, service, helpers, __init__}` with `__all__`. `shared/` becomes the composition root + settings + exceptions + utils + base model. `infra/<system>/` holds adapters + errors. `api/` gets `app.py` factory, `routers/v1/`, `models/`, `helpers/exception_handler.py`. `libs/db/` follows §4 lib structure. `AGENTS.md` becomes a short map; `init.sh`, `progress.md`, `feature_list.json` added per harness.md.

**Tech Stack:** Python 3.12+, FastAPI, SQLAlchemy, Alembic, uv workspace, pytest, ruff (to be added).

**Spec:** `docs/clean-archiecture.md` (portable guide) + `docs/harness.md` (harness engineering). These two files are the source of truth; EL-8 conventions are superseded.

## Global Constraints

- `make check` (turbo check + uv lock --check + backend pytest) must pass after every task. No red builds between tasks.
- Incremental: each task is one independently testable, committable unit. No big-bang moves.
- Layer rules (from clean-archiecture.md §1): `domain` imports nothing from `api`/`application`/`infra`; `infra` implements Ports from `domain`; `application` calls `domain` and receives `infra` through Ports (never constructs); `api` calls only `application`; same-layer modules never import each other; logic needed by several layers goes in `shared/`.
- `domain/<name>/` has exactly one public method `process(self, inputs) -> output` (async if it awaits a Port). Input/Output models are `frozen=True`. Business failure raises `<Name>Error`.
- Settings: `pydantic-settings` `BaseSettings`, `env_prefix='<NAME>__'`, `frozen=True`, `extra='ignore'`, every field has a default. Domain tuning = `<Name>Setting`; client/connection = `<System>ClientSetting`.
- `shared/dependencies.py` is the only composition root; factories build infra → inject into domain → inject domain into application.
- `infra/<system>/` has `errors.py` (`<System>ApiError`) + adapter(s). Adapter catches SDK errors and re-raises its own type.
- `api/` uses versioned paths `/api/v1/…` (`routers/v1/`), schemas in `api/models/`, exception mapping in `api/helpers/exception_handler.py`, app factory in `api/app.py`.
- Tests mirror `src/`: `tests/domain/<name>/`, `tests/infra/<system>/`, `tests/api/`, `tests/application/`. Coverage ≥ 80%.
- `from __future__ import annotations` in every module. Google-style docstrings. Classes = nouns (PascalCase), functions = verbs (snake_case). No `# noqa` / `# type: ignore`.
- `libs/<lib>/` follows §4: `src/<lib>/` with `__init__.py` (public surface + `__all__`), `service.py`, `datatypes.py`, `exceptions.py`, `settings.py`, `tests/`. Lib never imports a service.
- `AGENTS.md` ≤ ~100 lines (map only). `init.sh` + `progress.md` + `feature_list.json` per harness.md.
- No secrets committed.

## Review Focus

- Import direction violations — domain importing infra or sibling domains. Pin with a new import-lint test in Task 2.
- Settings env-prefix collisions — two settings using the same prefix. Pin with a settings instantiation test in Task 3.
- Missing `__all__` re-exports — callers importing from `service.py` directly. Pin with an import test in Task 6.
- Composition root bypass — application constructing adapters. Pin with a code review in Task 9.
- Untested pure helpers — helpers in `domain/<name>/helpers/` must have unit tests. Pin in Task 6–8.

---

### Task 1: Update conventions.md and monorepo-map.md (drop EL-8, adopt portable guide)

**Files:**
- Modify: `.agent-workflow/conventions.md` — replace EL-8 with reference to clean-archiecture.md + harness.md, fill §13 project decisions.
- Modify: `docs/monorepo-map.md` — add `libs/db` structure, update layer rules.

**Interfaces:** none.

- [ ] **Step 1: Rewrite conventions.md** — remove EL-8 lock, add "follow docs/clean-archiecture.md + docs/harness.md". Fill §13 project decisions table: base model = pydantic.BaseModel (or custom), import style = absolute, logger = stdlib logging, build backend = hatchling + uv, test runner = pytest, reference module = domain/translate (best existing).
- [ ] **Step 2: Update monorepo-map.md** — add `libs/db` §4 structure, update layer rules to match guide.
- [ ] **Step 3: Run `make check`** — expect PASS (no code changes).
- [ ] **Step 4: Commit** `git add .agent-workflow/conventions.md docs/monorepo-map.md`.

### Task 2: Add import-direction lint test (guard rail)

**Files:**
- Create: `apps/backend/tests/test_import_direction.py`

**Interfaces:** none (test only).

- [ ] **Step 1: Write the test** — scan all `.py` files under `src/` and assert: `domain/` files don't import from `api`, `application`, `infra`, `share`, or sibling domains; `application/` files don't import from `api` or sibling application modules; `infra/` files don't import from `api`, `application`, or sibling infra. Use `ast` module. Allow `shared/` imports everywhere.
- [ ] **Step 2: Run test** — expect PASS (current code should pass if clean, or FAIL showing violations to fix).
- [ ] **Step 3: Commit**.

### Task 3: Create `shared/` layer (base model, exceptions, utils, settings, dependencies)

**Files:**
- Create: `apps/backend/src/english_learning_api/shared/__init__.py`
- Create: `apps/backend/src/english_learning_api/shared/base_model.py`
- Create: `apps/backend/src/english_learning_api/shared/exception/__init__.py`
- Create: `apps/backend/src/english_learning_api/shared/exception/exceptions.py`
- Create: `apps/backend/src/english_learning_api/shared/utils.py`
- Create: `apps/backend/src/english_learning_api/shared/dependencies.py`
- Create: `apps/backend/src/english_learning_api/shared/settings/__init__.py`
- Create: `apps/backend/src/english_learning_api/shared/settings/settings.py`
- Modify: `apps/backend/src/english_learning_api/settings/load.py` → move to `shared/settings/load.py`
- Create: `apps/backend/tests/shared/test_settings.py`

**Interfaces:**
- Produces: `shared.base_model.BaseModel`, `shared.exception.ValidationException/NotFoundException/InfrastructureException`, `shared.dependencies.get_*_application()`, `shared.settings.Settings` (root, with sub-settings).

- [ ] **Step 1: Write failing test** — import `shared.base_model.BaseModel`, `shared.exception.ValidationException`, `shared.settings.Settings`; assert Settings instantiates with defaults.
- [ ] **Step 2: Run test** — expect FAIL.
- [ ] **Step 3: Create shared layer** — base_model (pydantic BaseModel subclass), exception hierarchy, utils (get_logger), settings (move existing settings here, wrap in root Settings with sub-settings), dependencies.py (empty composition root, factories added per domain).
- [ ] **Step 4: Move settings/load.py** → `shared/settings/load.py`, update imports.
- [ ] **Step 5: Run test** — expect PASS.
- [ ] **Step 6: Run `make check`** — expect PASS.
- [ ] **Step 7: Commit**.

### Task 4: Rename `share/` → `infra/` and update all imports

**Files:**
- Rename: `apps/backend/src/english_learning_api/share/` → `apps/backend/src/english_learning_api/infra/`
- Modify: all files importing `share` → `infra`
- Modify: tests importing `share` → `infra`

**Interfaces:** none (mechanical rename).

- [ ] **Step 1: Rename directory** `share/` → `infra/` (git mv).
- [ ] **Step 2: Update all imports** — `from english_learning_api.share.X` → `from english_learning_api.infra.X` (or `from english_learning_api.infra.X import ...`). Update test imports too.
- [ ] **Step 3: Run `make check`** — expect PASS.
- [ ] **Step 4: Commit**.

### Task 5: Restructure `domain/translate/` to guide layout

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/translate/models.py` (move leaf types)
- Create: `apps/backend/src/english_learning_api/domain/translate/ports.py` (already exists, keep)
- Create: `apps/backend/src/english_learning_api/domain/translate/service.py` (rename from service_translate.py)
- Create: `apps/backend/src/english_learning_api/domain/translate/helpers/` (move _parse, _select if needed)
- Create: `apps/backend/src/english_learning_api/domain/translate/__init__.py` (re-export + `__all__`)
- Modify: `apps/backend/src/english_learning_api/domain/transcript.py` → move types into `domain/translate/models.py` or keep as leaf
- Update: imports in application, api, tests

**Interfaces:**
- Produces: `domain.translate` package with `__all__` re-exporting `ServiceTranslate`, `TranslateInput`, `TranslateOutput`, ports. Callers import from package, not submodules.

- [ ] **Step 1: Create new files** with moved content.
- [ ] **Step 2: Update `__init__.py`** with `__all__`.
- [ ] **Step 3: Update imports** in application, api, tests, infra.
- [ ] **Step 4: Remove old files** (`service_translate.py`, `_parse.py`, `_select.py` if moved).
- [ ] **Step 5: Run `make check`** — expect PASS.
- [ ] **Step 6: Commit**.

### Task 6: Restructure `domain/ytdlp/` to guide layout

Same pattern as Task 5. Create `models.py`, `ports.py`, `service.py`, `helpers/`, `__init__.py` with `__all__`. Update imports. Run make check. Commit.

### Task 7: Restructure `domain/voice/` and `domain/xray/` to guide layout

Same pattern. Create `models.py`, `ports.py` (move ai_ports content or re-export), `service.py`, `helpers/`, `__init__.py` with `__all__`. Note: `ai_ports.py` becomes `domain/ai_ports.py` leaf (keep as-is, it's already a leaf). Update imports. Run make check. Commit.

### Task 8: Restructure `infra/` into per-system folders

**Files:**
- Create: `apps/backend/src/english_learning_api/infra/db/` (move db.py, models.py, crud/)
- Create: `apps/backend/src/english_learning_api/infra/tts/` (move tts_http.py)
- Create: `apps/backend/src/english_learning_api/infra/llm/` (move llm_http.py)
- Create: `apps/backend/src/english_learning_api/infra/translate/` (move translate_gtx.py)
- Create: `apps/backend/src/english_learning_api/infra/ytdlp/` (move ytdlp_download.py)
- Create: `apps/backend/src/english_learning_api/infra/ipa/` (move ipa_g2p.py)
- Create: `apps/backend/src/english_learning_api/infra/audio/` (move audio_store.py, retention_job.py)
- Create: `apps/backend/src/english_learning_api/infra/memory/` (move memory_sqlite.py)
- Each folder: `__init__.py` with `__all__`, `errors.py` with `<System>ApiError`.

**Interfaces:** Adapter classes implement Ports from domain. Import only domain models and ports, never service.py.

- [ ] **Step 1: Create folder structure** with `__init__.py` and `errors.py` for each.
- [ ] **Step 2: Move adapters** into their folders, update imports.
- [ ] **Step 3: Update all imports** across application, api, tests.
- [ ] **Step 4: Run `make check`** — expect PASS.
- [ ] **Step 5: Commit**.

### Task 9: Restructure `api/` — app factory, routers/v1, models, helpers

**Files:**
- Create: `apps/backend/src/english_learning_api/api/app.py` (factory, lifespan, composition root call)
- Create: `apps/backend/src/english_learning_api/api/routers/v1/` (move routers)
- Create: `apps/backend/src/english_learning_api/api/models/` (request/response schemas)
- Create: `apps/backend/src/english_learning_api/api/helpers/exception_handler.py`
- Modify: `apps/backend/src/english_learning_api/api/main.py` → thin entry point importing app factory
- Update: imports in tests

**Interfaces:** `api` calls only `application`. Exception mapping centralized.

- [ ] **Step 1: Create app factory** in `api/app.py` using `shared/dependencies.py`.
- [ ] **Step 2: Move routers** to `routers/v1/`, add versioned paths `/api/v1/...`.
- [ ] **Step 3: Create exception handler** in `helpers/exception_handler.py`.
- [ ] **Step 4: Update main.py** to import app factory.
- [ ] **Step 5: Update test imports** and paths.
- [ ] **Step 6: Run `make check`** — expect PASS.
- [ ] **Step 7: Commit**.

### Task 10: Restructure `application/` — one use case per file, `<name>_application.py`

**Files:**
- Rename: `application_translate.py` → `application/translate_application.py`
- Rename: `application_ytdlp.py` → `application/ytdlp_application.py`
- Rename: `application_voice.py` → `application/voice_application.py`
- Rename: `application_xray.py` → `application/xray_application.py`
- Update: imports in api, tests

**Interfaces:** Same as before, just renamed files.

- [ ] **Step 1: Rename files** and update `__init__.py`.
- [ ] **Step 2: Update imports** across api, tests.
- [ ] **Step 3: Run `make check`** — expect PASS.
- [ ] **Step 4: Commit**.

### Task 11: Restructure `libs/db/` per §4

**Files:**
- Modify: `libs/db/` → follow §4: `src/db/` with `__init__.py` (`__all__`), `service.py`, `datatypes.py`, `exceptions.py`, `settings.py`, `tests/`.

**Interfaces:** `from db import ...` still works (public surface only).

- [ ] **Step 1: Restructure** `libs/db/` to §4 layout.
- [ ] **Step 2: Update `__init__.py`** with `__all__` re-exports.
- [ ] **Step 3: Move models** to `datatypes.py` or keep in `models.py` (guide says `datatypes.py`).
- [ ] **Step 4: Update imports** in `infra/db/`, tests.
- [ ] **Step 5: Run `make check`** — expect PASS.
- [ ] **Step 6: Commit**.

### Task 12: Fill in `shared/dependencies.py` composition root

**Files:**
- Modify: `shared/dependencies.py` — add factories for all applications (ytdlp, translate, voice, xray).

**Interfaces:** `get_<name>_application(settings) -> <Name>Application`.

- [ ] **Step 1: Add factories** — build infra → inject into domain → inject domain into application.
- [ ] **Step 2: Update `api/app.py`** to use factories.
- [ ] **Step 3: Run `make check`** — expect PASS.
- [ ] **Step 4: Commit**.

### Task 13: Move `context.py` into `domain/voice/helpers/` or `application/`

**Files:**
- Move: `domain/voice/context.py` → `domain/voice/helpers/context.py` (or `application/voice_context.py`).
- Update: imports.

**Interfaces:** `ContextWindow` still importable from `domain.voice` (re-exported).

- [ ] **Step 1: Move file** and update `__init__.py` re-export.
- [ ] **Step 2: Update imports** in application, tests.
- [ ] **Step 3: Run `make check`** — expect PASS.
- [ ] **Step 4: Commit**.

### Task 14: Update `AGENTS.md`, `init.sh`, `progress.md`, `feature_list.json` per harness.md

**Files:**
- Modify: `AGENTS.md` — ≤100 lines, map only, reference conventions.md + clean-archiecture.md + harness.md.
- Modify: `init.sh` — add make check, smoke test.
- Create: `progress.md` — current verified state.
- Create: `feature_list.json` — feature list with verification + status.

**Interfaces:** none.

- [ ] **Step 1: Rewrite AGENTS.md** per harness.md §9.1.
- [ ] **Step 2: Update init.sh** per harness.md §9.4.
- [ ] **Step 3: Create progress.md** per harness.md §9.3.
- [ ] **Step 4: Create feature_list.json** per harness.md §9.2.
- [ ] **Step 5: Run `make check`** — expect PASS.
- [ ] **Step 6: Commit**.

### Task 15: Final verification + docs update

**Files:**
- Modify: `docs/monorepo-map.md` — update layer rules, directory layout.
- Modify: `README.md` — update if needed.

**Interfaces:** none.

- [ ] **Step 1: Run `make check`** — expect PASS.
- [ ] **Step 2: Run Fresh Session Test** (harness.md §10) — answer 5 questions from repo alone.
- [ ] **Step 3: Update docs**.
- [ ] **Step 4: Commit**.

---

## Execution notes

- Incremental: each task keeps `make check` green.
- Task 1 (conventions) must land before Task 2 (import lint) since the lint test encodes the new rules.
- Task 3 (shared layer) must land before Task 4 (rename share → infra, since infra needs shared/exception and shared/settings).
- Task 4 (rename) must land before Task 8 (infra folders, since they move from share/).
- Tasks 5-7 (domain restructure) can be done in any order but sequentially to keep tests green.
- Task 9 (api restructure) depends on Task 12 (composition root).
- Task 11 (libs/db restructure) is independent.
- Task 14 (harness) is independent and can be done anytime.

## Proportion note

This plan is ~15 tasks. The spec (clean-archiecture.md) is ~400 lines. The plan is proportionate: each task is a mechanical move + import update + test update, not a code rewrite. No function bodies are transcribed; only file moves and interface signatures are specified.