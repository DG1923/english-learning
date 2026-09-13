# EL-2-youtube-transcripts — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket / parent:** EL-2-youtube-transcripts

## Purpose
Replace demo transcript with real YouTube subtitles (EN required path, VI optional) including timestamps, cached by YouTube `video_id`, so the shadowing UI can seek and highlight by time.

## Constraints
- `video_id` is the YouTube id only (no surrogate ids)
- Subtitle fetch via **yt-dlp** subprocess; skip video download
- EN track priority: manual → auto-generated; fail clearly if no EN
- VI: from available `vi.*` tracks only; `vi` may be null — no MT
- Every sentence has `startMs` and `endMs`
- Persist/cache by `video_id` (Alembic)
- Server-friendly: do not re-run yt-dlp on every page refresh if cache hit

## Do
- BE endpoint: given YouTube URL or `video_id`, resolve id → return `{ video_id, sentences: Sentence[] }` (from cache or fresh fetch)
- List/select tracks with yt-dlp; download EN (and VI if present) as VTT/SRT; parse cues; merge into sentences
- Alembic models/migration for cached video + sentences
- FE: call API after Load video; render real sentences; click seeks; highlight from player `currentTime` (YouTube IFrame API)
- Keep `Sentence` shape stable for pronunciation later

## Do not
- Download full video media
- Use youtube-transcript-api as primary (optional later only)
- MT / ASR fallback in this ticket
- Mic / pronunciation scoring

## Out of scope
- Admin UI for manual transcript upload
- Multi-language beyond EN (+ optional VI)
- Background worker queue (sync request OK if timeout/docs note; may add job later if too slow)

## Impacted range

| Touches | Does not touch |
|---------|----------------|
| `apps/backend` yt-dlp service, parse, API, Alembic | Pronunciation engine, vocab, MT |
| `apps/web` ShadowingPage / panes, YouTube IFrame API seek/time | Olive theme redesign |

## Flow

```mermaid
flowchart TD
  A[User dán URL + Load] --> B[FE parse video_id]
  B --> C[GET/POST transcript API]
  C --> D{Cache hit?}
  D -->|Có| E[Trả sentences]
  D -->|Không| F[yt-dlp list + tải EN/VI]
  F --> G[Parse + gộp câu + timestamp]
  G --> H[Lưu DB theo video_id]
  H --> E
  E --> I[Panel EN+VI]
  I --> J[Click seek / highlight theo time]
```

| Step | Input | Uses | Output |
|------|--------|------|--------|
| Parse id | URL | FE `parseYouTubeId` | `video_id` |
| Fetch | `video_id` | cache or yt-dlp | VTT/SRT |
| Sentences | cues | merge + timestamps | `Sentence[]` |
| UI | sentences + player time | IFrame API | seek + active line |

## Seams & Testing
**Seams under test (confirmed):**
- `ParseVttOrSrt` — sample fixture file → cues with start/end/text
- `MergeCuesToSentences` — cues → sentences all have `startMs`/`endMs`
- `SelectEnTrack` — prefers manual over auto when both listed (unit with fake track list)
- `TranscriptApiCache` — second request same `video_id` does not require yt-dlp (mock subprocess)

**Out of test (intentional):**
- Live YouTube / yt-dlp network flakiness in CI (use fixtures + mocked subprocess)
- Exact YouTube IFrame timing jitter

**Testing decisions:**
- External behavior via fixtures + mocked yt-dlp
- Modules: backend parse/select/cache; FE seek wiring smoke optional

## Quality

**Security:** Only accept YouTube `video_id` / known URL hosts; never pass raw shell-unescaped strings into subprocess (argv list); no arbitrary URL fetch beyond yt-dlp; temp subtitle files cleaned up.  
**Perf:** Cache hit returns without yt-dlp; document that first fetch may take several seconds on weak VPS.

**Ponytail:** timed EN (+ optional VI) + cache + FE seek/highlight.

## Done when
- [ ] API returns timed sentences for a `video_id` (fixture/mocked yt-dlp in tests; real yt-dlp locally when installed)
- [ ] EN selection prefers manual over auto; clear error if no EN
- [ ] VI filled when track exists, else null/empty without failing
- [ ] DB cache by `video_id`; repeat fetch uses cache
- [ ] FE shows real sentences; click seeks; active sentence follows playback time
- [ ] Security/Perf line satisfied

## Open questions
None — approved: yt-dlp, YouTube `video_id`, timestamps required, VI optional, cache on.
