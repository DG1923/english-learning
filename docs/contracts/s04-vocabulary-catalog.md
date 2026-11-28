# S04 Vocabulary Catalog Public Contract & Integration Handoff (`#33`)

Owner issue: `#33` (`S04/catalog`), subtasks `#59`, `#60`.  
Consumers: `#35` (`S04/review`) and `#36` (`S04/cards`).  
Machine-readable golden fixture: [s04-vocabulary-catalog.fixture.json](fixtures/s04-vocabulary-catalog.fixture.json).

## 1. Public Endpoints

Base prefix: `/api/v1` (proxied as `/api/v1/*` by `apps/web/vite.config.ts`).

### `GET /api/v1/vocabulary/catalog`

Returns a deterministically ordered, bounded page of curated vocabulary cards.

Query parameters:

| Name | Type | Default | Constraints / Values | Behavior on violation |
| --- | --- | --- | --- | --- |
| `exam` | string \| null | `null` | `TOEIC` or `IELTS` (case-insensitive normalized to uppercase) | `422` (`ValidationException`) |
| `cefr` | string \| null | `null` | `B1` or `B2` (case-insensitive normalized to uppercase) | `422` (`ValidationException`) |
| `topic` | string \| null | `null` | Slug `^[a-z0-9][a-z0-9_-]{0,30}[a-z0-9]?$` | `422` (`ValidationException`) |
| `q` | string \| null | `null` | Substring over `word`, `meaning`, `example`; max 64 chars | `422` (`ValidationException`) |
| `limit` | integer | `10` | Bounded: `1 <= limit <= 50` (`max_limit=50`) | `422` (`ValidationException`) |
| `offset` | integer | `0` | Bounded: `0 <= offset <= 10000` | `422` (`ValidationException`) |

Filter independence & ordering:

- `exam` and `cefr` filter **independently**. Filtering by `exam=TOEIC` returns both `B1` and `B2` cards; filtering by `cefr=B1` returns both `TOEIC` and `IELTS` cards; combining `exam` and `cefr` applies logical AND without changing either selector implicitly.
- Deterministic ordering: `sort_by = "cefr_level,word,word_id"` (`cefr_level ASC`, `lower(word) ASC`, `word_id ASC`).
- Empty collection (`200 OK`): when filters match 0 items, `items=[]`, `total=0`, `returned=0`, `has_more=false`, `next_offset=null`, `is_empty=true`, `empty_reason="no_matching_cards"`. When `offset >= total > 0`, `is_empty=true`, `empty_reason="offset_past_end"`.

### `GET /api/v1/vocabulary/catalog/{word_id}`

Returns `{ "card": CatalogCardOut, "tag_policy": string }` (`200 OK`). Returns `404` when `word_id` is absent and `422` when `word_id` does not match `^[a-z0-9][a-z0-9_-]{1,62}[a-z0-9]$`.

### `GET /api/v1/vocabulary/catalog/{word_id}/audio` (`GET` and `HEAD`)

Returns playable headword pronunciation audio (`200 OK`, `Content-Type: audio/wav`, `Content-Length > 44`, `Cache-Control: public, max-age=3600`). Synthesizes each card's English headword via the configured speech facility (`EdgeTts` `en-US-AriaNeural` by default, or `HttpTts` when `TTS_URL` is configured), decodes to 16 kHz mono 16-bit PCM WAV, and caches locally per worktree. Returns `404` for unknown `word_id`, `422` for malformed `word_id`, and `502` if speech synthesis fails.

- **Cold TTS failure vs. warm cache behavior:** On a cold cache miss where `EdgeTts` fails or returns empty audio, the provider retries once and fails closed with HTTP `502` on both `GET` and `HEAD` without writing invalid entries to memory or disk cache. Once cached, repeated `GET`/`HEAD` requests serve from the in-memory or per-worktree WAV disk cache without re-invoking TTS.
- **Audio distinctiveness & ASR ambiguity note:** All 24 seeded cards synthesize 24 distinct WAV payloads. In offline Windows verification, shared-vocabulary constrained ASR classified `rural`, `flexible`, `habitat`, and `agenda` accurately, while open-dictation Whisper rendered isolated `rural` as `viral`; this reflects open-vocabulary ASR ambiguity on an isolated headword, not an audio collision.

## 2. Shared `word_id` & Curated Provenance Contract (for `#35` & `#36`)

- **Stable `word_id` convention:** `^s04-b[12]-[a-z0-9-]+$` (e.g., `s04-b1-agenda`, `s04-b2-negotiate`). IDs are immutable slugs independent of database row order or pagination.
- **Curated tag labeling & non-equivalence:** Every card carries `"tag_label": "curated_practice"` and every response carries `"tag_policy"` stating that practice tags (`TOEIC`, `IELTS`, `B1`, `B2`) are curated study labels only and not official word lists or certified score/CEFR equivalences.
- **Provenance object on every card:** `source_id`, `source_name`, `source_type` (`"original_curated"`), `license` (`"internal-authored-no-public-license"` — internally authored sample content; no repository `LICENSE` exists in root and no public license is asserted), `record_ref`, `verified_by`.
- **Feature flag / rollback:** Set `VOCABULARY_CATALOG__ENABLED=false` (env) to disable mounting the catalog routes while retaining the `vocabulary_catalog` SQLite table for inspection.

## 3. Authentication Primitive Audit for `#35` (`S04/review`)

**Conclusion:** **NO reusable caller authentication primitive exists** in `apps/backend` or `libs/db`. Do not treat existing `user_id` fields or LiveKit room tokens as caller authentication.

Audit findings across the repository:

1. **Reusable error mapping only:** `UnauthorizedException` in `apps/backend/src/english_learning_api/shared/exception/exceptions.py` is mapped to HTTP `401` in `apps/backend/src/english_learning_api/api/helpers/exception_handler.py`. `#35` can reuse this exception class for unauthenticated requests.
2. **Owner column only (not auth):** `libs/db/src/db/datatypes.py` (`VocabCard`, `GrammarHabit`, `PronunciationRedflag`, `Session`) and `apps/backend/src/english_learning_api/infra/memory/memory_sqlite.py` store and filter by `user_id: str`, which provides schema-level owner keying only.
3. **Unsafe / non-auth endpoints:**
   - `apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py` (`POST /livekit/token`) trusts an unauthenticated `user_id` from the JSON body to mint a LiveKit SFU room-join JWT (`AccessToken`) and explicitly states: `"No auth by design in LK-1 ... LK-3 must add auth/room-mapping before any production use."`
   - `apps/backend/src/english_learning_api/api/routers/v1/voice_router.py` (`POST /voice/sessions`) reads an unauthenticated `user_id` directly from the JSON body (`or "default"`).
4. **Missing dependency recorded for `#35`:** Before `#35` can pass cross-user isolation acceptance in production-like mode, the repo requires an authenticated caller identity dependency (e.g., `Depends(get_current_user_id)` verifying a bearer/session credential and raising `UnauthorizedException` -> `401` when missing/invalid, paired with owner checks raising `403`/denying cross-user reads or writes). Until that auth primitive lands (e.g., via `LK-3` or a dedicated auth ticket), `#35` can build against `#33`'s `word_id` contract & fixture and must mark real cross-account auth isolation as `BLOCKED` on the missing auth dependency.
