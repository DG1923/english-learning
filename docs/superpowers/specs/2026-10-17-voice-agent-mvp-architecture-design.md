# Design: AI Voice & Memory Coach — kiến trúc MVP trên 1 box 3 vCPU / 2GB

**Ngày:** 2026-10-17
**Nguồn:** `docs/c_t_mvp_luy_n_n_i_ti_ng_anh_ki_n_tr_c_aws_free_tier.md` (PRD 5 feature + minilab)
**Trạng thái:** conventions lock VOICE-1 đã được ghi vào `.agent-workflow/conventions.md` và `docs/monorepo-map.md` (2026-10-17). Thiết kế kiến trúc chờ duyệt cuối cùng; chưa có dòng code sản phẩm nào được viết từ tài liệu này. Thay đổi ngoài tài liệu: giới hạn WSL `Debian` thành mock VPS (§5.1).

---

## 1. Mục đích và lý do

Sản phẩm là app luyện nói tiếng Anh B1 → B2/C1, **miễn phí cho người dùng, nuôi bằng Google Ads**, hiện **0 user**. PRD gốc định nghĩa 5 feature và tự nhận rằng "giải pháp có khả thi hay không thì cần minilab".

Hai chuyện thay đổi giữa chừng so với PRD, và chúng định hình toàn bộ tài liệu này:

1. **Phần cứng không phải AWS Free Tier, mà là 1 VPS: 3 vCPU / 2GB RAM / 100GB SSD, không GPU.** Đây là *tất cả* những gì có. LLM và TTS tự host trên chính box này.
2. **Mô hình kinh doanh là ads, không phải thuê bao.** Với buổi tập trung bình **40 phút**, doanh thu ads mỗi buổi nhỏ hơn chi phí cloud STT trả tiền rất nhiều bậc. Nên **"chi phí ~$0" không phải giai đoạn tạm — nó là ràng buộc vĩnh viễn**.

Vì vậy mục tiêu trước mắt **không phải** là build 5 feature. Mục tiêu là **chứng minh hoặc bác bỏ tính khả thi của kiến trúc bằng số đo**, rồi mới build feature. Nếu minilab bác bỏ thì phải cắt scope, không phải cố thêm.

---

## 2. Goals

| # | Goal | Đo bằng |
|---|------|---------|
| G1 | Vòng voice loop 5 feature chạy được trên 1 box 3 vCPU/2GB, không GPU | ML1–ML3 pass (ML4/ML5 gate riêng F4/F5) |
| G2 | Chi phí biến đổi ~$0 **vĩnh viễn**, không chỉ lúc demo | Không có thành phần nào tính tiền theo phút/request |
| G3 | Lõi STT/TTS/LLM nằm sau interface; đổi nhà cung cấp không chạm vào feature | Test thay adapter bằng fake, feature không đổi |
| G4 | Web-first, desktop Chrome | Chạy được trên desktop Chrome (Web Speech API cần HTTPS ngoài `localhost` — cơ chế còn mở ở §13) |

## 3. Non-goals

- Multi-party / nhiều người cùng phòng → **không dùng SFU, không dùng LiveKit** ở v1. Audio 1-1 chỉ cần WebSocket/WebRTC trực tiếp tới FastAPI. (LiveKit free 5.000 phút/tháng ÷ 40 phút = **125 buổi/tháng cho toàn bộ người dùng** — nó không phải lựa chọn khả dụng.)
- Mobile app native.
- Firefox và Safari (đã biết là không hỗ trợ Web Speech API; chấp nhận, xem rủi ro §10).
- Auth, tài khoản, thanh toán, multi-tenant.
- **Feature 5 (Shadowing Drill): hoãn sau v1** (đã chốt).
- **Chấm phát âm acoustic (GOP/PER): hoãn sau v1.** Thay vào đó v1 có **IPA tham chiếu text-based**: Web Speech API STT → text → IPA (qua G2P: `espeak-ng` phonemization hoặc `g2p-en`), hiển thị IPA của từ người dùng nói và so với IPA mục tiêu. **Không chạy Whisper ở v1.** Lưu ý: đây là hiển thị tham chiếu, không phát hiện được cách người dùng thật sự phát âm — chỉ phát hiện từ khác.

## 4. Anti-goals (thất bại dù kỹ thuật chạy được)

- **A1:** Phải trả tiền cho STT/TTS cloud để sản phẩm chạy → mô hình ads sụp. Đây là hỏng, không phải "tối ưu sau".
- **A2:** Buổi 40 phút bị trễ tăng dần theo thời gian (lượt 200 chậm hơn lượt 1 rõ rệt) → sản phẩm vô dụng dù feature đúng.
- **A3:** Đổi nhà cung cấp TTS/LLM/STT mà phải sửa feature → kiến trúc thất bại.
- **A4:** Bị khoá vào `edge-tts` hoặc Web Speech API **không có đường lùi** → thất bại.
- **A5:** Feature 4 (pronunciation red-flags) và Feature 5 (shadowing score) bị build trên một nguồn dữ liệu không có word timing → cho ra điểm số vô nghĩa.

## 5. Ràng buộc

- **HW:** 3 vCPU, 2GB RAM, 100GB SSD, no GPU, một box duy nhất, có thể thêm swap.
- **Tiền:** $0/tháng. Không credit, không free tier có ngày hết hạn.
- **Phiên:** trung bình 40 phút, tương đương ~300+ lượt hội thoại.
- **Nghiệm thu v1:** **desktop Chrome (web)**. Mobile **không** nằm trong nghiệm thu v1 — dù traffic thật đa số sẽ đến từ điện thoại, rủi ro đó ghi ở §10.
- **Auth/triển khai:** chưa triển khai, **out of scope** ở v1. Không có auth, không multi-tenant, không tính năng nào phụ thuộc `user_id` thật.
- **Ngôn ngữ:** cả câu lệnh tiếng Anh và **tiếng Việt** phải được nhận (người dùng có thể nói tiếng Việt).
- **Thực thi:** phải theo `.agent-workflow/conventions.md` (EL-8 clean layers), có sửa đổi đã được duyệt ở §11.

### 5.1 Môi trường đo (mock VPS) — đã dựng và đã kiểm

Minilab chạy trên **WSL distro `Debian`**, đã giới hạn để khớp VPS:

| Hạng mục | Giá trị đã kiểm |
|---|---|
| CPU | 3 |
| RAM | 1904 MB |
| Swap | 2048 MB |
| Đĩa `/` | 98 GB |
| Kiến trúc | x86_64 |
| OS | Debian 13 (trixie) |

Cấu hình nằm ở `%UserProfile%\.wslconfig` (`memory=2GB`, `processors=3`, `swap=2GB`).
**Cảnh báo đã biết:** WSL2 **không** hỗ trợ giới hạn theo từng distro, nên file này áp cho **mọi** distro WSL2 (kể cả `Ubuntu` đang Stopped). Bỏ giới hạn: sửa/xoá file rồi `wsl --shutdown`.

**Giới hạn của mock:** WSL2 dùng chung kernel với Windows host, nên **số đo RAM và số nhân là đáng tin**, còn **độ trễ I/O đĩa và đặc tính CPU burst thì không** giống VPS thật. Kết luận về throughput/timing phải nói rõ là đo trên mock.

---

## 6. Quyết định của bạn (không phải của tôi)

- **STT = Web Speech API trong browser.** Chấp nhận Chrome/Edge-only, chấp nhận rủi ro độ chính xác, cải thiện dần.
- **IPA check ở v1 = text-based.** Web Speech API STT → text → IPA (qua G2P: `espeak-ng` phonemization hoặc `g2p-en`), hiển thị IPA của từ người dùng nói và so với IPA mục tiêu. **Không chạy Whisper, không chấm điểm phát âm acoustic** ở v1. (Acoustic pronunciation scoring hoãn sau, khi cần.)
- **TTS = self-host, endpoint OpenAI-compatible** (`POST /v1/audio/speech`), hiện được backed bởi `edge-tts`. Chấp nhận như **canh bạc có hạn** vì chưa có kinh phí; sẽ đổi sau.
- **LLM = self-host**, không tính vào chi phí.
- **Lõi STT/TTS/LLM phải là lib có interface**; feature (domain) độc lập; application ghép các feature lại. Đổi provider sau này xảy ra ở lõi, không ở feature.
- **Web-first**, nghiệm thu trên desktop Chrome. Mobile không thuộc v1.
- **Phải có bản thu âm của người học**, để phát lại câu (F4 "nghe lại") và để IPA text-based có nguồn. **Audio được lưu có thời hạn** (C1″), không lưu lâu dài — chỉ text và kết quả phân tích được lưu lâu dài. Xem C1″ ở §7.
- **Người dùng có thể nói tiếng Việt** → nhận cả câu lệnh tiếng Việt, không chỉ tiếng Anh.
- **Duyệt sửa `conventions.md`**, kèm yêu cầu thêm: **một lib CRUD dùng chung** vì sẽ có nhiều backend cùng dùng. Cơ chế: uv workspace member thường (§11). Xem §11.
- **Auth / triển khai: out of scope v1.**
- **HTTPS / cert: out of scope v1** — chấp nhận rủi ro Web Speech API không chạy trên origin không phải `localhost`.

## 7. Quyết định của tôi (đánh dấu rõ để bạn kiểm)

- **C1″ — Audio được thu, được lưu có thời hạn, nhưng không bao giờ được stream liên tục lên server.** Pipeline: browser (Web Speech API + `MediaRecorder`) → **text theo lượt** → server LLM → server TTS → mp3. Bản thu được upload **rời rạc theo lượt** (hoặc một lần cuối buổi) và lưu vào **đĩa của VPS** với **thời hạn giữ (retention)**, sau đó tự xoá. **Không có streaming audio thường trực.** Chỉ text và kết quả phân tích được lưu lâu dài.
  - Giữ được so với C1 cũ: không có audio streaming thường trực ⇒ server không cần VAD/STT trong đường tới hạn ⇒ deadlock RAM vẫn được tháo.
  - Thay đổi so với C1′: audio **được lưu** (C1′ nói không lưu). Hệ quả: nút "nghe lại câu" của F4 hoạt động **cả sau khi tải lại trang**; audio còn trên đĩa để phát lại; nhưng privacy và retention trở thành bắt buộc, và chi phí egress của replay gắn với traffic. (Không có second-pass — IPA là text-based.)
  - **Chi phí:** lưu trên SSD 100GB của box ⇒ ~5.000 buổi 40 phút trước khi cần xoá; retention (ví dụ 7–30 ngày) giữ cho nó tiệm cận $0. Egress của replay là chi phí thật, và nó tỷ lệ với traffic — đúng mô hình ads.
  - **Không có fork còn mở:** vì audio chỉ dùng để phát lại (không second-pass), WASM chỉ là tuỳ chọn nếu muốn audio không bao giờ rời máy.
- **C2 — Server vẫn chỉ cần FastAPI + LLM + SQLite + TTS proxy.** RAM nền ~1.0–1.4GB. **Không có second-pass Whisper** ở v1 (IPA là text-based), nên không có peak RAM thêm và không có xử lý 27 phút sau buổi. Deadlock RAM của PRD gốc vẫn được tháo.
- **C3 — Timing/patience (Feature 2) chạy ở client; quyết định nội dung chạy ở server.** Client giữ đồng hồ và biết từ cuối của interim transcript; server giữ luật "kéo dài chờ", "mớm từ", "hỏi xoáy". Ranh giới: **client = cơ chế timing, server = nghiệp vụ**. (Nói nếu bạn muốn ngược lại.)
  - Cụ thể hoá: server đẩy **patience policy** (danh sách từ nối bỏ lửng, các ngưỡng 0.8s / 2.5–3.0s / 4.5s, danh sách rescue phrase, chủ đề) xuống client ngay trong Mission Briefing; client tự quyết định trong lúc user đang ngừng nói. **Không có round trip giữa lúc ngừng** — một vòng WebSocket không nằm gọn trong cửa sổ ~1 giây, nên để nó quyết định là tự phá Feature 2.
- **C4 — Không dùng Pipecat ở v1.** Pipecat giải bài toán streaming audio + VAD + interleaving; C1 làm cho nó không cần thiết. Thêm nó bây giờ là thêm RAM và độ phức tạp để giải một vấn đề chưa tồn tại.
- **C5 — Feature 4 pronunciation red-flags ở v1 là text-based, không acoustic.** Web Speech API không cho word timestamp và không cho phoneme, và **không chạy Whisper** ở v1. WPM tính được từ số từ / thời gian buổi; hesitation ước lượng từ thời điểm event `result` về; **pronunciation red-flags = hiển thị IPA của từ người dùng nói (transcript → IPA qua G2P) và so với IPA mục tiêu**, không chấm điểm phát âm acoustic. Port `WordTiming` / `PronunciationAssessment` vẫn được định nghĩa ở v1, adapter bỏ trống (text-based adapter cho `PronunciationAssessment` là tuỳ chọn).
- **C6 — Prompt budget cho session 40 phút phải có ngân sách cứng.** Không bao giờ gửi cả buổi vào prompt; dùng rolling window + tóm tắt + memory rút ra SQLite.
- **C7 — `edge-tts` chỉ được tồn tại sau interface, và phải có đường lùi.** Đường lùi rẻ nhất khi Microsoft chặn: `SpeechSynthesis` API của browser (miễn phí, chất lượng thấp). Không có fallback thì TTS là single point of failure cho toàn sản phẩm.
- **C8 — Code mới nằm trong `apps/backend` và `apps/web` hiện có, không thêm workspace member.** Lý do: trên 2GB, chạy thêm một tiến trình FastAPI thứ hai (thêm interpreter, thêm SQLAlchemy engine, thêm RAM nền) là tiêu RAM vào thứ không sinh giá trị. Voice agent = domain mới + router mới trong cùng app; UI = route mới trong `apps/web`. Hệ quả cần biết: **sản phẩm YouTube hiện có và voice agent dùng chung một box 2GB** — chúng không được chạy nặng cùng lúc.
- **C9 — Minilab có ngưỡng số và luật quyết định cứng** (§12.1). Không có ngưỡng thì cổng quyết định không thể trả về pass hay fail.
- **C10 — v1 giả định đúng một phiên hoạt động tại một thời điểm, và phải có chốt chặn kỹ thuật cho điều đó.** Không có auth (out of scope), nhưng vẫn cần từ chối hoặc xếp hàng phiên thứ hai: hai phiên đồng thời trên 2GB là OOM. Đây là guard kỹ thuật, không phải tính năng tài khoản.
- **C11 — CRUD dùng chung nằm ở lib riêng, không ở trong `apps/backend`.** Chi tiết và vị trí ở §11. v1 chỉ **thêm** bảng voice-agent vào lib đó; **không** di trú CRUD hiện có của sản phẩm YouTube trong cùng bước (đó là refactor code đang chạy, tách thành việc riêng).
- **C12 — Hai ngôn ngữ nhận dạng: `lang` là thuộc tính của từng recognizer instance.** Chạy hai instance cùng lúc là **không đáng tin** trên Chrome (và cả hai sẽ ăn cùng một luồng mic), nên v1 chỉ có **một** recognizer và chuyển `lang` giữa `en-US` và `vi-VN`. Cách kích hoạt (affordance rõ ràng vs heuristic) để builder chọn; mặc định tôi đề xuất **affordance rõ ràng** vì nó tất định. Giả định "hai instance không chạy được song song" là **cần đo**, đưa vào ML2b — nếu Chrome cho phép thì có thể bỏ affordance.

---

## 8. Kiến trúc — port đặt ở đâu

Đây là phần trả lời trực tiếp yêu cầu "lib có interface cho domain độc lập". Điểm không hiển nhiên: **STT là một port ở client, không phải ở server**, vì Web Speech API là năng lực của trình duyệt. Vì vậy interface của lõi tồn tại ở **hai bờ**.

| Port | Bờ | Adapter v1 | Adapter tương lai |
|------|-----|-----------|-------------------|
| `SpeechToText` | **client (browser)** | Web Speech API, có interim | Whisper WASM, cloud batch |
| `TextToSpeech` | server | HTTP OpenAI-compatible → `edge-tts` wrapper | Piper / Kokoro / cloud |
| `LanguageModel` | server | HTTP OpenAI-compatible → LLM local | model khác, cùng interface |
| `ConversationMemory` | server | SQLite + FSRS | giữ nguyên, đổi storage |
| `WordTiming` | server | **chưa có ở v1** (Web Speech API không cho timestamp) | Whisper local, cloud free |
| `PronunciationAssessment` | server | **text-based G2P** (transcript → IPA qua `espeak-ng`/`g2p-en`) | wav2vec2/GOP, HF Space |

Luật: feature chỉ được biết **Protocol + kiểu dữ liệu**, không được biết `edge-tts`, `Whisper`, hay tên model. Đổi provider = thêm một file adapter, không sửa feature.

### 8.1 Vòng hội thoại v1

```
Browser                                          Server (FastAPI, 1 box)
────────                                         ────────────────────────
Web Speech API (liên tục, có interim, lang đổi được en-US ⇄ vi-VN)
  ├─ Feature 2 timing: đếm khoảng lặng,
  │  kiểm tra từ cuối, barge-in                 <- client
  └─ hết lượt → gửi TEXT qua WebSocket ────────▶  Feature pipeline:
MediaRecorder (webm/opus theo lượt)
  └─ upload rời rạc ────────────────────────────▶  Mission Briefing (F1)
                                                    Structure Enforcer (F3)
                                                    Memory + FSRS (§9)
                                                    LLM → text
                                                    TTS proxy
                                                    ▼
                                          DISK: sessions/{id}/{turn}.webm
                                            (retention, tự xoá sau N ngày)
                       ◀── mp3 stream ───────────  TTS proxy
Cuối buổi: lưu TRANSCRIPT (text) ───────────────▶  X-Ray Scorecard (F4, async)
                                                    (IPA text-based, không second pass)

```

Không có streaming audio thường trực. Audio chỉ đi theo từng lượt rời rạc và được lưu có thời hạn, **chỉ để phát lại** (F4 "nghe lại câu") — không có second-pass Whisper.

### 8.2 Vì sao ranh giới này (C3) là đúng cho v1

Ai giữ timing thì người đó phải nghe được audio **theo thời gian thực, liên tục**. Chỉ browser làm được điều đó: C1″ cho audio đi tới server chỉ theo **từng lượt rời rạc**, không phải một luồng thường trực. Đưa timing lên server sẽ buộc phải stream audio liên tục → quay lại đúng bài toán RAM đã tháo được ở C2.

---

## 9. Memory và quản lý context

Ba bảng SQLite như PRD gốc (`vocab_cards`, `grammar_habits`, `pronunciation_redflags`) + một bảng `sessions` để lưu transcript phục vụ X-Ray. Thuật toán lặp lại ngắt quãng dùng `fsrs` (thuần Python, chạy trong process, không tốn RAM nền).

**Lưu trữ audio (C1″):** bản thu webm/opus theo lượt được ghi vào `sessions/{id}/{turn}.webm` trên đĩa VPS, với **thời hạn giữ (retention)** cấu hình được (mặc định đề xuất 7–30 ngày), sau đó tự xoá bởi một job định kỳ. Không có bảng nào lưu audio; chỉ đường dẫn + metadata (turn, thời lượng) trong `sessions`. Audio **chỉ dùng để phát lại** (F4 "nghe lại câu") — không có second-pass Whisper ở v1. Egress của replay đi qua endpoint phục vụ file, và đó là chi phí thật — tỷ lệ với traffic.

Quản lý context (C6) là **bắt buộc, không phải tối ưu**:

- Rolling window N lượt gần nhất + một bản tóm tắt tích luỹ của buổi.
- Ngân sách prompt cứng, ví dụ ≤1.500 token, cắt tỉa theo thứ tự ưu tiên đã định nghĩa.
- Memory dài hạn (vocab/habit/redflag) **không** nhét hết vào prompt — chỉ nạp phần đến hạn.

Lý do: trên 3 nhân CPU, chi phí prefill prompt tăng theo độ dài prompt, và một buổi 40 phút làm prompt phình ra theo cấp số. Đây là nguyên nhân A2 và PRD gốc hoàn toàn không nhắc tới.

---

## 10. Kinh tế và rủi ro (không phải kỹ thuật, nhưng quyết định kỹ thuật)

**Ads vs chi phí.** Ước lượng của tôi (cần bạn xác nhận bằng số ads thật của bạn): một buổi 40 phút với vài lượt hiển thị quảng cáo ở thị trường VN cho ra cỡ **vài cent**; STT cloud trả tiền cho 40 phút cỡ **$0.15–0.20**. Chênh khoảng 1–2 bậc. Kết luận: **không có đường "trả tiền cho cloud khi có user"** — G2 là ràng buộc thật.

**Chrome-only là trần doanh thu, không chỉ là trần kỹ thuật.** Web Speech API không có trong Firefox, khác hành vi trên Safari, và **hầu như không có trong browser-in-app** (Facebook/TikTok/Zalo) — đúng những nơi traffic ads đến từ đó. Với sản phẩm nuôi bằng ads, "không chạy trên browser-in-app" là "không có doanh thu từ nguồn lớn nhất". Đây là rủi ro lớn nhất của toàn tài liệu này, và nó chưa có giải pháp — chỉ có giảm nhẹ: port `SpeechToText` ở client cho phép thay bằng Whisper WASM (chạy được ở Firefox/Safari) mà không sửa feature.

**`edge-tts` là canh bạc có hạn.** Wrapper chạy trên máy bạn, nhưng tổng hợp âm thanh diễn ra trên **server Microsoft**, không có hợp đồng, không SLA. Tự host cắt chi phí, không cắt rủi ro tuân thủ/ổn định. Giảm nhẹ: sau interface + fallback (C7).

**Privacy.** Ghi âm giọng người học rồi gửi ra Google (Web Speech API) và Microsoft (edge-tts) là chuyện phải nói rõ với người dùng trong chính sách. Ở v1, **audio được lưu có thời hạn** (C1″) — phải nói rõ thời hạn giữ và tự xoá, và rằng giọng nói vẫn được **xử lý** bởi bên thứ ba.

---

## 11. Sửa `conventions.md` — đã duyệt và đã ghi (Lock VOICE-1)

EL-8 hiện tại chặn ở hai điểm (cả hai đã được bạn duyệt để mở lock): "Exactly these two product domains until a new capability is locked", và must-not cho layer `lib/`. Bạn cũng yêu cầu thêm **lib CRUD dùng chung** vì sẽ có nhiều backend cùng dùng.

Đoạn dưới đây là **đúng chữ** đã được chèn vào `.agent-workflow/conventions.md` (lock VOICE-1, 2026-10-17). File đó là user-owned; tôi chỉ ghi sau khi bạn duyệt chính xác nội dung.

```markdown
## Lock VOICE-1 (2026-10-17) — voice agent domains, shared AI ports, shared CRUD lib

Mở đúng những giới hạn được nêu tên dưới đây; phần còn lại của EL-8 giữ nguyên.

- Domain sản phẩm thành **bốn**: `ytdlp`, `translate`, `voice`, `xray`.
  - `domain/voice/service_voice.py` → `ServiceVoice` (Feature 1–3)
  - `domain/xray/service_xray.py` → `ServiceXray` (Feature 4–5)
- **Leaf mới `domain/ai_ports.py`**: chỉ Protocol + dataclass, không IO, được mọi domain
  import y như `domain.transcript` hiện nay. Chứa `SpeechToText`, `TextToSpeech`,
  `LanguageModel`, `ConversationMemory`, `WordTiming`, `PronunciationAssessment`.
  Import rule: `domain/* → domain/ai_ports` **Yes** (leaf); `domain/ai_ports → bất kỳ` **No**.
- Adapter của các Protocol đó nằm ở **`share/`**, một class một file, wire ở Application.
- **`libs/db`** (mới, top-level, Python-only, thành viên mới của uv workspace) — base/model/CRUD
  dùng chung cho nhiều hơn một backend. `apps/backend` phụ thuộc nó; `share/` được import nó.
  `libs/db` **không** được import `domain` / `application` / `api`.
- Vẫn **must not**: thêm layer tên `lib/` **bên trong** `apps/backend`; đổi tên `share/`.
  `libs/` là workspace member, không phải một backend layer.
```

Hai điểm cần bạn xác nhận, vì tôi phải chọn:

- **Lõi AI là một leaf file `domain/ai_ports.py`** (khớp kiểu leaf sẵn có: `transcript.py`, `youtube_id.py`), **không** phải `domain/ai/ports.py`. Lý do: domain ↔ domain bị cấm, nên nếu để trong `domain/ai/` thì nó thành một domain thật và `domain/voice` không được import nó. Chọn leaf là cách duy nhất đúng luật.
- **Lib CRUD đặt ở `libs/db`**, không phải `packages/db`. Lý do: `pnpm-workspace.yaml` glob là `apps/*` + `packages/*`; `packages/` đang là chỗ của JS/TS (`@repo/shared-contracts`). Để Python lib vào `packages/` sẽ lẫn hai hệ sinh thái trong cùng một glob, hoặc bắt bạn thêm `package.json` giả. `libs/*` Python-only thì pnpm bỏ qua, và thêm `libs/db` vào `[tool.uv.workspace] members` ở `pyproject.toml` gốc là đủ.

Ngoài ra, cần thêm vào `docs/monorepo-map.md` một hàng cho `libs/db` — tôi làm khi bạn chốt.

---

## 12. Minilab — cổng quyết định (evidence gate)

PRD gốc có 4 minilab. Giữ tinh thần, sửa lại theo ràng buộc thật (bỏ AWS, bỏ LiveKit, thêm bài về 40 phút). Mỗi bài phải ghi **số đo thật** vào một evidence register ở `docs/superpowers/specs/`. Đây là điều kiện tiên quyết để build feature. Tất cả chạy trên **mock VPS ở §5.1** (WSL `Debian`, 3 vCPU/2GB/2GB swap), không chạy trên máy Windows host.

| # | Giả thuyết | Số đo | FAIL nghĩa là |
|---|-----------|-------|---------------|
| ML1 | LLM local trên 3 nhân đủ nhanh và đủ tốt | TTFT & tokens/s ở lượt 1 **và lượt 300**; % JSON hợp lệ cho X-Ray; chất lượng recast C1 do người chấm | Độ trễ tăng theo buổi (A2) hoặc model không xuất nổi JSON/recast → cắt F3/F4 về mức đơn giản hơn |
| ML2 | Web Speech API sống được 40 phút | Số lần recognizer tự đứt trong 40 phút; độ trễ interim; WER giọng Việt so với bản ghi tham chiếu | Đứt liên tục → phải tự host STT hoặc chuyển sang Whisper WASM |
| ML3 | TTS local round-trip chấp nhận được | TTFB tới byte audio đầu; chất lượng; hành vi khi mất mạng ra Microsoft | Không có fallback khả dụng → TTS là SPOF |
| ML4 | Timing thu thập được ở client đủ dùng | Sai số ước lượng khoảng lặng client-side so với bản ghi tham chiếu | F4 fluency (WPM/hesitation) phải chấp nhận ước lượng từ event timing — không có per-word timestamp chính xác ở v1 |
| ML5 | (Chỉ nếu sau này bật acoustic) `WordTiming` second-pass chứng minh F4/F5 buildable | WER + timestamp ở mức từ từ Whisper tiny/base trên chính giọng bạn | Giữ IPA text-based, không nâng cấp acoustic |

Thứ tự: **ML1 trước** (nó là rủi ro lớn nhất và chưa được PRD nhắc tới).

### 12.1 Ngưỡng pass/fail và luật quyết định (quyết định của tôi — C9)

Số phải đo **trên mock VPS ở §5.1** (WSL `Debian`, 3 vCPU/1904MB/2GB swap), không phải trên Windows host. Số đo trên máy host không tính là evidence. Nhớ ghi kèm cảnh báo về I/O và CPU burst của WSL (§5.1).

| # | Ngưỡng PASS | Ghi chú |
|---|------------|---------|
| ML1 | TTFT lượt 1 ≤ 1.5s; TTFT lượt 300 ≤ 2.5s (tăng ≤ 1.7×); ≥ 8 tok/s; JSON hợp lệ ≥ 95% trên 20 lần; recast C1 được người chấm nhận ≥ 3/5 | Ngưỡng `tok/s` là mức tôi cho là tối thiểu để còn cảm giác hội thoại; chỉnh nếu bạn thấy khác |
| ML2 | 40 phút liên tục, recognizer tự đứt ≤ 1 lần; WER giọng Việt ≤ 20% | 20–30% chỉ chấp nhận được nếu F4 dùng second pass |
| ML2b | Câu lệnh tiếng Việt ("Gợi ý giúp mình") được nhận khi `lang=vi-VN`; đo tỉ lệ nhận đúng và độ trễ khi chuyển `lang` | Quyết định cơ chế chuyển ngôn ngữ ở C12 |
| ML3 | TTFB tới byte audio đầu ≤ 1.2s; fallback kích hoạt ≤ 5s khi mất mạng ra Microsoft | |
| ML4 | Sai số ước lượng khoảng lặng client-side ≤ 0.5s so với bản ghi tham chiếu | Chỉ gate F4-fluency |
| ML5 | WER mức từ ≤ 25%; timestamp lệch ≤ 300ms | Chỉ gate F4-pronunciation + F5 |

**Luật quyết định:**

- **ML1 + ML2 + ML3 là cổng bắt buộc.** ML4/ML5 chỉ gate Feature 4/5 và chạy sau.
- ML2 fail → **đổi adapter STT sang Whisper WASM và chạy lại ML2**, không cắt feature (đây là lý do `SpeechToText` là port ở client).
- ML1 fail về **chất lượng** (JSON/recast) → cắt Feature 3 và mục Upgrade của Feature 4 về mức đơn giản hơn, ghi vào tài liệu này.
- ML1 fail về **độ trễ tăng theo buổi** → bắt buộc hoàn thành context budget (§9) trước khi build bất kỳ feature nào.
- ML3 fail về fallback → TTS là SPOF; không build feature cho tới khi chọn được TTS dự phòng.

### 12.2 Benchmark evidence — Whisper trên mock VPS (đã đo, **không dùng ở v1**)

> **Lưu ý quan trọng:** từ v1, **không dùng Whisper**. IPA check là text-based (Web Speech STT → text → IPA qua G2P). Benchmark này giữ lại như **bằng chứng rằng Whisper có thể chạy trên mock VPS** nếu sau này cần chấm phát âm acoustic (hoặc nếu muốn nâng cấp IPA từ text-based sang acoustic). Không có second-pass, không có xử lý 27 phút sau buổi.

Đo trên mock VPS (§5.1: 3 vCPU, 1904MB RAM, 2GB swap, x86_64, WSL Debian). Audio mẫu: **5.24 phút** (314.6s) giọng tổng hợp espeak-ng (sạch, không phải giọng Việt — đây là **giới hạn trên về độ chính xác** và **giới hạn dưới về thời gian**; giọng Việt thật sẽ WER cao hơn và thời gian xử lý tương đương hoặc lâu hơn).

| Chỉ số | `tiny.en` int8 | `base.en` int8 |
|---|---|---|
| Tải model (lần đầu, cache sau) | 79.3s | 63.4s |
| Thời gian xử lý 5.24 phút audio | 88.0s | 210.0s |
| RTF (audio / xử lý) | **3.57×** | **1.50×** |
| Peak RSS | **491 MB** | **1078 MB** |
| Ước tính cho buổi 40 phút | **~11.2 phút** | **~26.7 phút** |
| WER trên audio sạch (espeak) | ~vài từ/sentence (roundbox, jump, log) | gần như 0 (đúng "brown fox jumps over the lazy dog") |

**Kết luận:**
1. **Whisper (faster-whisper) chạy được trên mock VPS** — cả hai model đều nằm trong RAM 1904MB, RTF > 1.0 (nhanh hơn thời gian thực).
2. **`base.en` là lựa chọn chất lượng** (WER gần 0 trên audio sạch), peak 1078MB — còn ~800MB headroom. Nếu sau này bật acoustic scoring, chạy **tuần tự** (không đồng thời với LLM).
3. **`tiny.en` là lựa chọn an toàn** (491MB, 11 phút cho 40 phút), nhưng WER cao — rủi ro cho pronunciation red-flags và word-level timing.
4. **Khuyến nghị (nếu sau này bật acoustic):** dùng `base.en`, chấp nhận ~27 phút xử lý cho buổi 40 phút (bất đồng bộ). Nếu RAM/time trở thành vấn đề, hạ xuống `tiny.en`.

**Cảnh báo:** audio mẫu là giọng tổng hợp sạch. Giọng tiếng Anh của người Việt sẽ có WER cao hơn đáng kể — đây là lý do nên giữ `WordTiming`/`PronunciationAssessment` là port (adapter có thể đổi sang model khác hoặc cloud free nếu WER không đạt). ML5 (timestamp accuracy trên giọng bạn) vẫn phải chạy trước khi chốt adapter cuối cùng.

---

## 13. Câu hỏi đang mở (chặn việc lập plan)

**Đã đóng** (qua các vòng trả lời): audio được thu và **được lưu có thời hạn** (C1″); auth/người dùng (out of scope — C10); mobile (không, desktop Chrome — §5); tiếng Việt (có — C12 + ML2b); duyệt `conventions.md` nguyên tắc + lib CRUD dùng chung (§11); cơ chế lib CRUD = uv workspace member thường (§11); môi trường đo (WSL `Debian` mock VPS, x86_64 — §5.1); HTTPS/cert là **out of scope** v1 (§13) — chấp nhận rủi ro Web Speech API không chạy trên origin không phải `localhost` nếu deploy ra VPS không có cert; **F5 (Shadowing Drill) hoãn sau v1**; **IPA check ở v1 = text-based** (Web Speech STT → text → IPA qua G2P), **không chạy Whisper**; **không có second-pass**; **duyệt đúng chữ lock `VOICE-1`** vào `conventions.md` (đã thực hiện); thêm hàng `libs/db` vào `docs/monorepo-map.md` (đã thực hiện).

**Còn lại:** không còn câu hỏi chặn lập plan. Các mục còn lại (chọn model LLM, giao thức, schema SQLite, ranh giới C3 thành hàm, evidence register) thuộc §14 — để builder quyết, đã ghi rõ là "builder decides" trong §14.

## 14. Còn lại cho builder

- Chọn model LLM cụ thể và cấu hình lượng tử hoá (ràng buộc: vừa 2GB cùng FastAPI và SQLite).
- Chọn giao thức client↔server (WebSocket nhiều khả năng đủ; WebRTC chỉ khi cần) và shape của message patience policy (C3).
- Thiết kế chi tiết bảng SQLite + schema prompt budget (§9).
- Ranh giới C3 thành danh sách hàm cụ thể: hàm nào ở client, hàm nào ở server, ai giữ state gì.
- Chọn nơi đặt evidence register và format số đo.
- Port `WordTiming`: **không có ở v1** (Web Speech API không cho timestamp; không chạy Whisper). Port vẫn được định nghĩa, adapter bỏ trống. ML5 (nếu sau này bật acoustic) gate xem adapter cuối cùng có đủ tốt không trên giọng bạn.

## 15. Không nằm trong tài liệu này

Trang web hiện có (YouTube caption → `TimedWord` → translate → shadowing) là **sản phẩm khác**. Tài liệu này không sửa nó. Điểm chạm duy nhất đáng chú ý: repo đã có sẵn tư duy "word timing lấy từ nguồn, không từ recognizer", đúng cái mà §8 cần cho F4/F5.
