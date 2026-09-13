# EL-2-youtube-transcripts Implementation Plan

**Status (implement):** Verified 2026-09-13 — backend pytest 9 passed; web vitest 3 + build OK; alembic stamped 0002_transcripts.

> For agentic workers: execute task-by-task via gsuper **gsuper-implement**. Steps use `- [ ]`.

**Goal:** Timed EN (+ optional VI) sentences from YouTube via yt-dlp, cached by YouTube `video_id`, wired into shadowing UI seek/highlight.  
**Architecture:** FastAPI application service (yt-dlp + parse + cache) → API; FE consumes and drives IFrame API.  
**Tech Stack:** Python/uv/FastAPI/Alembic/SQLAlchemy; yt-dlp CLI; Vite React existing shadowing UI.

## Global Constraints

- `video_id` = YouTube id only
- yt-dlp subprocess, argv list, `--skip-download`
- EN: manual → auto; no EN → error
- VI optional from tracks; no MT
- Every sentence has `startMs` / `endMs`
- Cache by `video_id`

## File map

| Path | Responsibility |
|------|----------------|
| `apps/backend/src/.../domain/transcript.py` | `Sentence`, track preference types |
| `apps/backend/src/.../application/subtitle_parse.py` | VTT/SRT → cues → sentences |
| `apps/backend/src/.../application/yt_dlp_subtitles.py` | list/download via subprocess |
| `apps/backend/src/.../application/get_transcript.py` | cache-or-fetch use case |
| `apps/backend/src/.../api/routers/transcripts.py` | HTTP API |
| `apps/backend/alembic/versions/*_transcripts.py` | `videos`, `sentences` tables |
| `apps/backend/tests/fixtures/*.vtt` | parse fixtures |
| `apps/backend/tests/test_subtitle_parse.py` | parse/merge seams |
| `apps/backend/tests/test_track_select.py` | EN preference |
| `apps/backend/tests/test_get_transcript.py` | cache vs yt-dlp mock |
| `apps/web/src/features/shadowing/types.ts` | add `startMs`/`endMs` |
| `apps/web/src/features/shadowing/*` | fetch API, seek, highlight |
| `README.md` | note: install `yt-dlp` on PATH |

---

### Task 1: Parse VTT/SRT → timed sentences (TDD)

**Blocked by:** None

**Files:**
- Create: `apps/backend/src/english_learning_api/domain/transcript.py`
- Create: `apps/backend/src/english_learning_api/application/subtitle_parse.py`
- Create: `apps/backend/tests/fixtures/sample_en.vtt`
- Create: `apps/backend/tests/test_subtitle_parse.py`

**Interfaces:**

```python
@dataclass(frozen=True)
class Cue:
    start_ms: int
    end_ms: int
    text: str

@dataclass(frozen=True)
class Sentence:
    start_ms: int
    end_ms: int
    en: str
    vi: str | None = None

def parse_vtt(content: str) -> list[Cue]: ...
def merge_cues_to_sentences(cues: list[Cue]) -> list[Sentence]: ...
```

- [ ] **Step 1:** Write failing tests (timestamps + text; merge keeps start of first / end of last cue in sentence)
- [ ] **Step 2:** RED — `uv run python -m pytest tests/test_subtitle_parse.py -v`
- [ ] **Step 3:** Implement parse + merge (split on `.?!` or gap threshold documented in code)
- [ ] **Step 4:** GREEN

---

### Task 2: Select EN track preference (TDD)

**Blocked by:** None

**Files:**
- Create: `apps/backend/src/english_learning_api/application/track_select.py`
- Create: `apps/backend/tests/test_track_select.py`

**Interfaces:**

```python
@dataclass(frozen=True)
class SubTrack:
    lang: str          # e.g. en, en-US, a.en
    is_auto: bool

def select_en_track(tracks: list[SubTrack]) -> SubTrack | None:
    """Prefer non-auto en* then auto en*; else None."""
```

- [ ] **Step 1–4:** test manual beats auto; missing EN → None; GREEN

---

### Task 3: DB cache + get_transcript use case (mock yt-dlp)

**Blocked by:** Task 1, Task 2

**Files:**
- Create: Alembic migration `videos(video_id PK)`, `sentences(...)`
- Create: `application/yt_dlp_subtitles.py` (subprocess; injectable runner for tests)
- Create: `application/get_transcript.py`
- Create: `api/routers/transcripts.py` — e.g. `GET /videos/{video_id}/transcript`
- Create: `tests/test_get_transcript.py`
- Modify: `api/main.py` — include router; CORS already OK

**Interfaces:**

```python
def get_transcript(video_id: str, *, runner=...) -> list[Sentence]:
    """Cache hit → DB; else yt-dlp → parse → store → return."""
```

Response JSON:

```json
{
  "video_id": "CWNU2rezMPE",
  "sentences": [
    { "id": "1", "en": "...", "vi": null, "startMs": 0, "endMs": 3200 }
  ]
}
```

- [ ] **Step 1:** Test cache hit never calls runner
- [ ] **Step 2:** Test miss calls runner once, persists, second call cache
- [ ] **Step 3:** Test no EN track → 404/422 with clear message
- [ ] **Step 4:** Wire router + migration; `alembic upgrade head`

---

### Task 4: FE real transcript + seek/highlight

**Blocked by:** Task 3

**Files:**
- Modify: `types.ts`, `TranscriptPane.tsx`, `VideoPane.tsx`, `ShadowingPage.tsx`
- Create: `apps/web/src/features/shadowing/api.ts` — fetch transcript via `/api/videos/:id/transcript`
- Drop demo-only path when API succeeds; keep short fallback message on error

**Interfaces:**
- YouTube IFrame API: `onStateChange` / `onReady`; `seekTo(startMs/1000)`; poll or listen for `currentTime` → set `activeId`

- [ ] **Step 1:** Extend `Sentence` with `startMs`/`endMs`
- [ ] **Step 2:** After Load, fetch transcript by `video_id`
- [ ] **Step 3:** Click sentence → seek
- [ ] **Step 4:** Highlight active by time within `[startMs, endMs)`
- [ ] **Step 5:** `pnpm test` + `pnpm build`; manual smoke with yt-dlp installed

---

### Task 5: Docs / ops

**Blocked by:** Task 3

**Files:**
- Modify: `README.md` — install yt-dlp; first-fetch latency note

- [ ] Document `yt-dlp` on PATH for backend host

---

## Spec coverage

| Done when | Task |
|-----------|------|
| Timed sentences API | 1–3 |
| EN manual→auto | 2–3 |
| VI optional | 3 |
| Cache by video_id | 3 |
| FE seek/highlight | 4 |
| Security argv + cleanup | 3 |
| Docs | 5 |

## Self-review
- No MT/ASR/mic
- Names match: `video_id`, `startMs`/`endMs` in JSON (camelCase API / snake in Python OK with alias)
