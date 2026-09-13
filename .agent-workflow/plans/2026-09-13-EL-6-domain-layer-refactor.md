# EL-6-domain-layer-refactor Implementation Plan

**Status (implement):** Verified 2026-09-13 — backend pytest 27 passed; layers aligned with conventions.

> For agentic workers: execute task-by-task via gsuper **gsuper-implement**. Steps use `- [ ]`.  
> Style: **expand → rewire → contract**; each task ends with `uv run python -m pytest -q` GREEN.

**Goal:** Align backend with `.agent-workflow/conventions.md` — logic in `domain`, orchestration in `application`.  
**Architecture:** Leaf types → domain features → application use cases + IO adapters → api.  
**Tech Stack:** Existing FastAPI/SQLAlchemy/pytest; no new runtime deps.

## Global Constraints

- No HTTP/schema behavior change
- Domain never imports `share.db` / FastAPI / sibling domain features
- Soft ~500 LOC intentional diff per task
- Keep temporary re-exports only until rewire done

## Target layout

```text
domain/
  transcript.py                 # leaf: Cue, Sentence, TimedWord, SubTrack
  subtitle_parse/
    __init__.py                 # public: parse_*, group_*, align_*, …
    settings.py                 # SentenceLimits
  track_select/
    __init__.py                 # select_en_track, select_vi_track
  translate/
    __init__.py                 # TranslateError, Translator, text_cache_key, translate_en_to_vi
    # no Gtx / no SQLAlchemy

application/
  yt_dlp_subtitles.py           # IO adapter (stays)
  translate_gtx.py              # GtxTranslatorAdapter
  translate_cache.py            # SQLAlchemy TranslationCache adapter
  get_transcript.py             # orchestrator only
  translate_sentence.py         # orchestrator: cache + translator + update sentence.vi
```

## File map (moves)

| From | To |
|------|-----|
| `application/subtitle_parse.py` | `domain/subtitle_parse/` |
| `application/track_select.py` | `domain/track_select/` |
| `application/translate.py` (split) | `domain/translate/` + `application/translate_gtx.py` + cache adapter + use case |
| `application/get_transcript.py` | thin; imports domain |
| `application/yt_dlp_subtitles.py` | stay (IO) |

---

### Task 1: Move `track_select` → domain (expand + rewire + contract)

**Blocked by:** None

**Files:**
- Create: `domain/track_select/__init__.py`
- Modify: callers (`get_transcript`, tests)
- Delete: `application/track_select.py` after rewire

- [ ] **Step 1:** Move functions; `application/track_select.py` re-exports from domain (expand)
- [ ] **Step 2:** Point tests + `get_transcript` at domain; GREEN
- [ ] **Step 3:** Delete application shim (contract); GREEN

---

### Task 2: Move `subtitle_parse` → domain + `SentenceLimits` settings

**Blocked by:** Task 1 (optional; can parallel if careful)

**Files:**
- Create: `domain/subtitle_parse/settings.py`, `__init__.py`
- Modify: `get_transcript` to call domain with defaults / YAML once
- Move tests imports

- [ ] **Step 1:** Extract `SentenceLimits`; `group_words_to_sentences(..., limits=None)` resolves `limits or SentenceLimits()`
- [ ] **Step 2:** Move module to domain; shim from application; GREEN
- [ ] **Step 3:** Rewire callers; remove shim; GREEN
- [ ] **Step 4:** `get_transcript` stops calling `transcript_limits()` deep inside parse — pass limits at orchestration edge or use domain defaults

---

### Task 3: Split translate — domain core vs application IO

**Blocked by:** None (can parallel Task 1–2)

**Files:**
- Create: `domain/translate/__init__.py` (Protocol, errors, cache key, `translate_en_to_vi` with cache Protocol)
- Create: `application/translate_gtx.py`, `application/translate_cache.py`, `application/translate_sentence.py`
- Modify: `api/routers/translate.py`
- Update: `tests/test_translate.py`

```python
# domain seam
class TranslationCache(Protocol):
    def get(self, key: str) -> str | None: ...
    def set(self, key: str, *, source: str, target: str, text_en: str, text_vi: str) -> None: ...

def translate_en_to_vi(text, *, cache: TranslationCache, translator: Translator, ...) -> str: ...
```

- [ ] **Step 1:** Introduce Protocol + move pure logic; keep old module as facade
- [ ] **Step 2:** Adapters + router use case; GREEN
- [ ] **Step 3:** Remove old `application/translate.py`; GREEN

---

### Task 4: Thin `get_transcript` orchestrator

**Blocked by:** Task 1–2

**Files:**
- Modify: `application/get_transcript.py` only wires domain + `yt_dlp_subtitles` + `share.db`
- Ensure no parse/select algorithms remain inline beyond glue

- [ ] **Step 1:** Audit file — only orchestration left
- [ ] **Step 2:** pytest `test_get_transcript` + full suite GREEN

---

### Task 5: Contract cleanup + conventions note

**Blocked by:** Task 1–4

- [ ] **Step 1:** No leftover shims; grep `application.subtitle_parse` / `application.track_select` / old translate = empty
- [ ] **Step 2:** Update `.agent-workflow/conventions.md` migration note → “aligned”
- [ ] **Step 3:** Full pytest + note memory verify

---

## Self-review

- Spec Done when covered by Tasks 1–5
- No FE / no API change
- Soft LOC: each task is one capability move
