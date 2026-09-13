# EL-8-clean-layers Implementation Plan

> For agentic workers: execute task-by-task via gsuper **gsuper-implement**. Steps use `- [ ]`.  
> Style: **expand → rewire → contract**; each task ends GREEN. Commits only if the user asked.

**Goal:** Live backend matches EL-8: `api → Application* → Service*` + Protocol; SQL / gtx / yt-dlp IO in `share`. HTTP unchanged.  
**Architecture:** Port + inject. Sentence cache in `ApplicationYtdlp`. Domain does not import `share`. Composition root = `api/main.py`.  
**Tech Stack:** Existing FastAPI / SQLAlchemy / pytest / yt-dlp; no new deps.

## Global Constraints

- Domain never imports `english_learning_api.share` / FastAPI / SQLAlchemy / gtx `requests`
- Routers never import `share.db` or `domain.*`
- `GET /videos/{id}/transcript` and `POST /translate` JSON unchanged
- EN-only cached sentences = miss (keep EL-7 policy)
- Soft ~500 LOC / task; expand → rewire → contract
- `conventions.md` already rewritten this ticket — do not revert EL-7 adapter-at-application

## File map

| From (as-is) | To (EL-8) |
|--------------|-----------|
| `domain/ytdlp/_download.py` `YOUTUBE_ID_RE` | `domain/youtube_id.py` |
| `domain/translate/__init__.py` function | `domain/translate/ports.py` + `service_translate.py` |
| `application/translate_gtx.py` | `share/translate_gtx.py` |
| `application/translate_cache.py` + `share/db` translation helpers | `share/crud/translations.py` |
| `share/db.py` sentence helpers | `share/crud/sentences.py` |
| `application/translate.py` function | `application/application_translate.py` `ApplicationTranslate` |
| `domain/ytdlp/__init__.py` `fetch_sentences` + `_download` | `service_ytdlp.py` + `ports.py`; IO → `share/ytdlp_download.py` |
| `application/ytdlp.py` function | `application/application_ytdlp.py` `ApplicationYtdlp` |
| Routers `get_session_factory()` | `request.app.state.application_*` set in `main.py` |

```text
# After contract
application/   application_ytdlp.py, application_translate.py
domain/        youtube_id.py, ytdlp/service_ytdlp.py + ports.py, translate/service_translate.py + ports.py
share/         db.py (engine only), crud/sentences.py, crud/translations.py, translate_gtx.py, ytdlp_download.py
```

---

### Task 1: Leaf `YOUTUBE_ID_RE`

**Blocked by:** None

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/youtube_id.py`
- Modify: `domain/ytdlp/_download.py` (import leaf; delete local regex)
- Modify: `domain/ytdlp/__init__.py` (re-export from leaf)
- Modify: `application/ytdlp.py`, `application/translate.py` (import leaf, not `domain.ytdlp` from translate)
- Test: `apps/backend/tests/test_youtube_id.py` (new) + existing translate id tests

**Interfaces:**

```python
# domain/youtube_id.py
import re
YOUTUBE_ID_RE = re.compile(r"^[\w-]{11}$")
```

- Consumes: none
- Produces: `YOUTUBE_ID_RE` for application + `_download` + routers (via application re-export until Task 4)

- [ ] **Step 1: Write the failing test**

```python
# tests/test_youtube_id.py
from english_learning_api.application import translate as translate_mod
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE

def test_translate_module_does_not_import_domain_ytdlp() -> None:
    assert "domain.ytdlp" not in translate_mod.__file__ or True
    src = Path(translate_mod.__file__).read_text(encoding="utf-8")
    assert "domain.ytdlp" not in src
    assert YOUTUBE_ID_RE.match("dQw4w9WgXcQ")
    assert not YOUTUBE_ID_RE.match("nope")
```

- [ ] **Step 2: Run — expect RED**

Run: `cd apps/backend && uv run python -m pytest tests/test_youtube_id.py -v`  
Expected: FAIL (`domain.ytdlp` still in `application/translate.py`)

- [ ] **Step 3: Minimal implementation**

Create `youtube_id.py` with the same regex as `_download.py:16`. Point `_download`, `application/ytdlp.py`, `application/translate.py` at it. Keep `domain.ytdlp.YOUTUBE_ID_RE` as a one-line re-export so old tests keep importing.

- [ ] **Step 4: Run — expect GREEN**

Run: `uv run python -m pytest tests/test_youtube_id.py tests/test_translate.py tests/test_get_transcript.py -q`

- [ ] **Step 5: Commit** — skip unless the user asked

---

### Task 2: Translate vertical — `ServiceTranslate` + adapters in `share`

**Blocked by:** Task 1

**Files:**
- Create: `domain/translate/ports.py` (move `Translator`, `TranslationCache`, `TranslateError`, `text_cache_key`)
- Create: `domain/translate/service_translate.py` — class `ServiceTranslate`
- Create: `share/crud/__init__.py`, `share/crud/translations.py` (move `SqlAlchemyTranslationCache` + SQL helpers from `share/db.py`)
- Create: `share/translate_gtx.py` (move class from `application/translate_gtx.py`)
- Create: `application/application_translate.py` — class `ApplicationTranslate`
- Modify: `domain/translate/__init__.py` — re-export only
- Modify: `application/translate.py` — thin re-export `translate = ApplicationTranslate(...).translate` **or** delete after Task 4; keep shim calling the class until Task 4
- Modify: tests import `ServiceTranslate` / `share.crud.translations` / `share.translate_gtx`
- Delete after GREEN: `application/translate_gtx.py`, `application/translate_cache.py` (when no imports left)

**Interfaces:**

```python
@dataclass
class ServiceTranslate:
    translator: Translator
    cache: TranslationCache

    def translate_en_to_vi(
        self, text: str, *, max_chars: int = 2000, source: str = "en", target: str = "vi"
    ) -> str: ...

@dataclass
class ApplicationTranslate:
    session_factory: sessionmaker[Session]

    def translate(
        self,
        text: str,
        *,
        translator: Translator | None = None,
        source: str = "en",
        target: str = "vi",
        video_id: str | None = None,
        sentence_id: str | None = None,
    ) -> str: ...
```

`ApplicationTranslate.translate` opens a session, `ServiceTranslate(translator or GtxTranslator(), SqlAlchemyTranslationCache(session)).translate_en_to_vi(...)`, then `update_sentence_vi` via `share.crud.sentences` **if that module exists**; until Task 4 keep calling `share.db.update_sentence_vi`.

- Consumes: Task 1 `YOUTUBE_ID_RE` from `domain.youtube_id`
- Produces: `ServiceTranslate`, `ApplicationTranslate`, `GtxTranslator` in `share`

- [ ] **Step 1: Write the failing test**

```python
def test_service_translate_uses_ports_not_sqlalchemy() -> None:
    hits: dict[str, str] = {}

    class MemCache:
        def get(self, key: str) -> str | None:
            return hits.get(key)
        def set(self, key: str, *, source: str, target: str, text_en: str, text_vi: str) -> None:
            hits[key] = text_vi

    class Once:
        def translate(self, text: str, *, source: str, target: str) -> str:
            return "VI"

    svc = ServiceTranslate(translator=Once(), cache=MemCache())
    assert svc.translate_en_to_vi("Hello") == "VI"
    assert svc.translate_en_to_vi("Hello") == "VI"
```

Also add: `inspect.getsource(ServiceTranslate)` has no `share` / `requests`.

- [ ] **Step 2: Run — expect RED**

Run: `uv run python -m pytest tests/test_translate.py::test_service_translate_uses_ports_not_sqlalchemy -v`  
Expected: FAIL (class missing)

- [ ] **Step 3: Minimal implementation**

Move Protocol + `translate_en_to_vi` body into `ServiceTranslate.translate_en_to_vi`. Move gtx + SQL cache class to `share`. `ApplicationTranslate` wires them. Keep `application/translate.py` as:

```python
def translate(text: str, *, session_factory, **kw) -> str:
    return ApplicationTranslate(session_factory=session_factory).translate(text, **kw)
```

Rewire `test_translate.py` imports. Do not change HTTP tests’ URLs.

- [ ] **Step 4: Run — expect GREEN**

Run: `uv run python -m pytest tests/test_translate.py -q`

- [ ] **Step 5: Commit** — skip unless asked

---

### Task 3: `CaptionFetcher` + `ServiceYtdlp` + yt-dlp IO in `share`

**Blocked by:** Task 1

**Files:**
- Create: `domain/ytdlp/ports.py` — `CaptionFetcher` Protocol
- Create: `domain/ytdlp/service_ytdlp.py` — class `ServiceYtdlp` (move `fetch_sentences` body; call `self.fetcher.*` instead of `_download.*`)
- Create: `share/ytdlp_download.py` — move `_download.py` functions; import `YOUTUBE_ID_RE` from leaf
- Modify: `domain/ytdlp/__init__.py` — `fetch_sentences` shim: `ServiceYtdlp(fetcher=YtdlpCaptionFetcher()).fetch_sentences(...)` (shim gone in Task 5)
- Modify: tests that import `domain.ytdlp._download` / `fetch_json3_url` → `share.ytdlp_download`
- Delete after callers gone: `domain/ytdlp/_download.py`

**Interfaces:**

```python
class CaptionFetcher(Protocol):
    def list_subtitle_tracks(self, video_id: str) -> list[SubTrack]: ...
    def download_subtitle_json3(
        self, video_id: str, lang: str, *, is_auto: bool, json3_url: str | None = None
    ) -> str | None: ...
    def download_subtitle_json3_many(
        self,
        video_id: str,
        langs: list[str],
        *,
        is_auto: bool,
        url_by_lang: dict[str, str],
    ) -> dict[str, str]: ...
    def download_subtitle_vtt(self, video_id: str, lang: str, *, is_auto: bool) -> str: ...

@dataclass
class ServiceYtdlp:
    fetcher: CaptionFetcher
    limits: SentenceLimits | None = None

    def fetch_sentences(self, video_id: str) -> list[Sentence]: ...
```

`YtdlpCaptionFetcher` in `share/ytdlp_download.py` holds `runner: Runner = default_runner` and delegates to the moved functions. Keep `NoEnglishSubtitlesError` in **domain** (not share).

- Consumes: leaf `YOUTUBE_ID_RE`, `_parse` / `_select` unchanged
- Produces: `ServiceYtdlp`, `CaptionFetcher`, `YtdlpCaptionFetcher`

- [ ] **Step 1: Write the failing test**

```python
def test_service_ytdlp_uses_fetcher_not_subprocess() -> None:
    class FakeFetcher:
        def list_subtitle_tracks(self, video_id: str) -> list:
            return []  # no EN
        def download_subtitle_json3(self, *a, **k) -> None:
            raise AssertionError("no download")
        def download_subtitle_json3_many(self, *a, **k) -> dict:
            return {}
        def download_subtitle_vtt(self, *a, **k) -> str:
            raise AssertionError("no download")

    with pytest.raises(NoEnglishSubtitlesError):
        ServiceYtdlp(fetcher=FakeFetcher()).fetch_sentences("dQw4w9WgXcQ")
```

Plus: `inspect.getsource(ServiceYtdlp)` has no `subprocess` / `yt_dlp`.

- [ ] **Step 2: Run — expect RED**

Run: `uv run python -m pytest tests/test_get_transcript.py::test_service_ytdlp_uses_fetcher_not_subprocess -v`  
Expected: FAIL (`ServiceYtdlp` missing)

- [ ] **Step 3: Minimal implementation**

Move `_download.py` → `share/ytdlp_download.py`. `ServiceYtdlp.fetch_sentences` = current `__init__.py` recipe with `_download` replaced by `self.fetcher`. Default shim in `__init__.py` for `fetch_sentences(video_id, runner=...)` builds `YtdlpCaptionFetcher(runner=runner)` so existing tests stay GREEN.

- [ ] **Step 4: Run — expect GREEN**

Run: `uv run python -m pytest tests/test_get_transcript.py tests/test_fetch_json3_url.py tests/test_track_select.py tests/test_subtitle_parse.py tests/test_json3_words.py tests/test_sentence_split.py -q`

- [ ] **Step 5: Commit** — skip unless asked

---

### Task 4: `ApplicationYtdlp` + `share/crud/sentences` + composition root

**Blocked by:** Task 2, Task 3

**Files:**
- Create: `share/crud/sentences.py` — `load` / `save` / `update_vi` (move from `share/db.py`)
- Create: `application/application_ytdlp.py` — class `ApplicationYtdlp`
- Modify: `share/db.py` — keep `get_engine`, `get_session_factory`, `init_db_schema`, `reset_db_engine_for_tests` only
- Modify: `api/main.py` — after `init_db_schema()`, set `app.state.application_ytdlp` and `app.state.application_translate`
- Modify: `api/routers/transcripts.py`, `translate.py` — `Request.app.state…`; drop `share.db` imports; validate id via `domain.youtube_id` **is forbidden** — re-export `YOUTUBE_ID_RE` from `application.application_ytdlp` / `application_translate`
- Modify: `application/ytdlp.py` shim `get_transcript` → `ApplicationYtdlp(...).get_transcript` until Task 5
- Test: rewire `test_get_transcript.py` to `ApplicationYtdlp.get_transcript`

**Interfaces:**

```python
@dataclass
class ApplicationYtdlp:
    session_factory: sessionmaker[Session]

    def get_transcript(
        self,
        video_id: str,
        *,
        fetcher: Callable[[str], list[Sentence]] | None = None,
    ) -> list[Sentence]: ...
```

Policy unchanged: load → if any `vi` return; else `ServiceYtdlp(YtdlpCaptionFetcher()).fetch_sentences` (or injected `fetcher`) → save.

```python
# api/main.py
def create_app() -> FastAPI:
    init_db_schema()
    factory = get_session_factory()
    app = FastAPI(...)
    app.state.application_ytdlp = ApplicationYtdlp(session_factory=factory)
    app.state.application_translate = ApplicationTranslate(session_factory=factory)
    ...
```

```python
# routers/transcripts.py — no share.db
def read_transcript(request: Request, video_id: str) -> TranscriptOut:
    sentences = request.app.state.application_ytdlp.get_transcript(video_id)
```

- [ ] **Step 1: Write the failing test**

```python
def test_application_ytdlp_en_only_calls_service() -> None:
    # same as test_cache_en_only_refetches but ApplicationYtdlp.get_transcript
    ...

def test_routers_do_not_import_share_db() -> None:
    for path in routers_dir.glob("*.py"):
        src = path.read_text(encoding="utf-8")
        assert "share.db" not in src
        assert "english_learning_api.domain" not in src
```

- [ ] **Step 2: Run — expect RED**

Run: `uv run python -m pytest tests/test_get_transcript.py::test_application_ytdlp_en_only_calls_service tests/test_translate.py::test_routers_do_not_import_share_db -v`  
Expected: FAIL (routers still import `share.db`)

- [ ] **Step 3: Minimal implementation**

Move sentence SQL to `share/crud/sentences.py`. `ApplicationYtdlp` uses it. Wire `app.state` in `create_app`. Routers read state only.

- [ ] **Step 4: Run — expect GREEN**

Run: `uv run python -m pytest tests/test_get_transcript.py tests/test_translate.py tests/test_health.py -q`

- [ ] **Step 5: Commit** — skip unless asked

---

### Task 5: Contract + contract old modules

**Blocked by:** Task 4

**Files:**
- Create or extend: `tests/test_layer_imports.py`
- Delete shims when unused: `application/ytdlp.py`, `application/translate.py`, `domain/ytdlp/_download.py`, `application/translate_gtx.py`, `application/translate_cache.py`
- Modify: `__init__.py` re-exports if still needed for tests; prefer tests import `Service*` / `Application*`
- Test: full backend pytest

**Interfaces:** none new

- [ ] **Step 1: Write the failing test**

```python
def test_domain_package_does_not_import_share() -> None:
    root = Path("src/english_learning_api/domain")
    for path in root.rglob("*.py"):
        src = path.read_text(encoding="utf-8")
        assert "english_learning_api.share" not in src

def test_application_has_no_gtx_or_download_modules() -> None:
    app = Path("src/english_learning_api/application")
    names = {p.name for p in app.glob("*.py")}
    assert "translate_gtx.py" not in names
    assert "translate_cache.py" not in names
    assert "ytdlp.py" not in names  # after shim deleted
```

- [ ] **Step 2: Run — expect RED** if shims/files remain

Run: `uv run python -m pytest tests/test_layer_imports.py -v`

- [ ] **Step 3: Minimal implementation**

Delete leftover files; fix last imports. `inspect` test on `application_ytdlp.py`: no `parse_` / `select_` / `download_subtitle`.

- [ ] **Step 4: Run — expect GREEN**

Run: `cd apps/backend && uv run python -m pytest -q`  
Expected: all passed; same HTTP paths/shapes

- [ ] **Step 5: Commit** — skip unless asked

---

## Spec coverage

| Done when | Task |
|-----------|------|
| `conventions.md` EL-8 | Already on disk — do not revert |
| `Application*` wire + sentence cache in ApplicationYtdlp | 2, 4 |
| `Service*` + IO in `share` | 2, 3 |
| Domain no `share`; api no `share.db` / `domain` | 4, 5 |
| `YOUTUBE_ID_RE` not via translate → ytdlp | 1 |
| Pytest green; HTTP unchanged | 5 |
| Security/Perf (subprocess in share; no extra IO) | 3, 4 |

## Self-review

- No TBD steps; interfaces named across tasks
- Task 2 may still call `share.db.update_sentence_vi` until Task 4 moves sentences — allowed expand
- Task 3 shim `fetch_sentences` stays until Task 5
- Learn pack already exists (`gsuper-pack-english-learning-el-8-clean-layers.md`) — do not regenerate unless asked
