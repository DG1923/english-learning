# EL-5-youtube-vi-then-translate — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket / parent:** EL-5-youtube-vi-then-translate

## Purpose
Khi thiếu phụ đề VI từ YouTube, user vẫn có thể lấy bản dịch EN→VI **từng câu khi cần** (lazy), ưu tiên track VI YouTube (kể cả auto-dịch) trước khi gọi deep-translator.

## Constraints
- EN shadowing vẫn bắt buộc từ track EN (manual → auto); không dịch ngược tạo EN
- VI **primary:** track `vi*` (manual hoặc `automatic_captions`) qua yt-dlp; align theo thời gian vào câu EN (hành vi EL-2/3 hiện có — sửa nếu tải VI fail âm thầm)
- VI **fallback:** chỉ khi không có VI YouTube trên câu đó (`vi` null) **và** user kích hoạt dịch
- Provider fallback: **Google Translate `client=gtx`** via `requests` (`translate.googleapis.com/translate_a/single`) — không dùng package `googletrans` / `deep-translator`
- YouTube VI: prefer timedtext `json3` URL from yt-dlp `-J` (HTTP GET) before a second yt-dlp download
- Không auto-dịch cả transcript lúc `GET /transcript`
- Cache bản dịch để cùng text / cùng câu không gọi lại Google
- Chấp nhận endpoint Google web không chính thức có thể 429 / chết (MVP)

## Do
- Giữ load transcript: trả EN + VI nếu YouTube có; `vi: null` nếu không — **không** gọi deep-translator trong path này
- BE seam dịch lazy: nhận text EN (và optional `video_id` + sentence id) → trả VI; lưu cache
- Persist: sau dịch thành công, cập nhật `sentence.vi` trong cache transcript (nếu có `video_id` + id) **và/hoặc** bảng cache theo `hash(en_text)+lang`
- FE: với câu `vi == null`, hiện control “Dịch” (hoặc tương đương); bấm → gọi API → hiện VI; câu đã có VI YouTube không cần nút
- Lỗi dịch (mạng / 429 / provider): báo rõ trên câu đó; không làm fail cả transcript

## Do not
- Dịch hàng loạt cả video lúc load
- Dùng `googletrans` package
- ASR / Whisper / tải audio để dịch
- Đổi provider sang DeepL/MyMemory trong ticket này

## Out of scope
- EL-4 practice / mic
- “Dịch tất cả” batch UI
- Provider chính thức thay deep-translator
- Video không có EN

## Impacted range

| Touches | Does not touch |
|---------|----------------|
| BE: translate application + API + cache (Alembic nếu cần) | Olive theme, pronunciation |
| BE: harden YouTube VI download path nếu còn fail âm thầm | yt-dlp EN json3 sentence split |
| FE: TranscriptPane / ShadowingPage — nút dịch lazy | Video embed redesign |

## Flow

```mermaid
flowchart TD
  A[Load transcript] --> B{YouTube có track vi?}
  B -->|Có| C[Align VI vào câu EN + cache video]
  B -->|Không| D[Trả EN, vi null]
  C --> E[Panel hiện VI sẵn]
  D --> F[User bấm Dịch trên 1 câu]
  F --> G{Cache dịch hit?}
  G -->|Có| H[Trả VI đã lưu]
  G -->|Không| I[deep-translator EN→VI]
  I --> J[Lưu cache + cập nhật sentence.vi]
  H --> K[Hiện VI trên câu đó]
  J --> K
```

| Step | Input | Uses | Output |
|------|--------|------|--------|
| Load transcript | `video_id` | yt-dlp + cache (EL-2/3) | Câu EN; VI nếu YouTube có |
| User dịch 1 câu | EN text (+ id video/câu) | cache hoặc deep-translator | VI cho câu đó |
| Lưu | VI mới | DB cache | Lần sau không gọi Google lại |

## Seams & Testing
**Seams under test (confirmed):**
- `TranslateEnToVi` — mock provider → trả VI; không gọi mạng trong unit test
- `TranslateCacheHit` — cùng `en` + `target=vi` lần 2 không gọi provider
- `LazyDoesNotRunOnTranscriptLoad` — `get_transcript` / GET transcript không invoke translator khi thiếu VI
- `PersistSentenceVi` (nếu seam có video_id+id) — sau translate, đọc lại transcript/cache thấy `vi` đã set

**Out of test (intentional):**
- Live Google / deep-translator flakiness trong CI
- Chất lượng dịch máy

**Testing decisions:**
- Inject/fake translator ở application seam
- FE: optional smoke “nút hiện khi vi null” — không bắt buộc e2e mạng

## Quality

**Security:** Chỉ dịch text EN đã gắn với transcript/video_id đã validate (YouTube id 11 ký tự); giới hạn độ dài text mỗi request; không shell-out; không log full transcript nhạy cảm nếu không cần.  
**Perf:** `GET /transcript` không chờ deep-translator; mỗi lần bấm Dịch = tối đa 1 lần gọi provider nếu miss cache; cache hit không gọi mạng.

**Ponytail:** YouTube VI nếu có + lazy deep-translator từng câu + cache.

## Done when
- [ ] Video có track VI YouTube → panel có VI mà không gọi deep-translator
- [ ] Video không có VI → transcript load với `vi` null; không gọi translator lúc load
- [ ] User dịch 1 câu → nhận VI; lần 2 cùng câu/text dùng cache
- [ ] Lỗi provider → lỗi trên câu, transcript vẫn dùng được
- [ ] Không dùng package `googletrans`
- [ ] Security/Perf line satisfied

## Open questions
None — locked: YouTube VI primary, deep-translator lazy fallback, cache on.
