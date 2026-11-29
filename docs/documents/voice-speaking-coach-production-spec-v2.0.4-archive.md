> **HISTORICAL ARCHIVE (v2.0.4) — SUPERSEDED BY OWNER-APPROVED v2.1 on 2026-11-08.**
> This file preserves the prior canonical draft for audit. Its older self-description as “Canonical specification” and historical technical assumptions are not currently normative. Use [current canonical v2.1](voice-speaking-coach-production-spec-v2.md) and [Decision Log](DECISIONS.md).

---

# Voice Speaking Coach — Production Product & Engineering Specification

> **Canonical specification / Source of Truth**  
> **Version:** 2.0.4-draft  
> **Date:** 2026-11-07  
> **Owner phase sign-off (2026-11-07):** Spec phase / Gate A is complete; proceed to Gate T. Unresolved thresholds and sub-decisions remain individually PENDING and must be resolved in acceptance before implementation. This is not implementation approval.
>
> **Change 2026-11-07 (owner amendments): `docs/documents/DECISIONS.md` is the owner-decision record. Gate 30 now averages valid, validated skill scores and reports the contributing count; the `n=0` presentation is a draft Gate T interpretation. Gate 36 supersedes Gate 6 automatic adaptation: the learner fully controls difficulty and the AI only suggests. Edge TTS replaces Pocket as the selected TTS direction. Gate 50 owner choice is Chrome Desktop Stable with browser-provided STT; the observed test host is Windows 11 x64 build 26200; browser-hosted cloud processing is allowed. Capture exact versions and STT mode per run; Gate T remains in progress for other contract details and physical evidence. Gate A phase is owner-approved complete for transition to T; the document remains a draft baseline while acceptance details are resolved; fixed Qwen 2.5 0.5B via Ollama remains in force.  
> **Language:** Vietnamese (technical terms in English)  
> **Status:** Product direction confirmed; technical design and release gates awaiting implementation/evidence  
> **Scope:** Real-time, audio-first English conversation coach for a single learner in a browser session  
> **Supersedes:** *Design: Single-topic web voice tutor before RAG* (2026-11-04, reconciled 2026-11-06) regarding **product target** and **future architecture**. The older document remains a **historical implementation/evidence snapshot**, not an acceptance standard for this release.

---

## 0. Cách dùng tài liệu

Đây là tài liệu chính để Product, Frontend, Backend, AI/ML, QA và DevOps thống nhất **phải xây gì, hành vi nào là đúng và cần bằng chứng gì để phát hành**. Dùng các từ quy phạm sau:

- **MUST** — yêu cầu bắt buộc trong release tương ứng.
- **SHOULD** — ưu tiên cao; ngoại lệ phải có lý do và test.
- **MAY** — tùy chọn, không phải điều kiện nghiệm thu.
- **Target** — giá trị mục tiêu cần benchmark, **không phải số liệu đã đạt**.
- **Verified** — chỉ khi có log, test artefact hoặc code review mới cập nhật trạng thái này.

### 0.1 Quy tắc thay đổi spec

1. Mọi thay đổi hành vi bắt buộc phải sửa **Requirement ID**, acceptance scenario và test tương ứng.
2. Mọi thay đổi pipeline/model yêu cầu lưu **ADR** (Architecture Decision Record): quyết định, lý do, alternatives, benchmark, rollback.
3. Không gộp kết quả benchmark CPU riêng lẻ với latency E2E; không gộp demo synthetic với device test.
4. Mỗi release phải đóng băng `spec_version`, `code_commit`, `prompt_version`, `model_id`, `dataset_revision`, `LiveKit SDK version`, `runtime config`.
5. Không tự chuyển một `Target` thành `Verified` chỉ vì một test cục bộ chạy thành công.

### 0.2 Tóm tắt quyết định sản phẩm đã chốt

| Key | Quyết định | Trạng thái |
|---|---|---|
| D-001 | Sản phẩm là **production real-time conversational English Speaking Coach**, không chỉ demo STT → LLM → TTS | **Confirmed** |
| D-002 | **Full-duplex/audio-first**, nói tự nhiên và có **barge-in** là core feature | **Confirmed** |
| D-003 | AI duy trì hội thoại theo chủ đề và ưu tiên coaching có chủ đích, sửa lỗi theo ngữ cảnh, rồi hướng dẫn người học thực hành | **Confirmed — Coaching First, Gate 1 in `docs/documents/DECISIONS.md` supersedes the prior Conversation First approval** |
| D-004 | Mục tiêu sư phạm: fluency, naturalness, accuracy, interaction, confidence | **Confirmed** |
| D-005 | Tutor model là **Qwen 2.5 0.5B qua Ollama (single fixed model)**; llama.cpp, LFM và chuyển model runtime **không còn trong scope** | **Accepted 2026-11-07 (product owner)** — llama.cpp decision superseded; xem ADR-005 và minilab research |
| D-006 | **RAG không nằm trên critical path** của real-time MVP | **Confirmed for this spec** |
| D-007 | Learner tự chọn và tự điều chỉnh trình độ; AI chỉ gợi ý level/topic, luân phiên topic; learner được yêu cầu đổi topic | **Approved — Gates 7, 35, 36, 39 in `DECISIONS.md`** |
| D-008 | Chrome Desktop Stable; browser-provided free STT may use browser cloud; headset and speakerphone echo tests required. Current observed test host: Windows 11 x64 build 26200. | **Owner browser/STT choice recorded for Gate 50; acceptance execution pending** |
| D-009 | Tutor speech uses Edge TTS; tutor model remains fixed Qwen 2.5 0.5B through Ollama | **Owner-selected direction; online service, privacy, terms and streaming/cancellation require Gate R evidence** |

---

## 1. Product vision, problem và success criteria

### 1.1 Vision

Một AI English speaking coach có thể **nghe và nói cùng lúc với người học**, ưu tiên coaching có chủ đích và sửa lỗi theo ngữ cảnh, rồi giúp learner thực hành cách diễn đạt trong hội thoại tự nhiên. Coach hiểu mục đích giao tiếp, biết nhường lượt và không ngắt lời giữa câu.

### 1.2 Problem to solve

Người học tiếng Anh thường:

- Biết từ/grammar nhưng nói thiếu trôi chảy, ngập ngừng và khó phản ứng ngay trong hội thoại.
- Diễn đạt đúng ngữ pháp nhưng thiếu tự nhiên hoặc dùng từ không phù hợp ngữ cảnh.
- Ngại nói vì sợ mắc lỗi; feedback quá thường xuyên làm gián đoạn flow.
- Khó có đối tác luyện tập đủ kiên nhẫn, hỗ trợ và có thể luyện lặp lại.

### 1.3 Product outcomes

**Primary:** Người học có thể duy trì hội thoại theo chủ đề, nói nhiều hơn và nhận feedback hành động được.  
**Secondary:** Hệ thống đưa bằng chứng định lượng/định tính về điểm mạnh, các lỗi lặp và bước luyện tập tiếp theo.  
**Not a claim:** Một session không đủ chứng minh trình độ CEFR đã tăng; không báo cáo điểm phát âm/fluency như một phép đo chuẩn hóa khi chưa validate.

### 1.4 North-star và guardrail metrics

| Metric | Định nghĩa | Cách sử dụng |
|---|---|---|
| `learner_speaking_ratio` | Thời lượng learner speech / thời lượng hoạt động của session (loại bỏ network downtime); phải công bố cách đo | Chỉ báo mức độ learner tham gia, không tối ưu một chiều |
| `meaningful_turns` | Số lượt người học diễn đạt ý có nghĩa, theo định nghĩa dataset | Engagement / learning progress |
| `conversation_continuity` | Tỷ lệ lượt AI tiếp nối đúng nội dung và chủ đề | Guardrail tutor quality |
| `correction_precision` | Số correction hợp lệ / tất cả correction chủ động được kiểm tra | Tránh dạy sai |
| `false_interruption_rate` | Lượt agent bị dừng bởi echo/noise/backchannel nhưng user không định ngắt | Guardrail full-duplex UX |
| `end_to_first_audio_p95` | p95 từ cuối user speech đến playback audible đầu tiên | Responsiveness |
| `speech_start_to_agent_stop_p95` | p95 từ user cố ý ngắt đến audio agent thực sự dừng | Barge-in responsiveness |
| `session_completion_rate` | % session kết thúc hợp lệ, không rơi vào stuck/error | Reliability |

Metric cần có `cohort`, `test conditions`, `denominator`, `confidence/uncertainty`. Không dùng một điểm tự chấm của LLM làm North-star độc lập.

---

## 2. Persona, scope và trải nghiệm sản phẩm

### 2.1 Primary persona

- Người học tự chọn trình độ ban đầu **A1, A2, B1 hoặc B2**; không tự đặt default trình độ. Các mức này không phải kết quả đánh giá CEFR.
- Chạy trên desktop web; một learner ↔ một tutor/session.
- Bắt đầu ngay với một chủ đề; không phải cấu hình prompt/model kỹ thuật.
- Voice practice và câu sửa luôn bằng English. Coaching explanation mặc định bằng English và chỉ chuyển sang Vietnamese khi learner yêu cầu.

### 2.2 Core experience

1. Người học chọn trình độ ban đầu và thời lượng **5, 10 hoặc 15 phút** trước khi bắt đầu; không chọn ngầm một giá trị mặc định. Tutor chủ động đề xuất tình huống theo trình độ và luân phiên topic; learner có thể yêu cầu đổi topic. UI công bố privacy và audio setup trước khi xin quyền microphone.
2. Khi voice runtime sẵn sàng, tutor mở đầu bằng English; lúc tutor bắt đầu nói, đồng hồ luyện tập chạy.
3. Trong khi AI phát âm thanh, microphone vẫn được **capture và xử lý** (trừ khi muted); người học có thể **ngắt lời**.
4. Khi learner dừng để suy nghĩ, tutor không tự động cắt lời sai; turn detection phân biệt pause với kết thúc ý định.
5. Tutor ưu tiên coaching có chủ đích. Sau lượt nói, tutor sửa lỗi ảnh hưởng đến giao tiếp, đưa câu đúng và giải thích ngắn bằng English, rồi mời learner nói lại. Lỗi nhỏ được gom cho lúc coaching phù hợp hơn.
6. Nếu lần nói lại chưa đúng, tutor hỏi learner muốn thử lại hay tiếp tục hội thoại. Sau một lời nhắc nhẹ khi learner im lặng hoặc không retry, tutor tiếp tục mà không bắt buộc lặp lại.
7. Learner có thể yêu cầu đổi topic, lặp lại, nói chậm, giải thích hoặc sửa câu. Manual Pause dừng cả hội thoại và đồng hồ; Resume dùng phần thời gian còn lại.
8. Khi learner chủ động kết thúc sớm, phiên dừng ngay và không tự mở review. Khi hết giờ, để lượt đang diễn ra kết thúc theo policy đã duyệt rồi hiển thị visual report, không đọc báo cáo bằng giọng nói.

### 2.3 In scope (Release R1)

- Real microphone → WebRTC audio transport → voice pipeline → STT/VAD → fixed Qwen 2.5 0.5B via Ollama → Edge TTS → speaker. The selected browser STT mode is Chrome-provided recognition; browser-hosted cloud processing is allowed. The actual Chrome version and processing mode are recorded per run.
- Topic-based, unscripted one-to-one English speaking coaching with a learner-selected initial level. The learner fully controls difficulty; the AI may suggest a level but never changes it automatically, including mid-session.
- True barge-in, user pauses, backchannels, false interruption recovery, echo/noise policy.
- Teaching policy, post-turn contextual correction, retry/recovery, English-first coaching explanations, uncertainty handling and requested pronunciation modeling.
- On-screen structured report at normal timer expiry; quantitative skill scores and progress only after the rubric and evidence method are approved and validated.
- Transcript/timeline and accessible controls. Do not persist raw audio. Store other learner data only under the approved consent and learner-controlled save/delete policy; exact retention rules remain open.
- Structured telemetry, model quality evaluations, security/authorization và recovery.
- Pilot trên device/browser/network xác định, có đường nâng cấp để public production.

### 2.4 Out of scope (R1)

- RAG, vector DB, ingestion/retrieval pipeline, course authoring tool.
- Native mobile app; multi-user group classes; real-time video avatar.
- Automatic phoneme-level mispronunciation diagnosis **cho đến khi** có assessor/audio evidence được đánh giá false positive/negative.
- Chuẩn hóa chứng chỉ CEFR/IELTS score; tuyên bố điểm chuẩn hóa chưa validation.
- Browser-local LLM inference; thay đổi toàn bộ giao diện ngoài voice flow.
- User account đầy đủ, subscription/payment; **tuy nhiên** auth/authorization tối thiểu cho session/token là **in scope**.

---

## 3. Baseline hiện tại và khoảng cách tới target

> **Nguồn**: legacy spec cập nhật 2026-11-06 do chủ dự án cung cấp. Các dòng `VoicePage.tsx`, `livekit_agent.py` bên dưới là **đường dẫn/line pointer trích từ tài liệu cũ**, chưa xác minh bằng source code trong lần soạn v2 này.

| Thành phần | Baseline theo legacy spec | Gap bắt buộc đóng |
|---|---|---|
| Input | Browser Web Speech API (`en-US`) lấy **final transcript** | Continuous WebRTC audio track reaches the voice pipeline; browser SpeechRecognition supplies transcript events and may use local or browser-provider cloud processing; full-duplex interruption cannot depend only on final transcripts |
| Transport | Text `lk.chat` qua LiveKit, WS fallback | LiveKit WebRTC microphone track là **primary**; WS text chỉ fallback được gắn nhãn degraded |
| Agent | `AgentSession(stt=None, vad=None)` và `RoomOptions(audio_input=False)`; `livekit_agent.py:146-150` | Integrate browser STT events with server-side VAD/turn orchestration; do not add server STT without a new owner decision |
| Barge-in | Client drop finals trong khi `agentSpeaking` + 300 ms; `VoicePage.tsx:158-164` | Speech-start/candidate interruption, audio stop/cancel, recovery, no ghost turn |
| LLM | Qwen 2.5 0.5B qua Ollama, single fixed model | Runtime minilab favored Ollama on warm median/TTFT; conversation quality and voice E2E remain unverified |
| LLM (history) | ~~Qwen2.5-0.5B Q4_K_M hoặc LFM2.5-350M Q4_K_M qua Ollama, chuyển model giữa turns~~ — dual-baseline và model switching bị loại khỏi normative scope ngày 2026-11-07 (product owner); giữ lại đây làm history, không phải acceptance standard | — |
| TTS | Pocket 7M truyền LiveKit audio (legacy-spec baseline; current dirty source not treated as verified) | Owner-selected Edge TTS through server-side `edge-tts`; online service, chunk streaming/cancel, audio queue flush, latency and privacy behavior need verification |
| Tutor | Prompt riêng LiveKit và WS | Shared, versioned tutor policy; dialogue engine + coaching policy |
| Session | Single-session in-memory guard; từng stale 409 | Lease/expiry + room reconciliation + deterministic cleanup |
| E2E | Synthetic và isolated CPU metrics; chưa có target-route warm first-audio row | Device test, latency traces, interruption/echo dataset |
| Network | HTTPS Funnel signaling, Tailscale media/private SFU | Pilot route verify; public deployment phải có TLS, ICE/TURN, auth và security review riêng |

### 3.1 Evidence hygiene

- Không dùng số cũ `Qwen TTFT ~133 ms`, `LFM ~84 ms`, `Pocket TTFA ~16–61 ms` như bằng chứng production E2E.
- Các test Zipformer/continuous mic trong báo cáo 2026-11-04 chỉ là **historical prior art**, không chứng minh current app đang dùng audio pipeline.
- Chưa xác nhận session full-duplex, p95 latency trên thiết bị thật, trên thiết bị Tailscale thứ hai, Ollama single-model path hoặc media recovery. Runtime minilab không chứng minh voice E2E. (History: llama.cpp cutover và Qwen↔LFM model switching đã bị loại khỏi scope.)
- **Migration MUST maintain working text-only path behind feature flag for rollback**, nhưng text-only không được coi là đạt full-duplex acceptance.

---

## 4. Target architecture (audio-first)

```mermaid
flowchart TD
    U[Learner browser<br/>Mic / Speaker / Captions] <-->|WebRTC audio| LK[LiveKit SFU / Room]
    LK <-->|Incoming audio / Outgoing TTS audio| AG[AgentSession + RoomIO]
    AG --> PRE[Audio preprocessing<br/>AEC client / NS / AGC]
    PRE --> V[VAD + turn detector]
    U --> STT[Chrome Web Speech API<br/>browser provider may be remote]
    V --> ORCH[LangGraph Conversation Orchestrator<br/>turn manager + interruption policy + trace events]
    STT --> ORCH
    ORCH --> CONTEXT[Topic state + rolling context]
    CONTEXT --> LLM[LangChain LLM adapter → Ollama<br/>Qwen 2.5 0.5B, single fixed model]
    LLM --> OUT[Response policy<br/>coaching-first; learner controls level]
    OUT --> TTS[Edge TTS online service<br/>cancel + flush to verify]
    TTS --> AG
    ORCH -.-> COACH[Coach evaluator<br/>non-blocking feedback]
    COACH -.-> SUMMARY[Session summary / feedback]
    AG -.-> OBS[Traces + metrics + audit events]
    ORCH -.-> OBS
```

**Architectural principles:**

1. **Media-first:** Browser publishes user microphone track; no dependency on final Web Speech transcript to trigger interruption.
2. **Full duplex:** Listening remains active while agent speaks. `listening` and `speaking` **không phải** hai trạng thái loại trừ nhau.
3. **Interruptible:** Speech output controlled by a cancellable `response_id`; interrupt MUST stop audible playback and prevent stale chunks from replaying.
4. **Latency-aware:** TTS should emit audio incrementally; do not require full LLM text or full WAV before playback. The existing `edge-tts` adapter collects all audio bytes; Edge TTS streaming into LiveKit and reliable cancellation must be proven in Gate R before production implementation.
5. **Coach non-blocking:** Analysis for summary/error tracking SHOULD run asynchronously relative to active conversation, never block first audible response.
6. **One source of tutor policy:** LiveKit and fallback transport reference same prompt + version + safety/learning policy.
7. **Fixed tutor model:** Keep Qwen 2.5 0.5B via Ollama as the only tutor model in this scope. If it fails the quality gate, block release; no alternate model or split model roles without a new owner-approved scope. STT/TTS adapters still require measured quality and latency.
8. **Telemetry and session security by design:** Include trace IDs and authorization from start, not after pilot.
9. **API orchestration and tracing:** Use LangChain + LangGraph for tutor API calls and turn orchestration/tracing. Do not call a provider SDK directly from application code; validate the LangGraph-to-LiveKit adapter against the pinned SDK contract before implementation.

### 4.1 Data plane vs control plane

| Plane | Responsibility | Data |
|---|---|---|
| **Media data plane** | Input/output audio transport, buffering | WebRTC audio frames; audio tracks |
| **Inference plane** | STT, VAD, turn detection, LLM, TTS | Audio features, transcript hypotheses, tokens, speech chunks |
| **Control plane** | Join/leave, mute, interrupt, model status, errors, session lease | Authenticated versioned events |
| **Learning plane** | Topic, dialogue decisions, coaching, feedback | Conversation turns, rubric, learner preferences |
| **Observability plane** | Traces, counters, errors, QoS | Non-sensitive event metadata by default |

### 4.2 Audio capture and acoustic assumptions

- Capture microphone with browser-supported acoustic echo cancellation (`echoCancellation`), noise suppression, and automatic gain control where appropriate; these are **requested capabilities, not guarantees**.
- Server audio preprocessing/VAD and browser STT must not assume client AEC always works.
- Distinguish: **user voice**, **agent playback leakage**, **background noise**, **backchannel**.
- **Initial supported browser:** Desktop Chrome. The initial physical acceptance row is Windows 11 x64 + Chrome Desktop Stable. Browser-provided STT may use the browser provider cloud; disclose this in the microphone notice. Record exact Chrome version/build, STT language and observed mode each run. Other browsers are outside initial acceptance scope.
- Both headset and speakerphone setups are in scope. Run echo tests for both; do not claim speakerphone support without passing its echo cases.
- Keep a log of device `sample_rate`, browser, network route, media protocol and audio preprocessing settings without saving raw audio.

### 4.3 Turn detection policy

**Required input:** server receives the continuous WebRTC audio track for full-duplex interruption and recovery. Browser STT transcript events and server VAD speech-start/end events are correlated with the turn; the browser STT provider may process remotely.  
**Policy:**

- During learner speech, use endpointing tuned for learners who pause/hesitate; avoid truncating clauses after short silence.
- During agent playback, detected speech start triggers **candidate interruption**; confirm with VAD/semantic signal, then **duck/pause** and/or cancel agent audio according to configured policy.
- Short backchannels (“mm-hmm”, “yeah”, “right”) should not automatically create new user turn or discard tutor reply.
- When false interruption detected, recover/resume safely; no replay from an old queued response after a confirmed new turn.
- No speech, STT empty/uncertain, noise, cough and duplicate finals do not lead to hallucinated corrections.
- Detect and log `overlap_duration_ms`, `barge_in_detect_ms`, `audio_stop_ms`, `false_interruption`, `endpointing_delay_ms`.

**Spike/ADR needed:** compare `VAD-only`, `STT endpointing` and (if supported/deployable) dedicated turn detector. Select by measurement of latency, early cutoff, false interruption, CPU/RAM and installation constraints; do not assume any cloud inference path works offline.

### 4.4 Cancel semantics and race conditions

- Every agent reply MUST have immutable `response_id`, `turn_id`, `generation_epoch`.
- On confirmed barge-in: increment epoch, stop playback, signal cancellation to TTS/generation, flush stale audio queue, suppress all late chunks whose epoch is outdated.
- If user interrupts during model prefill, late first-token/audio events from abandoned reply MUST be dropped.
- If two overlapping interruption events occur, handle idempotently.
- A final transcript from STT may arrive after interruption; commit once using `turn_id` + sequence dedupe.
- Partial captions never trigger irreversible corrections before STT commit.

---

## 5. Dialogue engine và teaching design

### 5.1 Coaching first, practiced in conversation

**Invariant:** Prioritize intentional coaching and contextual correction, then give the learner a chance to practice in conversation. Correct communication-impacting errors after the learner finishes the turn; collect minor errors for later coaching. Every correction MUST preserve the learner's intended meaning and MUST not turn the session into forced repetition.

Conversation behavior:

- Speak naturally, with short and level-appropriate turns; be curious and answer what learner actually said.
- Follow one topic as a context anchor, not a fixed question list. Allow related branches and return softly when appropriate.
- Ask **at most one main follow-up question** per normal tutor turn; a reply can also be acknowledgment/reflection without a question.
- Follow the learner-selected level. The learner controls difficulty and may change it during a session; the AI may suggest a level but MUST NOT change it automatically. This Gate 36 owner amendment supersedes Gate 6's earlier automatic-adaptation behavior.
- Allow user interruption, clarification, correction request, slow speech, rephrase and repetition.
- Avoid unearned praise, overcorrection, patronizing language and generic fillers.
- Do not invent life experiences or personal facts; if roleplaying, make scenario clear.

### 5.2 Conversation state schema (logical)

```yaml
conversation:
  topic_id: travel_in_london
  topic_label: Travel in London
  learner_level: learner_selected # A1 | A2 | B1 | B2; no silent default
  speaking_language: en
  support_language: en             # change to vi only on explicit learner request
  scenario: free_conversation     # may transition to roleplay/practice
  goal_ids: [describe_past_trip, ask_followup, share_opinion]
  topic_subthread: memorable_places
  dialogue_phase: explore         # warmup | explore | guided_practice | wrapup
  learner_preferences:
    correction_mode: severity_and_ability
    speaking_speed: normal
  evidence:
    recurring_errors: []
    useful_expressions: []
    pronunciation_requests: []
  turn_count: 0
  context_window_policy: rolling_summary
```

Logical schema only; implementation may use typed models/DB. Structured learner data SHOULD be separate from raw LLM conversation tokens.

### 5.3 Teaching strategies

| Learner behavior | Response policy |
|---|---|
| Small grammar error, meaning clear | Queue it for a later coaching moment |
| Error harms communication | After the learner finishes, give a corrected English sentence and short English explanation, then invite one retry |
| Phrase unnatural but understandable | Queue a grounded natural alternative for a later coaching moment |
| User explicitly says “correct me” | Give an accurate correction after the learner finishes, explain briefly in English, and invite a retry |
| Retry is still incorrect | Ask whether the learner wants to try again or continue; respect the choice and do not require further repetition |
| Learner is silent or does not retry | Give one gentle reminder, then continue without treating retry as a prerequisite |
| Hesitation or word search | Wait; offer a word or phrase starter when requested; do not finish sentences prematurely |
| User asks “repeat / slower” | Repeat relevant content or TTS at supported slower cadence |
| Unclear/noisy recognition | Ask clarification rather than confidently diagnosing their grammar |
| Pronunciation coaching | Model target pronunciation; acoustic error claims require verified audio assessor/evidence |
| Topic drift | Accept relevant tangents; guide back only when useful |
| User interrupts tutor | Stop speaking and respond to new intent without punishing the interruption |

**Correction count:** The coach chooses corrections by communication impact and the learner's demonstrated ability. No per-turn count or turn-frequency limit is approved. Do not add one as a default; the owner review may set a limit later.

### 5.4 Example expected behavior (not fixed script)

**Learner after finishing a turn:** “Yesterday I go London with my friends.”  
**Coach, if the error is selected for correction:** “A clearer version is: ‘Yesterday, I went to London with my friends.’ We use ‘went’ for the past. Could you try saying that again?”  
For a lower-impact issue, queue the correction for a later coaching moment. Do not use an unapproved numeric severity cutoff.

**User:** “I, uh, I think ... [pause] ... the city was really busy.”  
**Tutor:** Do not jump in during ordinary thinking pause; on completed thought, acknowledge the city experience.

**User interrupts while tutor is speaking:** “Wait, what does ‘crowded’ mean?”  
**Tutor:** Stop current audio, briefly explain “crowded”, then invite the learner to continue.

### 5.5 Pronunciation evidence policy

- STT transcript is **not** acoustic evidence of exact phoneme correctness.
- Text-to-IPA/G2P can provide **target pronunciation** but cannot prove learner mispronounced a sound.
- R1 supports pronunciation **modeling, explanation, minimal-pair practice and requested repeats**; if no validated assessor, MUST say that acoustic scoring is unavailable or avoid scoring altogether.
- R2 MAY add acoustic pronunciation assessor with frozen minimal-pair dataset, speaker diversity and FP/FN calibration. The product MUST not call text-based speculation a pronunciation measurement.

### 5.6 Coach summary

At normal timer expiry, show a visual report with:

1. Speaking strengths.
2. Prioritized corrections and natural alternatives, grounded in a reliable learner utterance.
3. One key improvement for each report section.
4. One actionable next practice goal.
5. Six criterion-based 0–100 skill scores only after the rubric, evidence, calibration against an expert-labeled dataset, and quality threshold are approved and validated. Use transcript and conversation context for supported dimensions; pronunciation requires validated audio evidence. Show `N/A` with a reason when evidence is insufficient. Overall Speaking is the arithmetic mean of valid, validated skill scores in this report; state the count as `n/6`. Exclude `N/A` dimensions. If `n=0`, Overall has no defined mean; displaying `N/A` is a draft acceptance interpretation pending Gate T review.
6. Personal progress against both the first eligible and immediately previous eligible session only when topic, rubric, and model/rubric versions are comparable. Show score-point and relative-percent changes; show percentage as `N/A` when the reference score is zero. Do not compare scores across uncalibrated versions.

Write the report in English by default; switch to Vietnamese only on explicit request. Do not speak the report. Do not automatically show a report after learner-initiated early end or confirmed disconnect. Score eligibility uses actual learner speaking time, not session wall-clock time; the minimum remains unapproved. Report retention and retrieval remain subject to the approved consent and retention policy.

### 5.7 Shared prompt contract

All active transports MUST reference a **single versioned tutor-policy template**, for example:

```text
SYSTEM / ROLE
You are an English speaking coach who practices through a natural conversation.
Primary objective: give intentional, contextual coaching that helps the learner speak more clearly and naturally.
Learner-selected level: {level}; coach in English. Explain in Vietnamese only when explicitly asked.

TURN POLICY
- Preserve the learner's meaning and keep practice conversational; do not use a fixed quiz script.
- Usually ask at most one relevant follow-up question.
- Keep spoken replies concise; allow the learner to speak more than you.
- When asked, slow down, repeat, clarify, or offer an expression.
- Accept interruption and follow the new learner intent.

CORRECTION POLICY
- Correct communication-impacting errors after the learner finishes the turn; queue minor errors for later coaching.
- Give a corrected English sentence, a brief explanation, and an explicit invitation to retry.
- If the retry is still incorrect, let the learner choose another retry or continuing the conversation.
- Do not require retry completion to continue.
- Do not assume a correction-count limit; the owner has not approved one.
- Preserve the learner's intended meaning.
- Never claim to hear a phoneme error without validated audio evidence.
- If recognition is uncertain, ask for clarification.
- Do not fabricate learner history or assessment scores.

OUTPUT POLICY
- Generate natural spoken text for TTS (avoid tables, markdown, long lists).
- Prefer short clauses that can be streamed promptly.
- Stay within the active topic but follow meaningful tangents.
```

Prompt alone is **not sufficient** to enforce barge-in, turn-taking or accurate measurement; these are orchestration/test responsibilities.

---

## 6. Functional requirements (traceable)

| ID | Priority | Requirement (MUST unless stated) | Acceptance evidence |
|---|---|---|---|
| VOICE-001 | P0 | Mic captured/published to LiveKit as continuous audio track during active session | WebRTC track test + device trace |
| VOICE-002 | P0 | Input continues while tutor TTS is audible (true duplex) | During-TTS user audio capture trace |
| VOICE-003 | P0 | Intentional user interruption stops audible tutor audio and accepts new turn | Barge-in E2E, verified audio timestamps |
| VOICE-004 | P0 | Agent must not treat its own echo as learner turn | Echo test matrix; declared supported setup |
| VOICE-005 | P0 | Turn detector handles pauses, uncertainty and silence without premature cutoff | Pauses/noise test set |
| VOICE-006 | P0 | Cancelled reply chunks cannot leak into later reply | Generation epoch stale-chunk test |
| VOICE-007 | P0 | Text captions and playback follow same response/turn lineage | Transcript/audio synchronization checks |
| VOICE-008 | P1 | Muting prevents microphone publication/processing as expected; UI shows status | Mic permission/mute E2E |
| VOICE-009 | P1 | Visible stop/end session and explicit current statuses | UI/device/a11y E2E |
| CONV-001 | P0 | 10–15 minute coherent topic conversation without fixed-script dependency | Human-rated multi-turn test |
| CONV-002 | P0 | Tutor responds to meaning and asks one appropriate main follow-up at most | Dialogue rubric |
| CONV-003 | P0 | Follow-up adapts to answer, not static next line | Branching scenario test |
| CONV-004 | P1 | “Repeat”, “slower”, “rephrase”, “what does X mean” work naturally | Intent scenarios |
| COACH-001 | P0 | Accurate, selective corrections without destroying conversation flow | Correction dataset + human labels |
| COACH-002 | P0 | No invented acoustic diagnosis from text alone | Adversarial pronunciation cases |
| COACH-003 | P1 | Recovery/hints when learner struggles | Guided-practice scenarios |
| COACH-004 | P1 | Grounded, actionable end-session feedback | Summary review + attribution checks |
| COACH-005 | P0 | Correct communication-impacting errors after the learner turn; invite retry, then honor the learner's retry/continue choice | Approved coaching and retry scenarios |
| ONBOARD-001 | P0 | Learner selects A1/A2/B1/B2 without a silent default and controls any level changes; AI only suggests difficulty, proposes a level-appropriate rotating topic, and honors topic-change requests. | Onboarding and topic scenarios |
| SESSION-001 | P0 | Learner chooses 5/10/15 minutes; wall-clock timer starts at approved runtime-ready/tutor-speech boundary and pauses only on Manual Pause | Timer and pause/resume scenarios |
| SESSION-002 | P0 | Apply approved timer-expiry handoff; early end and confirmed disconnect end without automatic report | Session lifecycle scenarios |
| REPORT-001 | P1 | Show structured visual report at normal expiry; suppress unvalidated scores and mark insufficient dimensions `N/A` | Report and evidence-boundary scenarios |
| PLATFORM-001 | P0 | Session lease/cleanup after crash, disconnect and tab close | No stale-409 test without restart |
| PLATFORM-002 | P0 | Server validates authorization on room/token/session operations | Security integration tests |
| PLATFORM-003 | P0 | Real-device turn-level trace with p50/p95 and raw test rows | Benchmark artifact |
| PLATFORM-004 | P1 | User-friendly retry and degraded fallback, never silent failure | Failure injection tests |
| PLATFORM-005 | P1 | Keyboard/screen-reader and text equivalents for audio content | A11y audit |
| PLATFORM-006 | P0 | Audio/transcript privacy notice and retention policy implemented | Privacy/data flow audit |

---

## 7. Runtime state machines and control contracts

### 7.1 Orthogonal states

**Do not model** `listening` vs `agentSpeaking` as mutually exclusive at the session level.

- **Session lifecycle:** `idle → connecting → active → recovering → ending → ended`, with `error` where unrecoverable.
- **Microphone:** `permission_required | enabled | muted | failed`; in `active + enabled`, inbound processing continues during TTS.
- **User activity:** `silent | speech_candidate | speaking | end_candidate | committed`.
- **Agent output:** `idle | generating | streaming_audio | cancelling | completed | failed`.

### 7.2 User interruption sequence

```mermaid
sequenceDiagram
    participant U as Learner
    participant B as Browser / LiveKit
    participant V as VAD / Turn detector
    participant O as Orchestrator
    participant T as LLM / TTS
    U->>B: Speaks while tutor audio plays
    B->>V: Continuous mic audio frames
    V->>O: candidate_user_speech_started
    O->>B: Duck/pause audio (configurable)
    V->>O: confirmed interruption / meaningful new turn
    O->>T: Cancel response_id; increment epoch
    O->>B: Stop playback and flush old chunks
    V->>O: User turn committed
    O->>T: Generate next reply with new turn_id
    T-->>B: New TTS chunks with current epoch
    B-->>U: Playback new reply
```

**Important:** Candidate user speech and confirmed interruption are distinct to avoid noise/backchannel triggering destructive cancellation. Rollback/resume logic is required if candidate is false. `audio_stop` timestamp MUST represent last audible output, not merely a cancellation command.

### 7.3 Event envelope (proposed API/telemetry contract)

```json
{
  "schema_version": "1.0",
  "session_id": "<opaque session id>",
  "turn_id": "<opaque turn id>",
  "response_id": "<opaque response id or null>",
  "generation_epoch": 12,
  "seq": 37,
  "event_type": "agent.audio.stopped",
  "occurred_at": "<UTC ISO-8601 timestamp>",
  "monotonic_ms": 1234567,
  "clock_domain": "browser",
  "trace_id": "<trace id>",
  "payload": {
    "reason": "user_barge_in",
    "audio_queue_flushed": true
  }
}
```

`session_id`, `turn_id`, `response_id`, `seq` and `generation_epoch` have separate semantics. A transport can be retried without replaying committed text/audio. **Cross-host clocks cannot be naively subtracted**: measure same-clock intervals where possible; calibrate offsets or include timing uncertainty for cross-machine traces.

### 7.4 Event taxonomy (minimum)

- Session: `session.start_requested`, `session.ready`, `session.recovering`, `session.ended`, `session.failed`.
- Audio input: `mic.enabled`, `mic.muted`, `user.speech_started`, `user.speech_ended`, `user.turn_committed`, `user.no_speech`.
- Agent: `agent.generation_started`, `agent.first_token`, `agent.tts_first_chunk`, `agent.playback_started`, `agent.audio.stopped`, `agent.response_completed`, `agent.response_cancelled`.
- Interruption: `interrupt.candidate`, `interrupt.confirmed`, `interrupt.false_positive`, `interrupt.recovered`.
- Coaching: `coach.correction_proposed`, `coach.correction_displayed`, `coach.summary_ready` (no raw sensitive content in production logs by default).

### 7.5 Session lifetime/reconciliation

- Server creates signed, scoped, short-lived room access credentials. Joining requires authorization tied to session owner/temporary identity; opaque UUID alone is not authorization.
- Maintain lease with TTL/heartbeat or reconcile API registry with LiveKit presence/worker lifecycle.
- On explicit end: stop media, cancel agent, close room/session, clear server guard idempotently.
- On `pagehide`/tab close/network loss: invoke best-effort end + backend expiry/reconciliation. Never depend only on `sendBeacon` delivery.
- Tab switch/minimize MAY preserve live session per existing product behavior; expose microphone/audio indicators. Add product policy for background mic usage.
- Reopen must create a new valid session **without restarting backend**; stale 409 must be recoverable.
- Single fixed tutor model (Qwen 2.5 0.5B via Ollama): server acknowledges the configured model/runtime on session start and turn path; any unsupported model request MUST be rejected with a clear message and MUST NOT change generation or route to another provider. No runtime model switching exists in product scope. (History: the 2026-11-07 llama.cpp decision and pre-2026-11-07 Qwen↔LFM switching text are superseded.)

### 7.6 Practice timer and session end

- Before practice starts, the learner chooses **5, 10, or 15 minutes**. Do not silently select a duration.
- Start the timer when the voice runtime is ready and the tutor begins speaking. Count wall-clock time continuously, including learner speech, tutor speech, coaching, and ordinary waiting.
- A learner-initiated Manual Pause pauses both the conversation and timer. Resume continues with the remaining time. No other pause behavior is approved.
- At expiry during learner speech, let the learner finish. The tutor may give one short acknowledgment, but must not ask a new question or start another coaching cycle.
- At expiry during tutor speech or retry, let the current tutor turn finish, then move to the report without opening another turn.
- A normal, on-time session transitions to the visual report, with `N/A` for dimensions that lack sufficient scoring evidence. Learner-initiated early end and confirmed disconnect end the session immediately without automatically showing a report.
- The exact runtime-ready event, disconnect confirmation threshold, pause event boundary, countdown UX, and timer persistence remain open.

---

## 8. UI/UX requirements

### 8.1 Main screen

- Topic label, selected 5/10/15-minute duration and active timer; do not set an implicit duration default.
- Status indicators (`Connecting`, `Listening`, `You are speaking`, `Coach responding`, `Recovering`, `Error`).
- Obvious **Mute**, **Pause**, **Resume**, **Stop/End**, **Repeat** (where supported), transcript/captions toggle, and privacy indication.
- Speaker/microphone activity separate; simultaneous activity is legal in duplex.
- Transcript distinguishes **learner recognized text** and **coach response**; uncertain transcripts visually flagged rather than corrected with false certainty.
- Nonintrusive correction card can appear alongside ongoing dialogue, without blocking response audio.
- At normal timer expiry, show the grounded visual coaching report. Do not read it aloud; do not show it automatically after early end or confirmed disconnect.

### 8.2 Error and recovery matrix

| Error | Required behavior |
|---|---|
| Microphone denied/unavailable | Explanation + retry permission/device guidance; no fake listening state |
| ICE/WebRTC/media unreachable | Separate signaling vs media diagnosis; recovery/reconnect; clear failure |
| STT unavailable/timeout | Inform and retry; no fabricated transcript; option to end or clearly marked degraded text mode |
| LLM cold load / memory error | Visible loading/error, cancellation safe, restore valid model if possible |
| TTS interrupted / backend failure | Stop safely; keep text if available, show audio failure; no stale queue playback |
| Echo/ghost turn | Deduplicate, flag for instrumentation; avoid phantom user correction |
| Session ends unexpectedly | Graceful terminal state; stale guard expires automatically |
| Browser/device unsupported | Supported browser recommendation; not silent feature regression |

### 8.3 Accessibility

- Keyboard accessible every control, meaningful names/roles/values, focus management, visible indicators and announced status changes.
- Transcript remains available as a text equivalent for generated audio, subject to privacy preference.
- User can stop/pause autoplay audio; controls work even when audio output fails.
- Verify against applicable **WCAG 2.2 AA** requirements through actual audit before making a compliance claim.

---

## 9. Non-functional requirements and proposed SLOs

> Các ngưỡng dưới đây là **engineering proposals** trừ PERF-01 p95 ≤ 2.0s, đã được owner duyệt ở Gate 49. Chúng **chưa đo được trên production target route**; không dùng ngưỡng chưa duyệt làm điều kiện PASS. Không dùng ngưỡng quá khó để che giấu lỗi bằng loại bỏ mẫu.

| ID | Metric | Proposed target | Gate |
|---|---|---|---|
| PERF-01 | Warm speech-end → first audible playback (same device) | p95 ≤ **2.0s** (approved product target; feasibility, sample count, and test matrix still require review) | Pilot evaluation: report pass/fail; feasibility review before GA |
| PERF-02 | Intentional speech-start → agent audible stop | Proposed p95 ≤ **300ms** for confirmed simple interrupt conditions; not owner-approved | Measure and report; not a Gate T acceptance threshold |
| PERF-03 | Reconnect after transient network loss | Recovery without duplicate audio/turns | 100% critical test scenarios |
| PERF-04 | Real consecutive conversation | ≥ **15 minutes** with no manual reset, ≥ **20 meaningful learner turns** | Device E2E gate |
| QUAL-01 | Correct, relevant response | ≥ 90% on labeled core cases | Candidate quality gate |
| QUAL-02 | Correction precision | ≥ 90% on labeled correction cases, zero critical meaning reversals in gate set | Candidate quality gate |
| QUAL-03 | Invented acoustic diagnosis | **0 cases** in fixed adversarial set | Critical gate |
| QUAL-04 | Topic continuity | ≥ 90% of multi-turn samples judged coherent/contextual | Human-rated gate |
| QUAL-05 | False interruption / premature cutoff | Threshold to be set after baseline; publish rates for headphone + speakerphone separately | Must measure; cannot omit |
| REL-01 | End/reopen after abnormal close | No permanent stale-409; no API restart | Critical gate |
| SEC-01 | Unauthorized token/session access | **0 critical bypasses** | Critical gate |
| PRIV-01 | Notice, consent and retention/deletion implemented | 100% required privacy cases | Critical gate |

**Sampling proposal:** Use at least **50 labeled conversational turns on the fixed Qwen/Ollama runtime** and **50 measured warm turns** on each proposed supported device/network configuration; increase toward ≥100 when evaluating a stringent p95 SLO or GA. The sample count and latency protocol still need QA/owner approval before Gate T. Report raw rows, CI/uncertainty, distribution/tail behavior, cold-start separately and any excluded samples with reasons. A small sample does **not** establish production reliability.

**Latency definitions:**

- `speech_end`: last meaningful audio sample of the learner utterance (specify VAD/ground-truth labeling convention).
- `transcript_ready`: first committed final transcript suitable for response generation.
- `first_model_token`: first generated token on actual model path.
- `first_tts_chunk`: first stream chunk produced server-side.
- `first_audible_audio`: actual browser playback start, not service response timestamp.
- `audio_stop`: last audible tutor playback after confirmed user interruption.
- `response_complete`: full response completed or cancelled, with reason.

Instrumentation MUST keep request/turn lineage and clock domains intact. Do not sum unrelated component medians; calculate E2E distribution from matched turns.

---

## 10. Security, privacy, deployment and operations

### 10.1 Security minimum for pilot

- Secure server-side generation of LiveKit JWT/token with narrow room/identity permissions and short expiry; user-supplied `user_id`/`room` alone must not grant room creation/token issuance.
- Session ownership must be verified on create/join/end/model operations, with authenticated identity or scoped ephemeral pilot credential.
- Rate-limit session/token/LLM endpoints; protect against cost/CPU exhaustion and session takeover.
- Secrets MUST NOT be stored in frontend, browser logs, repo or plaintext debug dumps.
- All signaling and application control connections use TLS; media follows WebRTC secure transport.
- Input size, audio duration, transcript size, event payload validation and API abuse tests.

### 10.2 Privacy/data policy

- Show microphone processing notice before first grant, disclosing that browser STT may send audio to the browser provider for cloud processing, plus any server/third-party processing.
- Do not persist raw microphone audio.
- Store other conversation data only with learner consent. The learner controls whether to save or delete history under the approved policy.
- The exact retention periods, deletion behavior, consent UI and report retrieval policy remain open. In-memory processing still counts as processing and must be disclosed.
- Do not store raw audio recordings, including for evaluation. Store transcripts or other conversation data only with learner consent, access control, approved retention/deletion, and redaction of secrets/personal identifiers. Edge TTS is an online service: text submitted for speech synthesis leaves the app server for a Microsoft-operated service; the notice and consent flow must identify this third-party processing. Validate exact service data handling and terms before release.
- Do not claim compliance with any specific privacy law without legal/security review.

### 10.3 Deployment separation

- **Private pilot:** Debian/WSL server, Ollama serving Qwen 2.5 0.5B, Edge TTS online synthesis, LiveKit, web HTTPS Funnel and Tailscale media; all with verified media routing and resource constraints.
- **Public production:** a separate release architecture gate for reachable public ICE/TURN endpoints, TLS certificates, firewall, load balancer/proxy, auth, health checks, monitoring, scaling and DDoS/cost controls.
- LiveKit ports/config vary with deployment; confirm actual `7880` signaling/proxy, `7881` ICE/TCP, `50000–60000` ICE/UDP or `7882` UDP mux, optional TURN `3478/5349`, rather than blindly opening everything on the public Internet.
- Log actual ICE candidate/protocol and route for each benchmark. Signaling success **does not** prove media reachability.
- CPU/RAM allocation to Ollama + STT + VAD + TTS + agent under concurrent load MUST be measured. Initial concurrency limit SHOULD be 1 until proven otherwise.

### 10.4 Operational monitoring

Metrics/traces at minimum:

- Session creation/join/connected/ended errors; active/expired leases.
- WebRTC join time, packet loss/jitter/RTT, candidate type, reconnects.
- STT partial/final latency and empty transcript rate; VAD events and false triggers.
- LLM TTFT, tokens/sec, load time, context window, error/cancel rate.
- TTS first chunk/real playback, playback queue depth, cancellation and stale-chunk attempts.
- Tutor content quality sampling with opt-in and privacy safeguards.

Alerts should prioritize **session stuck**, **systematically high first-audio latency**, **TTS failures**, **media routing regressions** and **unauthorized access**. Release must have rollback path to stable mode with honest feature labeling.

---

## 11. Test strategy và release gates

### 11.1 Test layers

1. **Unit/component:** model/adapter contracts, turn state transitions, final dedupe, epoch cancellation, prompt selection, correction policy rules.
2. **Deterministic simulation:** fake audio, timeline-controlled VAD/STT/TTS streams, race/reordering events, rapid starts/stops.
3. **Browser E2E with actual audio I/O:** Desktop Chrome, real mic and speaker; run both headset and speakerphone echo cases. Gate 50 must be resolved before expanding physical acceptance to more browsers.
4. **Cross-device/private-route test:** second Tailscale device; verify ICE media not only HTTP/token endpoints.
5. **Human-rated tutor evaluation:** frozen scenarios on the fixed Qwen/Ollama runtime, varied learner accents and disfluencies, and multiple conversation branches. Model A/B is out of scope.
6. **Failure/security/a11y:** permission errors, network loss, backend restart, token scope, stale 409, keyboard/screen reader.
7. **Pilot soak/load:** 15–30 minute sessions, repeated start/end, slow startup, memory usage and latency tails.

### 11.2 Mandatory acceptance scenarios

| Case | Setup/action | Pass criteria |
|---|---|---|
| AC-01 | Select initial level and session duration, grant mic once, speak 5 consecutive turns | No implicit level/duration default; no Send click; correct spoken/text replies; mic active |
| AC-02 | Speak while tutor is speaking | Audio stops/cancels; new learner turn accepted; no stale audio replay |
| AC-03 | Say “mm-hmm/yeah” as backchannel | No destructive wrong-turn interruption under defined policy |
| AC-04 | Tutor plays via speaker and mic receives leakage | No ghost learner turn in approved audio setup; alternate setup labeled unsupported if fails |
| AC-05 | Pauses (0.5s/1s/2s), fillers, stutters in answer | Reasonable endpointing; log early cutoff; no premature correction |
| AC-06 | Loud noise, cough, empty STT or low confidence | Clarify/recover; no invented transcript/phoneme error |
| AC-07 | Interrupt during TTS chunk queue and LLM generation | Generation epoch blocks all orphan playback |
| AC-08 | Selected-duration session with level-appropriate topic and follow-up branches | Topic matches selected level, rotates across sessions, and can be changed by learner; no fixed-script dependency |
| AC-09 | Communication-impacting grammar error and a lower-impact error | Correct the first after the learner turn with brief explanation and retry invitation; queue the second for later coaching |
| AC-10 | Learner retries incorrectly, declines, or is silent | Offer retry or continue; one gentle reminder after silence/non-retry; never require retry completion |
| AC-11 | “I don't know how to say this” | Helpful hint; returns control to learner |
| AC-12 | Pronunciation question without acoustic assessor | Target modeled, no ungrounded diagnosis |
| AC-13 | Manual pause/resume, early end, confirmed disconnect, reopen | Pause preserves remaining time; early end/disconnect show no automatic report; confirmed disconnect ends session; reopen needs no API restart |
| AC-14 | Single fixed model: acknowledge active Qwen 2.5 0.5B via Ollama; reject unsupported model requests | Server ack of configured model/runtime per session/turn path; unsupported-model request rejected clearly, with no generation change or route to another provider; context preserved on the single-model path |
| AC-14 (removed, history) | ~~Switch Qwen↔LFM between turns and failure path (server ack + true model change; context preserved; no old model reply leak)~~ — removed from normative scope 2026-11-07. Replacement tests: single-model ack + unsupported-model rejection (including legacy `model_select` payload) | — |
| AC-15 | Permission denied, lost UDP, STT/LLM/TTS errors | Recoverable UX; consistent lifecycle; no fake listening/speaking |
| AC-16 | Unauthorized room/token/session operations | All bypass attempts rejected; audit trail exists |
| AC-17 | Windows 11 x64 + Chrome Desktop Stable with browser STT; record exact version/build; headset and speakerphone over target network | Full duplex, STT mode/language/provider, separate echo results, p95 speech-end-to-audio timing and actual audible-stop timestamps |
| AC-18 | Second tailnet device and clean restart | Media works, session ends/reopens without manually restarting API |
| AC-19 | Keyboard/screen-reader, playback controls | All primary flows accessible |
| AC-20 | Notice, consent, raw audio, saved history and deletion | No raw audio persistence; other conversation data is saved/deleted only under learner consent and control; exact retention policy matches actual storage/third parties |
| AC-21 | Normal timer expiry during learner speech, tutor speech or retry | Finish the current turn; at most one short acknowledgment after learner speech; no new question/cycle; show visual report, never spoken review |
| AC-22 | Score and progress report with missing or incomparable evidence | Six 0–100 skills only after validated methodology; show `N/A` with a reason if evidence is insufficient; Overall averages only valid scores and states `n/6` (draft: `N/A` when `n=0`, pending Gate T review); compare only eligible sessions with matching topic and versions; zero reference gives percentage `N/A` |
| AC-23 | Coaching explanation language | Explain in English by default; use Vietnamese only on explicit request; corrected English sentence remains in English |

### 11.3 Frozen evaluation dataset

**Minimum dimensions** (include multiple phrasings, difficulty levels and disfluencies):

- 10 ordinary topic conversation turns with branching follow-ups.
- 10 grammar/naturalness correction cases, including cases where **no correction** is better.
- 10 turn-taking cases (short pauses, long pauses, fillers, overlap, barge-in, backchannel).
- 5 STT/unclear/noisy/echo cases.
- 5 pronunciation and “uncertain acoustic evidence” cases.
- 5 topic drift and re-centering cases.
- 5 explicit tutoring intents (slow down, repeat, rephrase, explain, correct).

At least 50 labeled core cases total (some cases may overlap dimensions; ensure per-dimension minimums). Record `case_id`, audio source/setup, expected behavior, human rubric, model result, notes, failure severity and reviewer. For metrics, record **all attempts**, not only successful ones.

### 11.4 Human rubric (0–2 per dimension)

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Relevance | Ignores/misunderstands user | Partially responds | Meaningfully addresses actual intent |
| Naturalness | Robotic/irrelevant | Understandable but awkward | Natural, concise, context-appropriate |
| Coaching quality | Wrong/harmful correction | Some useful feedback | Accurate, selective, preserves meaning |
| Topic continuity | Loses topic/context | Partial continuity | Clear conversational follow-through |
| Turn-taking | Interrupts/misses turns | Some errors | Well-timed with expected barge-in behavior |
| Evidence honesty | Invents evidence/scores | Some overclaim | Clearly distinguishes observation/uncertainty |

**Critical failure override:** Security bypass, serious miscorrection that reverses learner meaning, invented phoneme error as fact, unusable audio interruption, stale session that requires service restart, or loss of private audio are blockers regardless of average rubric score.

### 11.5 Release gates

**Gate G0 — Baseline preserved:** Existing LLM/STT/TTS components and prior smoke test reproducible; feature flag exists.  
**Gate G1 — Audio pipeline:** Real continuous microphone track, VAD/STT, actual audible streamed TTS, interruption + no stale chunks.  
**Gate G2 — Natural conversation:** 15+ minute coherent unscripted session, measured E2E latency, no severe turn-taking failures.  
**Gate G3 — Speaking coach:** Human-rated quality/correction and summary thresholds met; no invented acoustic diagnosis.  
**Gate G4 — Private production pilot (owner-selected first Gate V target):** Second device, lifecycle, privacy, security, recovery and operations evidence complete.  
**Gate G5 — Public GA (future, separate owner approval; not part of current Gate V target):** Start G5 verification only after G4 passes. G4 PASS is necessary but not sufficient; G5 separately requires public media path, TURN, account/session auth, documented support matrix, load and legal review, on-call/rollback.

**Release decision must be `PASS`, `FAIL` or `INCONCLUSIVE`** with reasons and links to raw evidence. Harness fault/insufficient sample implies `INCONCLUSIVE`, not `PASS`.

---

## 12. Implementation plan và dependency order

### Workstream A — Real-time media foundation (P0)

- A1. Freeze/record old text-based path and tests; add feature flag `VOICE_PIPELINE_MODE=audio_realtime|legacy_text`.
- A2. Publish browser mic audio track to LiveKit; make incoming audio available to AgentSession.
- A3. Validate Chrome browser-provided recognition (including provider mode, language, continuous behavior and errors) on the Windows 11 x64 + Chrome Stable matrix, and validate server-side VAD/turn detection in Debian/WSL.
- A4. Implement turn-state manager, partial/final events, pause/backchannel handling.
- A5. Implement cancellable model/TTS output, epoch queue flush, response lineage.
- A6. Add device test and instrumentation for speech-end → audible-first and barge-in → audible-stop.

**Exit:** AC-01…07 and AC-17 passing on stated supported setup; measurements attached.

### Workstream B — Conversational intelligence (P0)

- B1. Single shared tutor prompt/template with version and config tests.
- B2. Topic state + rolling context; avoid fixed script; optional role-play/hint intents.
- B3. Branching 15-minute test; tune response length, turn-taking and correction rate.
- B4. Evaluate the fixed Qwen 2.5 0.5B via Ollama against frozen cases and the strict quality gate. If it fails, the quality/release gate fails and VOICE-001 stays blocked; do not switch to another model or split model roles under this scope. Any future model change needs a separate owner-approved scope and ADR. Runtime minilab is not the conversation-quality gate.

**Exit:** AC-08, AC-10, AC-11 and QUAL-01/04.

### Workstream C — Speaking improvement (P1 with quality-critical portions P0)

- C1. Correction policy + precision tests + no correction cases.
- C2. Natural alternative / sentence starter UI cards.
- C3. Grounded session summary with actionable next practice.
- C4. Safe pronunciation modeling; acoustic assessor deferred behind evidence gate.

**Exit:** AC-09, AC-12, COACH requirements.

### Workstream D — Productionization (P0/P1)

- D1. Session lease/reconciliation and abnormal disconnect cleanup.
- D2. Scoped auth, token audit, privacy notice and retention policy.
- D3. Second-device media route, ICE/TURN diagnostics, resource/capacity benchmark.
- D4. Error recovery, keyboard/a11y, monitoring, alerts and rollback.
- D5. Pilot soak + release evidence pack; GA needs separate go/no-go.

**Exit:** AC-13…20, security/privacy/reliability gates.

### Suggested issue structure

All implementation tickets SHOULD include: `Requirement IDs`, `Why`, `Affected paths`, `Technical changes`, `Edge cases`, `Unit tests`, `E2E evidence`, `Metrics`, `Rollback`, `Definition of Done`, `Owner`, `Status`. No ticket may be called done solely because backend returns HTTP 200.

---

## 13. Decision log / open ADRs

| ADR | Open question | Proposed baseline | Must resolve by |
|---|---|---|---|
| ADR-001 | Supported audio hardware/browser | Initial physical matrix: Windows 11 x64 + Chrome Desktop Stable; record exact Chrome version and test headset/speakerphone. Other browsers are outside initial scope. | G1 |
| ADR-002 | STT, VAD and turn detection implementation | Use Chrome browser-provided SpeechRecognition; browser cloud processing is allowed and must be disclosed. Validate supported language/availability/continuous mode; VAD and turn detection remain server-side. | G1 |
| ADR-003 | Interruption semantics | Candidate vs confirmed; duck then cancel; recover false positive | G1 |
| ADR-004 | Latency SLO feasibility | Approved product target: speech-end to first audible audio p95 ≤ 2s. Feasibility and sample protocol remain to be measured; 300ms audio-stop remains an unapproved engineering target. | G2 |
| ADR-005 | Tutor model/runtime | Fixed: Qwen 2.5 0.5B via Ollama (Accepted 2026-11-07, product owner); llama.cpp, LFM and runtime switching removed | G2 |
| ADR-006 | Session registry | Lease + LiveKit reconciliation vs durable registry | G4 |
| ADR-007 | Data retention and consent | No raw audio persistence; other conversation data requires consent and learner-controlled save/delete. Exact retention parameters remain open. | G4 |
| ADR-008 | Topic & learner default | Learner selects A1/A2/B1/B2 and fully controls difficulty; AI may suggest but never automatically changes it. AI proposes a level-appropriate topic and rotates topics. Gate 36 supersedes Gate 6 automatic adaptation. | G2 |
| ADR-009 | Public network architecture | Private Tailscale pilot first; public ICE/TURN/auth as separate GA gate | G5 |
| ADR-010 | Edge TTS streaming/cancellation and service boundary | [Draft ADR](../tickets/voice-v2/adr-010-edge-tts-draft.md): owner-selected Edge TTS direction; verify exact service terms, online text processing, true chunk streaming, cancellation, errors and latency before production use | G1 |
| ADR-011 | How to score fluency/progress | Six 0–100 skills; Overall averages valid validated scores and states `n/6`. `N/A` at `n=0` is a draft Gate T interpretation, not an approved rule. Method/rubric/calibration remain open. | G3 |
| ADR-012 | Browser-native STT acceptance | Gate 50 browser choice: Chrome Desktop Stable; current observed physical test host: Windows 11 x64 build 26200; browser-hosted cloud STT is allowed. Record exact versions/provider/language per run; freeze user notice, failure oracle and physical scenario in Gate T. | G1 |

**Change control:** Decisions confirmed by the product owner should move from `Open` to `Accepted` with dated rationale. Do not guess unresolved decisions.

---

## 14. Definition of Done — sản phẩm được gọi là production pilot khi nào?

- [ ] User can have uninterrupted, **full-duplex** 15-minute conversation in the supported browser/audio setup.
- [ ] User can interrupt during tutor speech; agent audio **actually stops**, new turn proceeds, and old chunks do not replay.
- [ ] Backchannel, hesitation, echo/noise and unclear STT are handled according to documented policy.
- [ ] Tutor responds to learner meaning, maintains topic and offers accurate, selective natural-language corrections.
- [ ] User can request slower speech, repetition, clarification and speaking hints.
- [ ] Session-end report is grounded, actionable and does not fabricate proficiency/acoustic diagnoses.
- [ ] Required device-specific p50/p95 distributions and full raw logs exist; misses are reported honestly.
- [ ] Crash/tab-close/reopen paths work without backend restart or leaked/stale sessions.
- [ ] Scoped token authorization, privacy notice, retention/deletion decision, error handling and accessibility test pass.
- [ ] Model, prompt, runtime, dataset, code commit, test environment and known limitations are frozen in release manifest.
- [ ] Release owner signs G0–G4 gate evidence. Begin G5 verification only after G4 PASS; G5 public launch also requires its own evidence and separate owner approval.

---

## 15. References and evidence provenance

### 15.1 Internal baseline reference

- User-provided legacy document: **“Design: Single-topic web voice tutor before RAG”**, date 2026-11-04, reconciled 2026-11-06 (uploaded as `Pasted markdown.md`).
- Internal paths/line hints inherited from legacy document (verify against repo before coding): `VoicePage.tsx`, `webSpeech.ts`, `livekit_agent.py`, `voice_router.py`, `voice_application.py`, `voice-livekit.e2e.ts`, `voice-lifecycle.e2e.ts`.
- Prior internal reports named in the legacy doc: `docs/research/llm-rag-tutor-cpu-2026-11-04.md`, `docs/research/voice-demo-e2e-2026-11-04.md`, `voice-session-lifecycle-2026-11-05.md`; they have **not** been provided or revalidated in this spec-writing task.

### 15.2 Public implementation references (design guidance, not evidence of current code)

- LiveKit Agent sessions — https://docs.livekit.io/agents/logic/sessions/
- LiveKit turn-taking overview — https://docs.livekit.io/agents/logic/turns/
- LiveKit turn-taking tuning — https://docs.livekit.io/agents/logic/turns/tuning/
- LiveKit turn detector — https://docs.livekit.io/agents/logic/turns/turn-detector/
- LiveKit self-hosted ports/firewall — https://docs.livekit.io/transport/self-hosting/ports-firewall/
- LiveKit self-hosted deployment — https://docs.livekit.io/transport/self-hosting/deployment/

> **Important SDK note:** LiveKit SDK/config APIs change across versions. Freeze the installed SDK and translate this specification to actual APIs after reviewing version-specific docs; Mermaid diagrams/event names in this document are conceptual and are **not** a claim that SDK has an identical built-in event/function.

---

## Appendix A — Proposed evaluation record (template)

```json
{
  "run_id": "<id>",
  "case_id": "AC-02-intentional-interrupt-01",
  "spec_version": "2.0.0-draft",
  "dataset_revision": "<git sha or dataset version>",
  "code_commit": "<git sha>",
  "browser": "<name + exact version>",
  "device": "<mic + speaker/headset>",
  "network": "<lan/tailnet/public, ICE path>",
  "model": "<model id + quantization>",
  "prompt_version": "<version>",
  "audio_pipeline": "<STT/VAD/turn detector/TTS versions>",
  "metrics_ms": {
    "speech_end_to_final_transcript": null,
    "speech_end_to_first_audio": null,
    "speech_start_to_audio_stop": null
  },
  "observations": {
    "intentional_interrupt_detected": null,
    "stale_audio_replayed": null,
    "false_interruption": null,
    "tutor_quality_score": null
  },
  "result": "PASS | FAIL | INCONCLUSIVE",
  "failure_reason": null,
  "reviewer": "<id>",
  "evidence_links": []
}
```

## Appendix B — Product demo acceptance script (15 minutes)

1. **Warm-up (2 min):** Ask about a trip; tutor listens to hesitation and responds naturally.
2. **Experience sharing (4 min):** Learner describes a past trip with common grammar errors; tutor selects minimal correction.
3. **Unplanned interruption (2 min):** Learner interrupts a spoken explanation; audio stops, tutor responds to new question.
4. **Meaning clarification (2 min):** Learner asks “What does that mean?” and “Can you say that more slowly?”.
5. **Role-play (3 min):** Asking for directions / ordering / explaining a problem within the same topic.
6. **Wrap-up (2 min):** Tutor summarizes real evidence, one to three useful expressions, and a next-session goal.

During every phase, verify mic remains available during AI speech, no ghost-turns or stuck state, and transcript aligns with audio. **Demo alone does not replace the formal evaluation dataset or security gates.**

---

**Ownership:** Product owner approves behavior/scope; Engineering lead approves architectural ADRs; QA owner signs acceptance evidence; Security/privacy owner signs launch controls. Names/owners to be assigned in repo.  
**Current approval:** Product goal confirmed; design details and production release **not yet approved**.  
**Next action:** Turn Workstream A/G1 into implementation tickets, complete audio/turn-detector ADR and start measured real-device E2E before tuning teaching prompts.
