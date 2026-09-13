# EL-6-domain-layer-refactor — Spec

**Date:** 2026-09-13  
**Status:** Approved (implemented)  
**Ticket / parent:** EL-6-domain-layer-refactor  
**Governing conventions:** `.agent-workflow/conventions.md` (backend layers)

## Purpose
Chuyển logic reusable từ `application/` xuống `domain/` và làm `application` chỉ còn orchestrate + IO adapters — đúng convention layer, để ticket sau không tiếp tục sai chỗ.

## Constraints
- Tuân `.agent-workflow/conventions.md`: domain không import chéo feature; application được import chéo; domain settings + defaults
- **Expand → contract**: mỗi bước để shim / re-export nếu cần; luôn GREEN pytest
- Không đổi HTTP API (`GET /transcript`, `POST /translate`) hay schema response
- Domain không import SQLAlchemy / FastAPI / `share.db`
- IO adapters (yt-dlp subprocess, gtx HTTP) không phải “domain logic” — ở `application` (hoặc `share`) và inject

## Do
- Leaf types giữ / mở rộng tối thiểu trong `domain/transcript.py` (hoặc `domain/models/`)
- Move: `subtitle_parse` → `domain/subtitle_parse/` (+ `SentenceLimits` settings)
- Move: `track_select` → `domain/track_select/`
- Split translate: domain = protocol + errors + `text_cache_key` + pure `translate_en_to_vi(cache, translator)`; application = `GtxTranslatorAdapter` + SQLAlchemy cache adapter + use case
- Thin `get_transcript` orchestration only
- Update tests imports; keep behavior tests
- Remove shims after callers updated
- Update conventions migration note when done

## Do not
- Rewrite sentence-splitting / youtube fetch behavior “while we’re here”
- Merge unrelated product tickets
- Cross-import domain features

## Out of scope
- Frontend
- EL-4 mic / practice
- New translate providers beyond current gtx adapter location

## Impacted range

| Touches | Does not touch |
|---------|----------------|
| `apps/backend` domain, application, tests | `apps/web`, Alembic schema (unless import-only) |
| Import paths / package layout | YouTube rate-limit product behavior |

## Flow

```mermaid
flowchart LR
  API[api routers] --> App[application use case]
  App --> Dom[domain features]
  App --> IO[yt-dlp / gtx / DB adapters]
  Dom --> Leaf[domain leaf types]
```

| Step | Input | Uses | Output |
|------|--------|------|--------|
| Expand | Module in application | copy/move to domain package | Same public functions via domain |
| Rewire | Callers + tests | import domain | GREEN |
| Contract | Old application module | delete or thin re-export remove | No duplicate logic |

## Seams & Testing
**Seams under test (confirmed):**
- Existing parse / track_select / translate / get_transcript tests keep passing after each move (import path may change; behavior identical)
- New: domain translate accepts fake `TranslationCache` + fake `Translator` (no SQLAlchemy in domain test)

**Out of test (intentional):**
- Live YouTube / live gtx

**Testing decisions:**
- External behavior only; full `pytest` after every slice
- Prior art: `tests/test_subtitle_parse.py`, `test_track_select.py`, `test_translate.py`, `test_get_transcript.py`

## Quality

**Security:** No new trust boundaries; move only.  
**Perf:** Non-goal — no latency claim; avoid extra IO in orchestration.

**Ponytail:** Layers match conventions; APIs unchanged; tests green.

## Done when
- [ ] `subtitle_parse`, `track_select`, translate-core live under `domain/` with no domain↔domain cross-imports
- [ ] `application/get_transcript` (+ translate use case) are orchestration + wiring only
- [ ] yt-dlp + gtx + DB cache adapters outside domain
- [ ] Domain sentence limits settings with defaults; application uses defaults or passes YAML once at edge
- [ ] Full backend pytest green; no behavior/API regression
- [ ] Conventions migration note updated (current tree aligned)
- [ ] Security/Perf line satisfied

## Open questions
None if approved with recommended layout below (see plan).
