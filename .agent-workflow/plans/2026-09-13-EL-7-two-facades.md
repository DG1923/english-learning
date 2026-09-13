# EL-7-two-facades Implementation Plan

> For agentic workers: execute task-by-task via gsuper **gsuper-implement**. Steps use `- [ ]`.  
> Style: **expand → rewire → contract**; each task ends with `uv run python -m pytest -q` GREEN.

**Goal:** API → `application/ytdlp` + `application/translate` only; caption recipe in `domain/ytdlp.fetch_sentences`; cache get/set in `share`; EN-only = miss.  
**Architecture:** 2 domain + 2 application façades per `.agent-workflow/conventions.md`.  
**Tech Stack:** Existing FastAPI / SQLAlchemy / pytest; no new deps.

## Global Constraints

- Domain `fetch_sentences(video_id)` — no `cached=` arg
- Application does not import `parse_*` / `select_*` / `download_*`
- API does not import `domain` or yt-dlp/gtx modules
- Keep HTTP contracts; soft ~500 LOC / task

## Target layout

```text
domain/
  transcript.py                 # leaf types (keep)
  ytdlp/
    __init__.py                 # fetch_sentences (public)
    settings.py                 # SentenceLimits (moved)
    _parse.py / _select.py …    # private internals (or submodules)
  translate/                    # keep; ensure one public entry

application/
  ytdlp.py                      # get_transcript façade + cache policy
  translate.py                  # translate façade (merge translate_sentence + wiring)
  # remove: get_transcript.py, yt_dlp_subtitles.py as public homes
  translate_gtx.py              # IO adapter OK (wired only from application/translate)
  translate_cache.py            # optional; or use share directly from façade

share/                          # unchanged schema — get/set only
```

## File map

| From | To |
|------|-----|
| `application/yt_dlp_subtitles.py` + recipe in `get_transcript` + `domain/subtitle_parse` + `domain/track_select` | `domain/ytdlp/` |
| `application/get_transcript.py` | `application/ytdlp.py` (thin) |
| `application/translate_sentence.py` (+ gtx/cache wiring) | `application/translate.py` |
| `api/routers/transcripts.py`, `translate.py` | import application façades only |
| Tests | rewire imports; add cache-policy + api-import tests |

---

### Task 1: `domain/ytdlp.fetch_sentences` (expand)

**Blocked by:** None

**Files:**
- Create: `domain/ytdlp/settings.py` (from subtitle_parse settings)
- Create: `domain/ytdlp/__init__.py` with `fetch_sentences`
- Move internals from `yt_dlp_subtitles`, `subtitle_parse`, `track_select` under `domain/ytdlp/` (private modules)
- Keep temporary re-exports from old paths until Task 2–3 rewire

**Interfaces:**

```python
def fetch_sentences(
    video_id: str,
    *,
    runner: Runner | None = None,
    limits: SentenceLimits | None = None,
) -> list[Sentence]:
    """YouTube captions → timed sentences. No cache argument."""
```

- [x] **Step 1:** Move code into `domain/ytdlp`; public `fetch_sentences` runs full recipe
- [x] **Step 2:** Unit tests call `domain.ytdlp.fetch_sentences` with mocks (ex-get_transcript fetch tests)
- [x] **Step 3:** GREEN — `uv run python -m pytest tests/test_get_transcript.py tests/test_subtitle_parse.py tests/test_track_select.py tests/test_json3_words.py -q`

---

### Task 2: `application/ytdlp` cache policy façade

**Blocked by:** Task 1

**Files:**
- Create: `application/ytdlp.py`
- Modify: `api/routers/transcripts.py` → `from application.ytdlp import get_transcript, …`
- Delete/shim: `application/get_transcript.py`

**Interfaces:**

```python
def get_transcript(video_id, *, session_factory, runner=..., fetcher=None) -> list[Sentence]:
    cached = load_cached_sentences(...)
    if cached is not None and any(s.vi for s in cached):
        return cached
    # miss or EN-only
    fetch = fetcher or (lambda vid: fetch_sentences(vid, runner=runner))
    sentences = fetch(video_id)
    save_sentences(..., sentences)
    return sentences
```

- [x] **Step 1:** Test EN-only cache → fetcher called; VI hit → fetcher not called
- [x] **Step 2:** Implement façade; rewire API; GREEN
- [x] **Step 3:** Ensure `application/ytdlp.py` imports only `domain.ytdlp.fetch_sentences` (not parse/select/download)

---

### Task 3: `application/translate` façade + API cleanup

**Blocked by:** None (can parallel Task 1–2 after domain.translate exists)

**Files:**
- Create/rename: `application/translate.py` (from `translate_sentence` + defaults)
- Modify: `api/routers/translate.py` — no `GtxTranslatorAdapter` / `domain` imports; only application
- Re-export errors needed by API from application if required

- [x] **Step 1:** API imports only `application.translate`
- [x] **Step 2:** Existing translate tests GREEN
- [x] **Step 3:** Add/assert grep-style test or comment checklist: routers free of `domain.` and `yt_dlp` / `translate_gtx`

---

### Task 4: Contract — delete shims + conventions

**Blocked by:** Task 1–3

**Files:**
- Delete: `application/yt_dlp_subtitles.py`, `application/get_transcript.py` (if shim), top-level `domain/subtitle_parse`, `domain/track_select` if fully folded
- Modify: `.agent-workflow/conventions.md` migration note → **Aligned EL-7**
- Grep: no `application.subtitle_parse`, `domain.track_select` as public composition

- [x] **Step 1:** Grep clean
- [x] **Step 2:** Full `uv run python -m pytest -q` GREEN
- [x] **Step 3:** Conventions note updated

---

## Self-review

- Spec Done when covered by Tasks 1–4
- No cache-into-domain; EN-only = miss
- No FE / cache redesign / share rename
