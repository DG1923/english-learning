# EL-8-clean-layers — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket / parent:** EL-8-clean-layers  
**Governing conventions:** `.agent-workflow/conventions.md` (updated this ticket — supersedes EL-7 adapter-at-application)

## Purpose
Khóa và áp dụng một chiều Clean Architecture cho backend: application chỉ nối dây, domain giữ `Service*` + Protocol, IO (SQL / GTX / yt-dlp) ở `share`. Người học và ticket sau đọc một rule. HTTP không đổi.

## Constraints
- Đúng intent EL-8: domain **không** import `share`; Application inject Protocol
- Hai capability: `ytdlp`, `translate` (+ leaf `transcript` + youtube id)
- Domains không import nhau
- Cache **câu** (video → sentences): Application; EN-only = miss → fetch → save (giữ policy EL-7)
- Cache **chữ dịch**: Protocol trên `ServiceTranslate` (đã có)
- Expand → contract; pytest xanh từng slice; soft ~500 LOC / plan task
- Giữ tên `share/`; không layer `lib/`

## Do
- Viết lại `.agent-workflow/conventions.md` cho khớp chiều import + cây file + must/must-not dưới đây (EL-7 “adapter ở application edge” = superseded)
- `ApplicationYtdlp` / `ApplicationTranslate` (dataclass, một class / file)
- `ServiceYtdlp` / `ServiceTranslate` (một class / file)
- Ports: `CaptionFetcher`, `Translator`, `TranslationCache`
- Chuyển GTX + SQL translation cache + yt-dlp download → `share/` (`crud/sentences`, `crud/translations`, `translate_gtx.py`, `ytdlp_download.py`)
- `share/db.py` chỉ engine / session / `init_schema`
- `api/main.py` composition root: `session_factory` → Application; router không import `share.db`
- Đưa `YOUTUBE_ID_RE` sang leaf; application/api lấy qua façade, translate không import `domain.ytdlp`
- Rewire test import; giữ hành vi cache / 422 / 404 / 502

## Do not
- Đổi path/shape HTTP (`GET /videos/{id}/transcript`, `POST /translate`)
- Domain `import share` / FastAPI / SQLAlchemy / `requests` gtx
- Để `translate_gtx` / `translate_cache` / `_download` trong `application/` hoặc `domain/`
- Application parse VTT hoặc gọi Google HTTP
- Generic `BaseRepository` / rename `share` → `infra`
- Provider dịch mới; FE; cache TTL

## Out of scope
- `apps/web`
- EL-4 mic / practice
- DeepL / Cloud Translation / LibreTranslate
- Alembic schema (trừ import-only)

## Impacted range

| Touches | Does not touch |
|---------|----------------|
| `apps/backend` layout, imports, tests; `conventions.md` | FE, HTTP JSON fields, SQLite tables |
| Composition root `api/main.py` | Product caption/translate rules (split, track pick) |

## Flow

```mermaid
flowchart TD
  C[Client] --> R[router: validate + map lỗi]
  R --> AY[ApplicationYtdlp]
  R --> AT[ApplicationTranslate]
  AY -->|hit có vi| Out[trả sentences]
  AY -->|miss hoặc EN-only| SY[ServiceYtdlp]
  SY --> Cap[Protocol CaptionFetcher]
  Cap --> DL[share: yt-dlp IO]
  AY --> CRUD[share/crud: cache câu]
  AT --> ST[ServiceTranslate]
  ST --> T[Protocol Translator]
  ST --> TC[Protocol TranslationCache]
  T --> GTX[share: GTX HTTP]
  TC --> CRUDt[share/crud: cache chữ]
```

| Step | Input | Uses | Output |
|------|--------|------|--------|
| HTTP | `video_id` / text EN | router | gọi một method Application |
| Cache câu | `video_id` | Application + `share/crud` | hit (có vi) hoặc miss |
| Recipe caption | `video_id` | `ServiceYtdlp` + port | sentences có giờ |
| Dịch | text EN | `ServiceTranslate` + ports | chuỗi VI |

## Seams & Testing
**Seams under test (confirmed):**
- `TranslateServicePorts` — fake `Translator` + `TranslationCache`; không SQLAlchemy trong test domain
- `YtdlpServiceFetcher` — fake `CaptionFetcher`; `ServiceYtdlp` không gọi subprocess
- `YtdlpApplicationCachePolicy` — EN-only = miss (gọi Service); hit có vi = không gọi Service
- `ApiComposition` — routers không import `share.db` / `domain`; `main.py` gắn Application
- `DomainImportShare` — `domain/` không import `english_learning_api.share`

**Out of test (intentional):**
- Live YouTube / live gtx

**Testing decisions:**
- External behavior; rewire parse / track / translate / get_transcript tests
- Prior art: `tests/test_get_transcript.py`, `test_translate.py`, `test_track_select.py`, `test_subtitle_parse.py`

## Quality

**Security:** No new trust boundary; subprocess vẫn argv-list trong `share` yt-dlp IO.  
**Perf:** Non-goal — không thêm round-trip; EN-only vẫn refetch YouTube (đã chấp nhận EL-7).

**Ponytail:** Conventions + hai façade class + hai Service + chuyển adapter; HTTP nguyên.

## Done when
- [ ] `conventions.md` khớp chiều import + cây + must/must-not (EL-7 adapter-at-application superseded)
- [ ] `Application*` chỉ session + new ports + một method; cache câu ở ApplicationYtdlp
- [ ] `ServiceYtdlp` / `ServiceTranslate` là entry domain; GTX, SQL cache, yt-dlp IO ở `share`
- [ ] Domain không import `share`; api không import `share.db` / `domain`
- [ ] `YOUTUBE_ID_RE` không buộc translate → `domain.ytdlp`
- [ ] Pytest backend xanh; HTTP client contract không đổi
- [ ] Security/Perf line satisfied

## Open questions
None — locked from EL-8 brainstorm (ok gói port + inject).
