# EL-7-two-facades — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket / parent:** EL-7-two-facades  
**Governing conventions:** `.agent-workflow/conventions.md` (2 domain + 2 application; `share/` = infra cache)

## Purpose
Refactor backend so captions and translate match the locked 2+2 shape: API → thin application façades → one public entry per domain; caption recipe lives entirely in `domain/ytdlp`; cache get/set stays in `share` and is never passed into domain.

## Constraints
- Exactly two product domains: `ytdlp`, `translate` (plus leaf types `domain/transcript`)
- Domains must not import each other; domain must not import `application` / `api` / ORM `share.db`
- Application façades must not import domain internals (`parse_*`, `select_*`, `download_*`, …) — only the public domain entry
- API imports application only (no `domain.*`, no yt-dlp/gtx modules)
- Cache: existing SQLite tables via `share` — get/set only; no TTL/schema redesign
- Cache policy: miss **or** EN-only (every `vi` null) → call `domain.ytdlp.fetch_sentences(video_id)` → save; do **not** pass cached sentences into domain
- Expand → contract; keep pytest green; HTTP paths/shapes unchanged for clients
- Soft ~500 LOC intentional diff per plan task when planned

## Do
- Create `domain/ytdlp` with public `fetch_sentences(video_id) -> list[Sentence]` owning list/download/parse/select/align (fold current `yt_dlp_subtitles`, `subtitle_parse`, `track_select`, and recipe now in `get_transcript`)
- Thin `application/ytdlp` (rename/replace `get_transcript`): cache get → policy → domain entry → cache set
- Thin `application/translate`: call `domain/translate` public entry; wire translator/text-cache defaults; optional persist `sentence.vi` via `share`
- Point API routers at application façades only; map errors without importing yt-dlp/gtx from api
- Remove or private-ize mini-domain packages once callers gone (`subtitle_parse`, `track_select` as top-level domain features; `application/yt_dlp_subtitles` as app home)
- Update conventions migration note when aligned

## Do not
- Pass cache payloads into domain for “enrich in place”
- Redesign cache / rename `share` → `infra`
- Change FE or HTTP contracts (`GET /videos/{id}/transcript`, `POST /translate`)
- Add new product features (practice/mic)

## Out of scope
- EL-4 shadowing practice
- New translate providers
- Cache invalidate admin API / TTL
- Folder rename `share` → `infra`

## Impacted range

| Touches | Does not touch |
|---------|----------------|
| `apps/backend` domain layout, application façades, api imports, tests | `apps/web`, Alembic schema (unless import-only) |
| Conventions migration note | Product behavior beyond EN-only → full refetch |

## Flow

```mermaid
flowchart TD
  A[Client gọi API] --> B{Endpoint?}
  B -->|GET transcript| C[application/ytdlp]
  B -->|POST translate| D[application/translate]
  C --> E[share: load cache by video_id]
  E --> F{Hit và có ít nhất một vi?}
  F -->|Có| G[Trả sentences]
  F -->|Miss hoặc EN-only| H[domain/ytdlp.fetch_sentences video_id]
  H --> I[share: save cache]
  I --> G
  D --> J[domain/translate public entry]
  J --> K[optional share: persist sentence.vi / text cache]
  K --> L[Trả vi]
```

| Step | Input | Uses | Output |
|------|--------|------|--------|
| GET transcript | YouTube `video_id` | application/ytdlp | Timed EN (+ VI) sentences |
| Cache read/write | `video_id`, sentences | share DB | Hit/miss store |
| Fetch captions | `video_id` only | domain/ytdlp (full recipe inside) | `Sentence[]` |
| POST translate | EN text (+ optional ids) | application/translate → domain/translate | VI string |

## Seams & Testing
**Seams under test (confirmed):**
- `YtdlpFetchSentences` — given fake track/download ports or fixtures, returns timed sentences; no cache args
- `YtdlpApplicationCachePolicy` — EN-only cached list treated as miss (domain fetch invoked); full VI hit skips domain
- `TranslateFacade` — application calls domain entry; API still 422/502 on bad input / provider fail
- `ApiImports` — routers do not import `domain` or yt-dlp/gtx modules (grep or unit)

**Out of test (intentional):**
- Live YouTube / live gtx network

**Testing decisions:**
- External behavior; rewire existing parse/track/translate/get_transcript tests to new packages
- Prior art: `tests/test_get_transcript.py`, `test_subtitle_parse.py`, `test_track_select.py`, `test_translate.py`

## Quality

**Security:** Still only YouTube `video_id` / bounded translate text; no new trust boundary; subprocess stays argv-list inside domain ytdlp.  
**Perf:** Non-goal for latency; EN-only path may refetch YouTube once (accepted vs enrich-in-place).

**Ponytail:** Two façades + `domain/ytdlp.fetch_sentences` + thin translate; cache policy as above.

## Done when
- [ ] `domain/ytdlp.fetch_sentences(video_id)` owns caption recipe; application/ytdlp does not import parse/select/download internals
- [ ] application/ytdlp: miss or EN-only → domain fetch → share save; hit with some `vi` → no domain call
- [ ] domain does not receive cached sentences as input for enrich
- [ ] application/translate is façade over domain/translate; api only imports application
- [ ] Mini-domains / `application/yt_dlp_subtitles` no longer the public composition surface
- [ ] Full backend pytest green; HTTP client contracts unchanged
- [ ] Conventions migration note = aligned for 2+2
- [ ] Security/Perf line satisfied

## Open questions
None — locked from EL-7 brainstorm (infra cache in `share`, EN-only = miss, one combined ticket).
