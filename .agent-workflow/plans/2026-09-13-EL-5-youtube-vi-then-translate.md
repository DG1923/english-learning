# EL-5-youtube-vi-then-translate Implementation Plan

**Status (implement):** Verified 2026-09-13 — backend pytest 23 passed; web `tsc -b` OK.

> For agentic workers: execute task-by-task via gsuper **gsuper-implement**. Steps use `- [ ]`.

**Goal:** YouTube `vi*` first; when a sentence has `vi: null`, user can lazy-translate EN→VI via deep-translator with cache — never translate on transcript load.  
**Architecture:** Application translate seam (injectable provider) + DB text cache (+ update sentence.vi) → FastAPI → FE “Dịch” control.  
**Tech Stack:** FastAPI/SQLAlchemy/Alembic; `deep-translator`; existing shadowing FE.

## Global Constraints

- EN still from YouTube only; no invent-EN via MT
- YouTube `vi*` primary (manual or automatic_captions); align as today
- Fallback: `deep-translator` `GoogleTranslator(source='en', target='vi')` — not `googletrans`
- Lazy only — `GET /transcript` must not call translator
- Cache by `hash(en_text)+lang` and persist `sentence.vi` when `video_id` + sentence id known
- Sentence API `id` stays position-based `"1"`, `"2"`, … (matches current transcript response)

## File map

| Path | Responsibility |
|------|----------------|
| `apps/backend/pyproject.toml` (+ lock) | Add `deep-translator` dependency |
| `apps/backend/.../application/translate.py` | `translate_en_to_vi` + provider protocol + deep-translator adapter |
| `apps/backend/.../share/models.py` | `translation_cache` table |
| `apps/backend/alembic/versions/0003_translation_cache.py` | Migration |
| `apps/backend/.../share/db.py` | cache get/set; `update_sentence_vi` |
| `apps/backend/.../api/routers/translate.py` | `POST /translate` |
| `apps/backend/.../api/main.py` | Include router |
| `apps/backend/tests/test_translate.py` | seams: provider, cache, no-load coupling |
| `apps/web/.../shadowing/api.ts` | `translateSentence` client |
| `apps/web/.../shadowing/TranscriptPane.tsx` | “Dịch” when `vi` null |
| `apps/web/.../shadowing/ShadowingPage.tsx` | wire translate → update local state |

---

### Task 1: Translate seam + hash cache (TDD)

**Blocked by:** None

**Files:**
- Create: `apps/backend/src/english_learning_api/application/translate.py`
- Modify: `apps/backend/src/english_learning_api/share/models.py`
- Create: `apps/backend/alembic/versions/0003_translation_cache.py`
- Modify: `apps/backend/src/english_learning_api/share/db.py`
- Modify: `apps/backend/pyproject.toml`
- Test: `apps/backend/tests/test_translate.py`

**Interfaces:**

```python
class Translator(Protocol):
    def translate(self, text: str, *, source: str, target: str) -> str: ...

def text_cache_key(text: str, *, source: str, target: str) -> str:
    """sha256 of normalized text + langs."""

def translate_en_to_vi(
    text: str,
    *,
    session: Session,
    translator: Translator,
    max_chars: int = 2000,
) -> str:
    """Cache hit → return; else call translator, store, return. Raises on empty/oversize."""
```

- [ ] **Step 1:** Failing tests — fake translator called once; second call same text → cache hit (translator not called); oversize/empty rejected
- [ ] **Step 2:** RED — `uv run python -m pytest tests/test_translate.py -v`
- [ ] **Step 3:** Add model `TranslationCacheRow(key, source, target, text_en, text_vi)`; Alembic `0003`; `deep-translator` dep; implement seam + `DeepTranslatorAdapter` (used only outside unit tests)
- [ ] **Step 4:** GREEN

---

### Task 2: Persist sentence.vi + HTTP API

**Blocked by:** Task 1

**Files:**
- Modify: `apps/backend/src/english_learning_api/share/db.py`
- Create: `apps/backend/src/english_learning_api/api/routers/translate.py`
- Modify: `apps/backend/src/english_learning_api/api/main.py`
- Modify: `apps/backend/tests/test_translate.py`

**Interfaces:**

```python
# POST /translate
# body: { "text": str, "source": "en", "target": "vi",
#         "video_id": str | null, "sentence_id": str | null }
# response: { "vi": str }

def update_sentence_vi(
    session: Session, video_id: str, sentence_id: str, vi: str
) -> bool:
    """sentence_id is 1-based position string; return False if missing."""
```

- [ ] **Step 1:** Test — after translate with `video_id` + `sentence_id`, `load_cached_sentences` shows updated `vi`; invalid video_id → 422; translator error → 502
- [ ] **Step 2:** RED
- [ ] **Step 3:** Implement router + `update_sentence_vi`; wire default `DeepTranslatorAdapter`; register router
- [ ] **Step 4:** GREEN — also assert (unit/doc) `get_transcript` path does not import/call translator

---

### Task 3: FE lazy “Dịch” control

**Blocked by:** Task 2

**Files:**
- Modify: `apps/web/src/features/shadowing/api.ts`
- Modify: `apps/web/src/features/shadowing/TranscriptPane.tsx`
- Modify: `apps/web/src/features/shadowing/ShadowingPage.tsx`

**Interfaces:**

```ts
export async function translateSentence(input: {
  text: string
  videoId: string
  sentenceId: string
}): Promise<{ vi: string }>
```

- [ ] **Step 1:** When `sentence.vi` is null, show a small “Dịch” control (stopPropagation so it does not only seek); on success update that sentence’s `vi` in page state
- [ ] **Step 2:** Per-sentence loading + error text; sentences that already have YouTube VI show no button
- [ ] **Step 3:** `npx pnpm --dir apps/web exec tsc -b --pretty false` (or project’s usual typecheck/build) passes

---

### Task 4: Harden YouTube VI download (only if still failing silently)

**Blocked by:** None (can parallel Task 1–2)

**Files:**
- Modify: `apps/backend/src/english_learning_api/application/yt_dlp_subtitles.py` and/or `get_transcript.py`
- Test: extend `tests/test_get_transcript.py` with mocked VI download success

- [ ] **Step 1:** Reproduce: `list` returns `vi` auto but `download_subtitle_json3` returns `None` on non-zero yt-dlp / empty files — surface retry or log; do **not** call deep-translator here
- [ ] **Step 2:** When mock VI json3 present, `get_transcript` returns sentences with `vi` set (existing align path)
- [ ] **Step 3:** Skip or minimal fix if already GREEN with fixtures — do not gold-plate rate-limit handling beyond clear failure → `vi` null

---

## Self-review

- Spec Done when covered: YouTube VI path, lazy only, cache, error per sentence, no googletrans
- No batch “translate all” UI
- Soft LOC: Tasks 1–3 are the ponytrail; Task 4 is optional harden only
