# Product decision log

## Gate 1 — Product Vision

- **Owner decision:** APPROVED — **Coaching First** (2026-11-07).
- **Supersedes:** prior Conversation First approval in chat.
- **Approved meaning:** The AI is a real-time English speaking coach that prioritizes intentional coaching, contextual correction and asking the learner to practice in conversation. Goals: reflexes, fluent/clear/natural communication with foreigners.

## Gate 2 — Coaching Behavior / Correction Timing

- **Owner decision:** APPROVED — **C. Theo mức độ lỗi và khả năng người học** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 2 — Coaching Behavior với chính sách: C. Theo mức độ lỗi và khả năng người học.”
- **Agreed option wording from approval UI:** “AI sửa ngay sau lượt nói khi lỗi ảnh hưởng đến giao tiếp; các lỗi nhỏ được tổng hợp để coaching sau.”
- **Approved behavioral boundary:** Prioritize mistakes that harm comprehension for prompt correction **after** the learner finishes their turn; queue lower-impact mistakes for a later coaching moment. Adapt to the learner's demonstrated ability. No claim that a fixed turn count or a specific severity threshold was approved.
- **Not yet approved:** exact correction template, whether retry is mandatory, number of issues per feedback, concrete severity classifier/cutoffs, learner levels, interrupt mechanics, numeric timing, NFR/AC thresholds, architecture, implementation, tests or release.

## Gate 3 — Feedback & Retry Format

- **Owner decision:** APPROVED — **A. Direct Correction + Retry** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 3 — Feedback & Retry Format: A. Direct Correction + Retry.”
- **Agreed option wording from approval UI:** “AI đưa câu sửa đúng, giải thích ngắn rồi yêu cầu người học nói lại.”
- **Approved behavioral boundary:** When a correction is triggered under approved Gate 2 rules, provide a corrected English version, a brief explanation, and explicitly ask the learner to try saying it again. Do not interrupt the learner mid-utterance; minor errors remain queued for a later coaching moment.
- **Not yet approved:** how many retries, what to do when learner is still incorrect/declines/cannot respond, whether retry completion is mandatory, correction count/cutoffs, language of explanation, feedback timing budget, learner levels, real-device acceptance and implementation.

## Gate 4 — Retry Recovery / Progression

- **Owner decision:** APPROVED — **C. Learner-Controlled Retry** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 4 — Retry Recovery & Progression: C. Learner-Controlled Retry.”
- **Agreed option wording from approval UI:** “Sau lần thử chưa đúng, AI hỏi người học muốn luyện thêm hay tiếp tục trò chuyện.”
- **Approved behavioral boundary:** When a learner's attempt to repeat a correction is still incorrect, the coach offers a choice: retry the corrected utterance again or continue the conversation. Respect the learner's choice; do not make further repetition a prerequisite for moving on. This follows Gate 3's initial invitation to repeat, not a replacement for it.
- **Not yet approved:** specific retry-count cap, precise wording, coaching explanation language, detailed branching for silence/decline, numeric behavior thresholds, architecture, acceptance and implementation.

## Gate 5 — Language of Coaching Explanations

- **Owner decision:** APPROVED — **B. English First + Vietnamese on Request** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 5 — Coaching Explanation Language: B. English First + Vietnamese on Request.”
- **Agreed option wording from approval UI:** “Mặc định giải thích bằng tiếng Anh. Chỉ chuyển sang tiếng Việt khi người học yêu cầu.”
- **Approved behavioral boundary:** Coaching explanations default to English; switch the explanation to Vietnamese when the learner explicitly asks. Do not infer permission to switch to Vietnamese solely from learner hesitation, error frequency or presumed level. The corrected sentence for English-speaking practice stays in English.
- **Not yet approved:** automatic language detection rules, exact bilingual formatting, spoken-voice language switching mechanics, all numeric thresholds, architecture, acceptance and implementation.

## Gate 6 — Initial Learner Level / Onboarding

- **Owner decision:** APPROVED — **C. Hybrid Adaptive Onboarding** (original choice, 2026-11-07; its automatic-adaptation behavior was superseded by the later Gate 36 amendment on the same date).
- **Exact approved choice from user:** “Tôi duyệt Bước 6 — Initial Learner Level & Onboarding: C. Hybrid Adaptive Onboarding.”
- **Agreed option wording from approval UI:** “Người học chọn trình độ dự kiến. AI bắt đầu trò chuyện ngay, sau đó điều chỉnh độ khó dựa trên khả năng thể hiện thực tế.”
- **Approved behavior still in force:** Learner chooses an initial self-estimated level; the AI starts conversational practice without mandatory placement assessment. The initial choice does not certify a CEFR level.
- **Owner amendment (2026-11-07):** The later Gate 36 decision below supersedes automatic adaptation: the learner controls difficulty; the AI may suggest a level but MUST NOT change it automatically, including during a session. Gate 6 still approves learner-selected initial level and immediate start without placement testing.
- **Not yet approved:** level-selection/change UI, AI suggestion wording/timing, numerical acceptance, storage/consent, implementation and release.

## Gate 7 — Topic Selection & Session Start

- **Owner decision:** APPROVED — **B. AI-Guided Topic** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 7 — Topic Selection & Session Start: B. AI-Guided Topic.”
- **Agreed option wording from approval UI:** “AI chủ động đề xuất một tình huống luyện tập phù hợp với trình độ ban đầu. Người học có thể yêu cầu đổi chủ đề.”
- **Approved behavioral boundary:** At the beginning of a speaking session, the coach proactively suggests a topic/speaking scenario appropriate to the learner's initially selected estimated level (Gate 6). The learner can request another topic; the coach must support the change rather than insist on the original suggestion. This does not grant permission to require a topic menu, a placement exam, or consent to a fixed script before conversation.
- **Not yet approved:** suggestion count, topic catalogue, personalization signals beyond the chosen initial level, learner topic veto/confirmation UX, exact starting utterance, topic-change transition details, session length, progression, acceptance thresholds, implementation and release.

## Gate 8 — Session Duration & Ending Policy

- **Owner decision:** APPROVED — **A. Fixed-Duration Session** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 8 — Session Duration & Ending Policy: A. Fixed-Duration Session.”
- **Agreed option wording from approval UI:** “Phiên học có thời lượng cố định. Khi hết thời gian, AI kết thúc phần luyện tập và chuyển sang tổng kết.”
- **Approved behavioral boundary:** A speaking session is time-boxed to a fixed duration. When the allocated time is up, the coach transitions from speaking practice to an end-of-session review, rather than continuing as an unlimited session or waiting for a learning milestone. Do not interpret this as permission to cut off a learner mid-utterance or end the audio stream abruptly; the time-boundary transition details are not yet approved.
- **Not yet approved:** exact session length, whether it is constant for everyone or selected before a session, session timer source, whether pauses or feedback count toward the budget, how to handle time expiry during an utterance or retry, early learner stop, notification UX, review length, numeric AC/NFR thresholds, architecture and implementation.

## Gate 9 — Session Length Configuration

- **Owner decision:** APPROVED — **C. Learner-Selected Fixed Duration** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 9 — Session Length Configuration: C. Learner-Selected Fixed Duration.”
- **Agreed option wording from approval UI:** “Người học chọn 5, 10 hoặc 15 phút trước khi bắt đầu. Khi đã bắt đầu, phiên có thời lượng cố định theo lựa chọn.”
- **Approved behavioral boundary:** Offer **5, 10, and 15 minutes** as selectable session durations **before** speaking practice starts. Each chosen session is time-boxed to the selected duration; once practice time elapses, initiate the previously approved end-of-session review (Gate 8). Do not silently default to any one preset; the initial selection/default UX has not been decided. The ability to change the active session's allotted time is not approved.
- **Not yet approved:** what counts toward the timer (wall-clock, active session time, or learner speech); timing of start and pause/resume; handling disconnection; expiry at a speaking/feedback turn boundary; exact review duration; notifications; persistence; numeric thresholds; full spec, AC, architecture, tests and code.

## Gate 10 — Timer Counting Policy

- **Owner decision:** APPROVED — **A. Wall-Clock Duration** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 10 — Timer Counting Policy: A. Wall-Clock Duration.”
- **Agreed option wording from approval UI:** “Tính thời gian liên tục từ lúc phiên bắt đầu, bao gồm lúc người học nói, AI trả lời, coaching và thời gian chờ.”
- **Approved behavioral boundary:** For the 5-, 10-, or 15-minute speaking session selected at Gate 9, measure elapsed **real time** continuously after the practice session begins. Learner talking, coach talking, correction/coaching, and ordinary waiting all count. It is **not** a speaking-only timer and **not** an active-activity-only accumulator. Do not ask the LLM to infer elapsed time; any implementation needs a trusted runtime timer, subject to separate architecture approval. At expiry, the Gate 8 review transition remains required, with the safe handoff policy undecided.
- **Not yet approved:** exact event marking timer start, explicit pause behavior, background/disconnection and reconnection behavior, end-of-timer handoff during learner/AI turns or active retry, countdown/grace UI, end-of-session review length, early-stop behavior, numeric AC/NFR, architecture, tests and code.

## Gate 11 — Timer Expiry / Turn-Boundary Handoff

- **Owner decision:** APPROVED — **B. Finish Turn + Short Acknowledgment** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 11 — Timer Expiry & Turn-Boundary Handling: B. Finish Turn + Short Acknowledgment.”
- **Agreed option wording from approval UI:** “Để người học nói hết. AI có thể phản hồi hoặc xác nhận ngắn gọn một lần rồi chuyển sang tổng kết, không hỏi thêm câu mới.”
- **Approved behavioral boundary:** When the Gate 9 duration expires during a learner utterance, **let the learner finish their current spoken turn without interruption**. After that turn, the coach **may** give **one short acknowledgment or response** before entering the Gate 8 session review; do not ask a new practice question or initiate a new coaching cycle. This is a boundary handoff, not a fresh conversation turn. Wall-clock accounting remains as approved under Gate 10; allowed completion of the ongoing turn does not reset or extend the selected timer preset.
- **Not yet approved:** exact definition of turn completion, what happens if expiry occurs while the AI is speaking or during an active retry/coaching cycle, maximum acknowledgment length, review time limit, UX/countdown warning, manual pause/reconnect, exact timer start event, early stop, numeric AC/NFR, architecture, implementation and tests.

## Gate 12 — Manual Pause / Resume Policy

- **Owner decision:** APPROVED — **C. Pause Conversation & Timer** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 12 — Manual Pause & Resume Policy: C. Pause Conversation & Timer.”
- **Agreed option wording from approval UI:** “Tạm dừng cả hội thoại lẫn đồng hồ. Khi Resume, tiếp tục với thời gian còn lại. Đây là ngoại lệ rõ ràng đối với chính sách Wall-Clock đã duyệt.”
- **Approved behavioral boundary:** On **learner-initiated manual Pause**, suspend both conversation interaction and the practice countdown. On **Resume**, continue the practice with exactly the remaining countdown budget, not a fresh full-duration session. This **explicitly overrides Gate 10 Wall-Clock Duration only during manual paused intervals**; ordinary waiting or coaching outside paused intervals still counts against wall-clock. Example: selected 10 minutes, 4 minutes elapsed, pause for 3 minutes, resume with 6 minutes left.
- **Not yet approved:** exact Pause/Resume UI event boundaries, how to stop in-progress AI output or handle an utterance during a manual pause, automatic pause on visibility/background events, what occurs during network disconnection and reconnection, timer persistence across refreshes, expiry while AI speaks or an active retry is in progress, numeric AC/NFR, architecture, tests and code.

## Gate 13 — Network Disconnection & Reconnection Policy

- **Owner decision:** APPROVED — **A. End Session on Disconnect** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 13 — Network Disconnection & Reconnection Policy: A. End Session on Disconnect.”
- **Agreed option wording from approval UI:** “Kết thúc phiên luyện tập khi phát hiện mất kết nối. Khi vào lại, người học cần bắt đầu phiên mới.”
- **Approved behavioral boundary:** On detection of an unexpected loss of Internet/network connectivity, **end the active speaking-practice session** rather than automatically pausing it or keeping it available to resume. After connection is restored, the learner **starts a new session**; do not restore the old session's remaining time or continue the old voice conversation as if uninterrupted. This is distinct from the *manual Pause & Resume* behavior approved at Gate 12; it does not modify the Gate 10 wall-clock policy for connected, unpaused sessions.
- **Not yet approved:** the concrete definition/debounce of disconnect detection, whether partial transcripts/progress remain available, any report generated after a disconnected session, notification UX, recoverability of already-captured session data, backend/network architecture, reconnect/retry procedure for a *new* session, numeric AC/NFR, tests and deployment.

## Gate 14 — Learner-Initiated Early Stop & Review Policy

- **Owner decision:** APPROVED — **A. End Immediately — No Review** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 14 — Learner-Initiated Early Stop & Review Policy: A. End Immediately — No Review.”
- **Agreed option wording from approval UI:** “Kết thúc phiên ngay, không yêu cầu người học nghe hoặc xem phần tổng kết.”
- **Approved behavioral boundary:** When the learner deliberately chooses **End Session** before the selected duration has elapsed, end that active speaking-practice session immediately and **do not automatically launch or require a speaking review**. This only governs learner-initiated early exit, not the normal timer-expiry path: when allotted time runs out, Gates 8 and 11 still require a review. This is separate from unexpected disconnect (Gate 13).
- **Not yet approved:** exact End Session UI/audio cancellation event semantics, whether a dismissed or partial report can later be accessed, whether/how partial progress is saved, data retention, numeric AC/NFR, architecture and tests.

## Gate 15 — End-of-Session Review Delivery Format

- **Owner decision:** APPROVED — **B. Visual Report Only** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 15 — End-of-Session Review Delivery Format: B. Visual Report Only.”
- **Agreed option wording from approval UI:** “Sau khi kết thúc hội thoại, hiển thị báo cáo trên giao diện với điểm mạnh, lỗi cần cải thiện và gợi ý luyện tập. AI không đọc review.”
- **Approved behavioral boundary:** When a session reaches its **normal selected timer expiry**, transition into a **visual/on-screen speaking feedback report**. The report is not delivered as a spoken AI review or read aloud by TTS. The optional **single short acknowledgment** at the learner-speaking expiry boundary approved in Gate 11 remains permitted **before** displaying the report; it is not a spoken review. Gate 14 still requires **no automatic review on learner-initiated early stop**, and Gate 13's disconnect termination does not automatically gain a review.
- **Not yet approved:** scoring methodology and numeric scale (Gate 17 approves score direction; Gate 18 approves six dimensions; Gate 19 approves the 0–100 per-skill scale), audio-based assessment availability, detailed evidence thresholds, exact visual layout, report length, saving/retrieval/deletion and post-disconnect report behavior, accessibility alternatives, quantitative AC/NFR, architecture, implementation or tests.

## Gate 16 — Review Content & Detail Level

- **Owner decision:** APPROVED — **B. Structured Coaching Report** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 16 — Speaking Review Content & Detail Level: B. Structured Coaching Report.”
- **Agreed option wording from approval UI:** “Báo cáo có cấu trúc: điểm mạnh, các lỗi cần ưu tiên, câu nói gốc so với cách diễn đạt tự nhiên hơn và mục tiêu luyện tập.”
- **Approved content sections:** **Speaking strengths**; **Corrections & natural alternatives** (grounded source utterance compared with a corrected/more natural version); **Key improvements** (prioritized); **Next practice goal** (actionable follow-up). Report is displayed on-screen only at normal session expiry per Gate 15.
- **Evidence and scope boundary:** Never fabricate exact learner quotations or pronunciation mistakes; only refer to recorded/observed evidence that is sufficiently reliable, and state uncertainty or omit unsupported claims. Gate 16 approves the report structure and content categories, **not** numeric scores, fixed numbers of corrections, a grading algorithm, precise UI layout, language of written report, metrics, or an evaluation PASS.
- **Gate 17 update (subsequent approval):** Quantitative per-skill scoring is now approved as a *product direction*, not as an implemented or validated grading system. Gate 18 subsequently approved six scored dimensions; Gate 21 subsequently APPROVED both first-eligible baseline and previous-eligible session references; still open: eligible-session rules and progress delta method, exact number of report items, selection/ranking algorithm, acoustic evidence sources, rubric and calibration, report retention, detailed AC/NFR and implementation.

## Gate 17 — Speaking Assessment & Scoring Policy

- **Owner decision:** APPROVED — **C. Quantitative Speaking Scores** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 17 — Speaking Assessment & Scoring Policy: C. Quantitative Speaking Scores.”
- **Agreed option wording from approval UI:** “Định hướng chấm điểm theo từng kỹ năng, chẳng hạn 0–100, nhưng chỉ triển khai sau khi phương pháp đo, dữ liệu đầu vào và độ tin cậy được kiểm chứng.”
- **Approved product direction:** The normal-expiry, on-screen Structured Coaching Report is intended to include **quantitative scores per speaking skill**, subject to separately approved and validated assessment methodology. The scale `0–100` was an *illustrative example* at Gate 17; **Gate 19 subsequently approved 0–100** for each of the six dimensions. This approval is for the range only, not the scoring methodology.
- **Evidence / no-fabrication boundary:** No real or fabricated numerical scores, percent improvement, precise phoneme diagnoses, or unvalidated pronunciation scores may be surfaced before supporting input signals, rubric, reliability/calibration, uncertainty/insufficient-evidence behavior, and acceptance thresholds have been separately approved and verified. A transcript-only source must never be treated as sufficient evidence for acoustic pronunciation claims.
- **Gate 18–20 updates:** six scored dimensions, 0–100 range, and the separate criterion-referenced skill score + personal-progress interpretation have been APPROVED as product choices, **not** as actual report scores or implementation.
- **Not yet approved:** score bands, weighting/formula, progress delta formula and eligible-session rules (Gate 21 approves the dual comparison reference only), evidence sources, sample-size sufficiency, missing-data handling, assessment calibration, minimum quality thresholds, UI layout, data storage, full spec/AC and implementation. Approval is **not** permission to deploy or claim scoring quality.

## Gate 18 — Speaking Scoring Dimensions

- **Owner decision:** APPROVED — **C. Comprehensive Speaking Skills — 6 kỹ năng** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 18 — Speaking Scoring Dimensions: C. Comprehensive Speaking Skills — 6 kỹ năng. Các kỹ năng: Fluency, Communication Clarity, Grammar Accuracy, Vocabulary Usage, Natural Expression, Pronunciation & Intelligibility.”
- **Approved scored dimensions:** **Fluency, Communication Clarity, Grammar Accuracy, Vocabulary Usage, Natural Expression, Pronunciation & Intelligibility**. These are the six intended per-skill categories for the normal-expiry Structured Coaching Report (Gates 15–17).
- **Evidence boundary:** In particular, **Pronunciation & Intelligibility** cannot be inferred or numerically scored from transcript-only STT; audio/acoustic evidence and validated evaluation are prerequisites to reporting that dimension. If evidence is insufficient, no fabricated scores may be shown.
- **Not yet approved:** score bands and progress formula/eligibility (Gate 21 approves both reference points only), subdimension definitions, scoring rubric, weighting/aggregation, input signal provenance, pronunciation/acoustic assessment method, insufficient-evidence handling, calibration and reliability thresholds, acceptance criteria, interface, architecture or implementation. Approval of dimensions does not authorize display of unvalidated numeric results.

## Gate 19 — Numeric Score Scale & Interpretation

- **Owner decision:** APPROVED — **C. 0–100 Points** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 19 — Numeric Score Scale & Interpretation: C. 0–100 Points.”
- **Agreed option wording from approval UI:** “Thang điểm 100, phù hợp hiển thị tiến bộ chi tiết hơn nếu phương pháp chấm có độ chính xác và độ tin cậy tương ứng.”
- **Approved scope:** Each of the **six speaking skill dimensions** approved at Gate 18 uses the numerical **0–100** range when and only when a validated per-skill assessment is authorized for display. This is a **score-scale decision**, not a claim of percent correct, CEFR equivalence, precision, calibration, or scoring reliability.
- **Evidence and release boundary:** Do not fabricate, estimate or display numerical assessment results before separately owner-approved and verified rubric, signal provenance, calibration, sufficiency/confidence rules, and acceptance thresholds. A transcript-only STT result cannot justify a Pronunciation & Intelligibility score.
- **Not yet approved:** numerical score bands, aggregation or overall score, weights/formula, skill rubrics and anchor examples, audio/acoustic evidence method, missing-data presentation, **progress delta formula and eligible/comparable-session rules** (Gate 21 approves both reference points only), quality thresholds, UI details, retention, full spec/AC, architecture and implementation.

## Gate 20 — Score Interpretation Basis

- **Owner decision:** APPROVED — **C. Skill Assessment + Personal Progress** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 20 — Score Interpretation Basis: C. Skill Assessment + Personal Progress.”
- **Agreed option wording from approval UI:** “Điểm 0–100 phản ánh kỹ năng theo tiêu chí cố định. Đồng thời hiển thị riêng sự tiến bộ của người học qua các phiên.”
- **Approved meaning:** The per-skill **0–100** result is criterion-referenced against a **fixed speaking-skill rubric**, not a score relative to a learner's own past performance. **Personal Progress is a separate indicator/view** comparing a learner's results over sessions, not a replacement for the 0–100 proficiency-performance score. This is an interpretation/product decision only; Gate 21 subsequently approves **both** first-eligible baseline and previous-eligible-session comparisons, but no progress delta formula, eligibility criteria, numeric display or implementation.
- **Evidence / release boundary:** No observed numerical skill score or personal progress figure is to be generated or displayed without separately owner-approved and verified rubric, source evidence, method/calibration, confidence and missing-data rules, comparable-session policy and acceptance thresholds. Gate 18 Pronunciation & Intelligibility needs trustworthy audio/acoustic evidence, never transcript-only STT. The approved 0–100 scale is not a percentage, CEFR certification or standardized exam score.
- **Not yet approved:** eligibility definition for first and previous reference sessions (Gate 21 approves both references but no eligibility criteria); progress delta formula and delta interpretation; score bands, per-skill rubric and anchor examples, overall-score aggregation/weighting, minimum evidence, validation/calibration, sample sizes, UI, data retention, complete AC, architecture or implementation.

## Gate 21 — Personal Progress Comparison Reference

- **Owner decision:** APPROVED — **C. Both Baseline & Previous Session** (2026-11-07).
- **Exact approved choice from user:** “Tôi duyệt Bước 21 — Personal Progress Comparison Reference: C. Both Baseline & Previous Session.”
- **Agreed option wording from approval UI:** “Hiển thị cả sự tiến bộ dài hạn so với phiên đầu đủ điều kiện và sự thay đổi ngắn hạn so với phiên hợp lệ trước đó.”
- **Approved scope:** Present **two distinct personal-progress comparisons** for a given speaking skill where valid, comparable data exists: (1) current session versus the **first eligible session** (long-term baseline), and (2) current session versus the **immediately previous eligible session** (short-term change). Preserve the separation from the fixed-rubric 0–100 assessment score approved under Gate 20. Gate 21 approves **comparison references only**; neither availability nor numerical output is guaranteed.
- **Evidence and safety boundary:** Do not show a fabricated baseline, prior score, progress number or unsupported phonetic progress. If the required eligible/comparable reference does not exist or evidence is insufficient, comparison availability and UI behavior must follow later approved rules. A speech transcript alone cannot validate pronunciation scores.
- **Not yet approved:** eligibility criteria for baseline/previous session; comparability across topic, time, rubric and measurement versions; signed point-difference versus relative-percent representation; delta formula, trend smoothing and precision; confidence, missing-data behavior, history/retention, visual layout, metrics, thresholds, AC and implementation.

## Gate 22 — Personal Progress Change Metric

- **Owner decision:** APPROVED — **C. Score Difference + Relative Percentage** (2026-11-07).
- **Exact user approval:** “c nhé , còn các câu hỏi nào show hết cho tôi chọn”, in direct reply to the Gate 22 choice C. The later request to show all remaining questions does **not** approve any later gate.
- **Approved scope:** For **each** of the two eligible references approved by Gate 21 (first eligible baseline and previous eligible session), present both (1) the signed score-point difference on the 0–100 skill scale and (2) the **relative percentage change from the reference score**, if valid. These metrics remain distinct from the per-skill absolute score approved by Gate 20. For example (illustrative only), reference 60 → current 72 yields +12 score points and +20% relative to the reference. Relative percentage is not percentage-point change or a CEFR percentage.
- **Safety boundary:** Do not generate or show actual metrics before owner approval and verification of scoring rubric, eligible/comparable sessions, acoustic evidence, calibration, uncertainty, and acceptance thresholds. For zero-valued reference scores, missing references or insufficient evidence, no arbitrary denominator or fabricated percentage may be used; handling remains PENDING.
- **Not approved:** reference=0 fallback/rounding, exact score and progress calculations beyond the simple change representation, rubric/version comparability, eligibility, score bands, weighting, overall score, evidence sufficiency, reliability, history, UI and implementation.

## Gates 23–52 — Owner decision batch (2026-11-07)

- **Explicit approval received:** all 30 named selections, recorded **verbatim in the canonical Decision Log below** and with individual audit entries in `docs/decisions/GATES-23-52-OWNER-REVIEW.md`. The selected answers are not replaced by model preferences.
- **Product decision statuses after owner amendments below:** **30 APPROVED (product choice only)**. Product decisions do not by themselves pass full SDLC gates.
- **Gate 30 resolved:** Overall score is the arithmetic mean of valid, validated skill scores available for that report; display the number of skills included out of six. Never count a dimension marked `N/A`. If no scores are valid, Overall has no defined mean; showing `N/A` is the draft acceptance interpretation and must be reviewed when Gate T is frozen.
- **Gate 36 resolved:** learner controls difficulty; AI may suggest but MUST NOT change the learner's level automatically. This supersedes Gate 6's automatic-adaptation behavior; no hybrid adaptation is approved.
- **Gate 50 owner amendment (2026-11-07):** physical acceptance uses Desktop Chrome Stable and Chrome browser-provided STT; the current observed test host is Windows 11 x64 build 26200; browser-hosted cloud recognition is allowed even when audio/transcripts may be processed by the browser provider. Record the exact Chrome version, OS build, STT mode/language and headset/speakerphone route on every run. Other browsers are outside the initial acceptance matrix. This resolves the product choice; it does not pass Gate T or count as executed physical acceptance.
- **Other approvals carry explicit pending details:** e.g. numeric speaking-duration threshold, subscore weights/formula, acoustic scoring verification, consent/retention policy, latency sample/protocol, ADR approval. See the detailed owner review and below.
- **Gate 22 zero-reference policy is now resolved by Gate 32 A:** display point delta and `% N/A` when the reference score is zero; never divide by zero.
- **Gate 23 resolves eligible session type:** only normal-duration completion **and** sufficient evidence, consistent with Gate 14 no automatic review on early exit.
- **Gate 24 adds strict cross-session comparability:** same rubric, model/rubric version, **and topic**; if different topics (including rotation under Gate 39), no fabricated cross-topic delta. Versioning policy from Gate 34 supports this condition.
- **Gate 28 defers numeric pronunciation score until validated**, not removing the sixth dimension from the approved scoring taxonomy. Gate 25 N/A applies to unavailable evidence.
- **Gate 51 approves priority for assessing existing STT→LLM→TTS reuse, not acceptance of a final architecture.** Research and an ADR remain mandatory.


### Gate 23–52 — Exact selections from owner approval message

> **Status is per decision, not an implementation pass.** Options marked BLOCKED are recorded verbatim but are not active approved behavior until separately reconciled.

| Gate | Question (owner wording) | Exact selected option | Product decision status |
| --- | --- | --- | --- |
| 23 | Phiên nào được dùng để tính điểm và progress? | **A. Chỉ phiên hoàn thành đúng giờ và đủ dữ liệu** | **APPROVED — product choice only** |
| 24 | Khi nào hai phiên có thể so sánh? | **B. Cùng rubric, phiên bản và chủ đề** | **APPROVED — product choice only** |
| 25 | Thiếu dữ liệu đáng tin cậy cho một kỹ năng? | **A. Hiện N/A và lý do** | **APPROVED — product choice only** |
| 26 | Rubric chấm điểm 0–100 nên theo cấu trúc nào? | **B. Điểm thành phần theo từng tiêu chí** | **APPROVED — product choice only** |
| 27 | Nguồn dữ liệu để chấm sáu kỹ năng? | **A. Transcript + ngữ cảnh; audio bắt buộc cho phát âm** | **APPROVED — product choice only** |
| 28 | Phương pháp chấm Pronunciation & Intelligibility? | **C. Tạm hoãn điểm phát âm cho đến khi được xác thực** | **APPROVED — product choice only** |
| 29 | Thế nào là đủ dữ liệu để chấm điểm? | **A. Theo thời lượng người học thực sự nói** | **APPROVED — product choice only** |
| 30 | Có cần điểm Overall Speaking không? | **B. Có, trung bình đều sáu kỹ năng hợp lệ; ghi rõ số kỹ năng được tính** | **APPROVED — mean and count only; `n=0` presentation is draft pending Gate T** |
| 31 | Diễn giải các mức điểm 0–100? | **A. Chỉ điểm và giải thích theo rubric** | **APPROVED — product choice only** |
| 32 | Tính % tiến bộ khi điểm tham chiếu bằng 0? | **A. Hiển thị điểm chênh lệch, % là N/A** | **APPROVED — product choice only** |
| 33 | Cách kiểm chứng độ chính xác điểm số? | **A. Dùng bộ dữ liệu có chuyên gia gắn nhãn** | **APPROVED — product choice only** |
| 34 | Khi thay đổi phiên bản model hoặc rubric? | **A. Giữ version và tránh so sánh chéo chưa hiệu chuẩn** | **APPROVED — product choice only** |
| 35 | Các mức trình độ để người học tự chọn? | **A. A1, A2, B1, B2** | **APPROVED — product choice only** |
| 36 | AI điều chỉnh độ khó hội thoại như thế nào? | **B. Learner điều khiển hoàn toàn; AI chỉ gợi ý và không tự đổi mức, kể cả giữa phiên** | **APPROVED — supersedes Gate 6 automatic adaptation** |
| 37 | Số lỗi cần sửa trong một lượt nói? | **C. Linh hoạt; duyệt giới hạn cụ thể sau** | **APPROVED — product choice only** |
| 38 | Người học im lặng hoặc không retry? | **A. Nhắc nhẹ một lần rồi tiếp tục** | **APPROVED — product choice only** |
| 39 | AI lựa chọn chủ đề dựa vào đâu? | **A. Trình độ + luân phiên chủ đề** | **APPROVED — product choice only** |
| 40 | Chi tiết hiển thị trong báo cáo? | **A. Mỗi phần một điểm quan trọng** | **APPROVED — product choice only** |
| 41 | Ngôn ngữ của Visual Report? | **B. Tiếng Anh mặc định, tiếng Việt khi yêu cầu** | **APPROVED — product choice only** |
| 42 | Đồng hồ bắt đầu chạy lúc nào? | **B. Khi voice runtime sẵn sàng và AI bắt đầu nói** | **APPROVED — product choice only** |
| 43 | Hết giờ khi AI đang nói hoặc đang retry? | **B. Hoàn thành lượt AI hiện tại, không mở lượt mới** | **APPROVED — product choice only** |
| 44 | Phát hiện mất mạng để kết thúc phiên? | **A. Ngay khi xác nhận disconnect** | **APPROVED — product choice only** |
| 45 | Lưu dữ liệu hội thoại và âm thanh? | **A. Không lưu audio thô; dữ liệu cần thiết có đồng ý** | **APPROVED — product choice only** |
| 46 | Chính sách lưu và xóa lịch sử? | **C. Người học kiểm soát lưu/xóa theo chính sách được duyệt** | **APPROVED — product choice only** |
| 47 | Thiết bị hỗ trợ giai đoạn đầu? | **A. Desktop Chrome** | **APPROVED — product choice only** |
| 48 | Sử dụng tai nghe và loa ngoài? | **B. Hỗ trợ cả hai, kiểm thử echo bắt buộc** | **APPROVED — product choice only** |
| 49 | Mục tiêu độ trễ phản hồi của AI? | **B. p95 từ speech-end đến audio đầu tiên ≤ 2 giây** | **APPROVED — product choice only** |
| 50 | Phạm vi nghiệm thu voice trên thiết bị thật? | **Chrome Desktop Stable; browser-provided STT miễn phí, chấp nhận xử lý cloud của browser; Edge TTS; Qwen 2.5 0.5B qua Ollama. Primary test host observed: Windows 11 x64 build 26200** | **APPROVED — product choice; run evidence still pending** |
| 51 | Hướng đánh giá kiến trúc voice? | **B. Ưu tiên tái sử dụng pipeline STT → LLM → TTS, cần ADR** | **APPROVED — product choice only** |
| 52 | Phạm vi phát hành đầu tiên? | **C. Public release chỉ sau nghiệm thu và phê duyệt riêng; G4 private pilot phải PASS trước khi bắt đầu G5 public GA** | **APPROVED — G5 depends on G4 PASS and separate owner approval** |

## Pending-decision inventory and conflict-resolution requests

- **Gate 50 product choice resolved:** Chrome Desktop Stable, browser-provided free STT including browser-hosted cloud processing, Edge TTS and fixed Qwen/Ollama.
- **Gate V release target amendment (2026-11-07):** first verification/release target is G4 private pilot. G5 verification may begin only after G4 passes, and public GA still requires separate owner approval. Current observed physical test host: Windows 11 x64 build 26200. Capture actual Chrome/OS/STT versions in run evidence; Gate T still needs approved scenarios and physical execution.
- **Phase transition owner approval (2026-11-07):** Spec phase / Gate A is declared complete and the workflow advances to Gate T. Preserve all individual BLOCKED/Not yet approved statuses; resolve them in the acceptance contract before freezing Gate T or opening implementation.
- **PENDING as sub-decisions / acceptance details:** per-skill rubric and subscore weights; speaking-duration minimum and quality threshold; scoring calibration dataset, acoustic methods; privacy consent and retention parameters; physical Chrome E2E evidence and latency protocol; operationally safe timer/handoff; independent QA/release gate approvals.
- **Owner TTS direction (2026-11-07):** use Edge TTS for speech synthesis with the fixed Qwen/Ollama tutor. Treat the existing Python `edge-tts` adapter as the current candidate, not as validated production architecture; Gate R must check service terms/availability, privacy disclosure, latency, chunk streaming, cancellation and error behavior. Draft ADR: `docs/tickets/voice-v2/adr-010-edge-tts-draft.md`.
- **Reference clarification:** the linked Chrome `chrome.tts` page documents an extension TTS API, not STT for the current web app. Do not infer STT/browser support from it.
- `docs/decisions/REMAINING-DECISIONS.DRAFT.md` records **historical offered options**, not current statuses; the newer owner review is authoritative for Gates 23–52.

## Workflow lock

- **Gates 1–22 APPROVED plus product-choice approvals in Gates 23–52 do NOT mean full `SPEC_APPROVED`.** Gate 50 product choice is recorded; other blocking acceptance details remain open.
- **No automatic PASS:** each unresolved product conflict and each full SDLC gate requires separate explicit owner approval.
- **Implementation not authorized:** full spec / acceptance / architecture remain DRAFT/NOT_APPROVED; runtime scoring, real-device testing and production release remain NOT_RUN/NOT_APPROVED.
- **Scope:** these notes are design/product choices for a blueprint, not proof of repo integration or physical-device test success.

## 2026-11-07 — Latest owner decisions: technology, Blueprint priority and planning scope

- **OWNER APPROVED:** latest Voice Coach Blueprint is the product source of truth; GitHub documents may be outdated. The live branch code is evidence of implemented behavior, not authority to redefine product scope.
- **OWNER SELECTED:** **LiveKit** for real-time hands-free voice, **Ollama** (fixed Qwen 2.5 0.5B per Blueprint/owner prior approval) for tutor LLM, **Edge TTS** for synthesis. Reuse native LiveKit capabilities; compatibility, voice quality, streaming/cancel/echo and production readiness still need research and tests.
- **OWNER APPROVED SCOPE:** Gate 50 target **Windows 11 25H2 x64**, Chrome Desktop latest Stable and immediately preceding Stable, physical matrix **G50-W1..W4**. Remaining acceptance oracles, version/build capture, real-device execution and sign-offs are PENDING. Gate 50 **NOT PASS**.
- **OWNER AUTHORIZED:** plan phase breakdown through architecture and commit **planning / documentation changes** to `feature/livekit-web-integration`; remove positively identified obsolete designs. No production implementation, merge, deployment or release authorization.
- **Explicit non-approvals:** Gate T acceptance, Gate R compatibility, Gate P execution readiness, architecture ADR, production implementation and release are **NOT APPROVED**. Review draft approval does not silently close outstanding 14 open product/technical decisions.
- Repository-side synchronized entrypoint: `docs/voice-coach/README.md`. It is a planning summary; where this repository record differs from the owner Blueprint, reconcile rather than assume this record supersedes it.

## 2026-11-07 — Owner approval to proceed with Gate T preparation

- **Exact owner response:** “Approve”, in response to the project summary recommending **Gate T — Acceptance Contract** as the next step.
- **Scope of approval:** proceed with drafting/reconciling Gate T acceptance scenarios, independent PASS/FAIL oracles, real-device evidence protocol, latency, scoring and privacy requirements, based on the latest Voice Coach Blueprint.
- **Not approved:** Gate T PASS/freeze, any unselected numerical threshold, Gate R PASS, Gate P PASS, final Architecture ADR, product implementation, merge or release.
- **Gate 50:** OS/browser/four device matrix scope remains approved, but full acceptance/physical evidence remains PENDING.
- **Operating constraint:** prepare owner-reviewable documents and preserve all unresolved decisions as OPEN/PENDING; do not infer new product decisions.

## 2026-11-07 — Owner review of Gate T draft (conditional approval)

- **Exact owner response:** “Duyệt” to the presented Gate T summary and link to `docs/voice-coach/ACCEPTANCE-CONTRACT.DRAFT.md`.
- **Approved scope:** the current ten scenario groups, the already approved G50 target matrix, the high-level minimum 200 real turns/p95 target, approved scoring/privacy direction, and the draft contract as a **reviewed baseline for refinement**.
- **NOT inferred:** approval of the explicitly listed unresolved settings/thresholds. Allocation of 200 turns, network/failure denominators, barge-in/echo/recovery PASS thresholds, scoring weights/benchmarks, timer ordering and privacy operational contracts remain PENDING. The owner has not selected values for these.
- **Gate state:** `GATE_T_REVIEWED_CONDITIONALLY`, **NOT `GATE_T_APPROVED/PASS`**, until all blocking acceptance oracles/thresholds are expressly agreed and the Gate T exit checklist is met.
- **No test execution implied:** physical E2E = NOT RUN; architecture, production implementation and release remain NOT APPROVED.

## 2026-11-07 — Owner approval of explicit Gate T Decision Pack v0.2 proposals (T-01..T-10)

- **Exact owner response:** “Tôi chọn bước tiếp theo của Voice Coach: B. Phê duyệt các phương án được ghi rõ trong Gate T Decision Pack v0.2, giữ các mục OPEN. Ghi Decision Log và thực hiện trong phạm vi này. Không tự PASS những gate chưa đạt.”
- **Approval scope:** approve only explicit proposals in `docs/voice-coach/GATE-T-OPEN-DECISIONS.PROPOSED.md` v0.2; retain every unspecified or expressly OPEN parameter. This supersedes *proposal-only* status for the specifically chosen values but NOT the previous Gate T pending status.

### APPROVED proposed values / policies
1. **T-01:** 200 real physical learner-turn **attempts**, split 50 per G50-W1/W2/W3/W4; failures retained in attempted denominator, never silently discarded. Do not assert 200 successful latency observations.
2. **T-02:** test two profiles: local baseline plus constrained network, across Chrome-version × audio-mode matrix. Exact RTT/loss/bandwidth and tool configuration are still OPEN.
3. **T-03:** measure speech-end to first **audible** AI output on physical device, target pooled p95 <=2s; keep failed/timeout/missing events separate, report per-stratum and pooled p50/p95, do not assign zero latency to failures. Exact composite handling and maximum failure rate remain OPEN.
4. **T-04:** candidate L3 barge-in success >=95% and audio-stop p95 <=500ms **approved as acceptance thresholds for the specified scripted cohort**, conditional on approved onset/stop instrumentation and cohort definition. Not yet tested.
5. **T-05:** for scripted negative-control cohort, >=95% AI-only speech/noise cases must NOT generate a learner turn; >=95% intentional learner interruptions must be accepted. Trial setup, denominators, environment and labeling remain OPEN.
6. **T-06:** after *confirmed* disconnect, no restoration of old session and no duplicate response in 100% of deterministic scripted cases; confirmation debounce and timing SLA still OPEN.
7. **T-07:** proposed concurrent-event precedence approved: `manual end > confirmed disconnect > expiry boundary > start new turn`. Detailed event timing, pending retry and timeout/race oracles remain OPEN; earlier owner rules for expiry and early end remain authoritative.
8. **T-08:** proposed per-skill subcriteria weights **accepted as rubric baseline subject to independent pedagogical validation**: Fluency 40/35/25, Clarity 50/30/20, Grammar 45/35/20, Vocabulary 45/30/25, Natural Expression 40/35/25; pronunciation remains N/A without validated acoustic method. Overall remains simple unweighted mean of valid/available skills, displays n/6; n=0 -> N/A. Proposed blind dual expert labels stratified A1–B2/topic + disagreement adjudication approved. Dataset size, tolerance/MAE and score-validity algorithm remain OPEN.
9. **T-09:** transcript/report retention opt-in defaults OFF, calibration consent separately defaults OFF, max storage 30 days; deletion target **within 7 calendar days after authenticated request** for application-controlled text/report stores and caches. Backup propagation, exact UX/notice/verification and third-party data processing terms remain OPEN; raw audio never persisted.
10. **T-10:** formal Gate T freeze needs explicit owner acceptance of remaining blockers, reviewed requirement↔scenario coverage, independent QA review and proof. A Git commit never constitutes PASS.

### Remaining BLOCKED / NOT APPROVED
- **Open acceptance details:** precise two network profiles; failure-rate ceiling and missing/censored-turn metric policy; physical trial cohort and event synchronization for barge-in/echo; disconnect confirmation timing; timer race exact semantics; score validity computation, expert dataset size, score agreement/tolerances, acoustic validation; consent/deletion backup/third-party compliance. Full requirement/AC/scenario traceability and QA independent review are pending.
- **Gate state:** `GATE_T_VALUES_PARTIALLY_APPROVED__GATE_T_PENDING_BLOCKERS` — **NOT GATE_T_PASS**.
- **Evidence:** no physical benchmark or testing performed in this documentation update. Gate R/P/Architecture/production code/release NOT APPROVED.


## 2026-11-07 — Owner authorization to continue Gate T blocker closure and Gate R preparation

- **Exact owner response:** “Duyệt”, after the summary that Gate T v0.2 values were approved, Gate T still had open blockers, and the next step was completing Gate T blockers while allowing isolated Gate R research/prototypes.
- **Authorized now:** continue **documentation and acceptance-oracle refinement** for Gate T unresolved items, and prepare **Gate R research / isolated non-production compatibility spikes** for LiveKit + Ollama + Edge TTS, obeying WIP=1. Work must be scoped and results recorded with evidence.
- **Not approved by this response:** unknown numeric network conditions, performance failure ceilings, sample sizes/tolerances, disconnect debounce, timer race semantics, backup deletion details, STT design, final acceptance/architecture gates, production code changes, merge, deployment, or release.
- **Current status:** `GATE_T_VALUES_PARTIALLY_APPROVED__GATE_T_PENDING_BLOCKERS`; `GATE_R_PREPARATION_AUTHORIZED__GATE_R_NOT_PASSED`; physical E2E `NOT_RUN`; Architecture `NOT_APPROVED`; production Executor `NOT_AUTHORIZED`.

## 2026-11-07 — Owner confirms existing minilab and authorizes next architecture planning

- **Exact owner statement:** “Phần này đã có minilab nên mới chốt tech stack hiện tại rồi duyệt tiếp.”
- **Decision:** The selected **LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS** stack has already been chosen by the owner using prior minilab work. Do **NOT** reopen the model/runtime selection or demand repeating its CPU-only minilab before continuing documentation and architecture planning.
- **Verified archival evidence:** `docs/research/qwen-runtime-minilab/report.md` compares Ollama vs llama.cpp on the same Qwen weights and reports 30 warm / 3 cold requests per engine. Other historical LiveKit demonstrations are synthetic, and the existing Edge TTS adapter requires streaming/cancel/terms research. These provide different levels of proof.
- **Authorization:** proceed to reconcile existing Gate R evidence, document remaining integration gaps and advance **Architecture ADR planning/review drafts** on `feature/livekit-web-integration`; documentation commits are authorized. No production implementation authorization is implied.
- **Explicitly NOT approved/PASSED:** full Gate T freeze and its remaining physical testing or acceptance-oracle blockers; Gate R integration/compatibility PASS; final Architecture ADR sign-off; production code, deploy, merge or release.
- **Reference:** `docs/voice-coach/GATE-R-EXISTING-MINILAB-EVIDENCE.md`.

## 2026-11-07 — STT streaming core concepts research completed, architecture decision pending

- **User directive:** “Chốt research cơ chế stt core concept để đảm bảo streaming và chịu tải và lỗi tốt.”
- **Research produced:** `docs/voice-coach/STT-STREAMING-RESILIENCE-RESEARCH.ADR-DRAFT.md` with official LiveKit/MDN sources, code audit and streaming/overload/failure-contract options.
- **Research conclusion (NOT a new owner approval):** single authoritative transcript per session; streaming-native server STT is the engineering recommendation for direct LiveKit turn control, measured load and failure recovery; batch `StreamAdapter` is not incremental STT.
- **Owner decision still in force:** Gate 50 previously chose **Chrome Desktop browser-provided Web Speech STT**, including permitted browser-cloud recognition. Migrating the authoritative STT source to server-side streaming would change this prior product choice and requires a separate explicit owner decision.
- **Technology selection unchanged:** LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS. **No STT model/provider chosen**, no silent cloud fallback or new paid provider approved.
- **Gates:** Gate T pending open blockers; Gate R research document completed **but compatibility/load/physical proof still OPEN**; architecture ADR not approved; product implementation not authorized.

## 2026-11-07 — Owner chooses browser-first STT with pluggable provider interface

- **Owner direction:** “Nếu chọn model tts thì không đủ resource để run vì có hơn 4 gb ram nên tôi đan prefer dùng có sẵn browser cần tạo interface để mai kia đổi sang model stt có thể dễ dàng thay thế.”
- **Interpretation / disambiguation:** user is deciding **STT**, based on the last turn about browser-vs-server speech recognition. Keep existing separately approved **Edge TTS** output stack unchanged. The server has approximately 4 GiB RAM; do not require extra server-hosted STT model now.
- **Owner-selected product direction:** Chrome browser-provided SpeechRecognition STT as default, with **pluggable provider-neutral interface** and canonical transcript/turn contract for future server/model STT swap. No dual final authority, no silent provider switch.
- **Supersedes:** the *recommendation*, not evidence, in `STT-STREAMING-RESILIENCE-RESEARCH.ADR-DRAFT.md` for streaming-native server STT as the immediate default. Browser baseline is retained; future server STT remains an option requiring a separate approval.
- **Draft technical design for review:** `docs/voice-coach/STT-BROWSER-FIRST-PLUGGABLE-ADR.DRAFT.md`. Exact interface signature, retry budget, STT future provider, echo algorithm and operational thresholds still pending independent design review.
- **Technical caveat:** Browser STT avoids a local ASR model on the constrained server but recognition can be cloud-backed by Chrome; browser availability is not an SLA. No full-duplex/scale/latency tests were executed.
- **Gates unchanged:** Gate T open acceptance blockers; Gate R not PASS; architecture ADR not finally approved; implementation/release not authorized.


## 2026-11-08 — Owner review of Implementation DAG v2

- **Exact owner response:** “Duyệt, tiếp theo đã có thể implement chưa ?”, following presentation of 11 primary tickets E-00..E-10 and proposed sub-ticket breakdown.
- **Approved scope:** owner reviewed/accepted the **direction and ordering** of the Implementation DAG and sub-ticket decomposition as planning baseline for preparing execution. This is NOT automatically a formal `GATE_P_PASS` because exact dispatch commands, per-ticket baseline SHA, owner/independent reviewers, unresolved interfaces and required gate dependencies remain incomplete.
- **Implementation authorization:** owner **asked whether** implementation may start; this question is **not** a separate explicit authorization to modify product code or override previously stated gate conditions.
- **Open prerequisites:** Gate T acceptance blocker closure + owner sign-off, Gate R integration/compatibility evidence review, separate final Architecture ADR approval, completed Gate P readiness checks, and explicit Gate E go-ahead.
- **Permitted now:** docs, independent review, test design, scoped isolated research/spikes under the already approved boundaries. **Not permitted:** production code changes, merge, deployment or release.
- **Gate status:** `PLAN_DIRECTION_OWNER_REVIEWED`; `GATE_P_PENDING_PREREQUISITES`; `GATE_E_NOT_AUTHORIZED`; real-device G50 `NOT_RUN`.

## 2026-11-08 — Gate T Decision Pack v0.3 proposed for owner review (NOT APPROVED)

- **User requested:** “Hãy tạo Gate T Decision Pack v0.3 cho 7 nhóm blocker còn OPEN, mỗi quyết định có 2–3 phương án, trade-off, khuyến nghị phù hợp với Voice Coach browser-first STT và server ~4GB RAM, tiêu chí PASS/FAIL và những mục phải nghiên cứu thêm. Chưa tự phê duyệt giá trị OPEN; ghi tài liệu vào GitHub branch feature/livekit-web-integration.”
- **Action:** prepared `docs/voice-coach/GATE-T-DECISION-PACK-V0.3.PROPOSED.md` with three candidate options per group (GT-01 network, GT-02 latency/failure, GT-03 barge-in/echo, GT-04 disconnect, GT-05 timer/race, GT-06 scoring calibration, GT-07 privacy/deletion), explicit tradeoffs/recommendations/conditional oracles/research, owner ballot, and the cross-cutting independent GT-08 traceability task.
- **NO new owner selection:** Every v0.3 number or policy — network RTT/loss/jitter/bandwidth and attempt allocation, failure-rate ceiling, audio observer method, 40-trial cohorts, 5-second disconnect grace, authoritative timer handshake, expert MAE/dataset, backup tombstones and external provider disclosure — is **PROPOSED**, **NOT APPROVED**.
- **Existing approved direction preserved:** LiveKit + fixed Ollama Qwen2.5 0.5B + Edge TTS; Chrome browser STT as default with pluggable provider; all explicitly approved Gate T v0.2 values, including 200 physical attempts (50×4), ≤2s p95 target, ≥95% barge-in/echo thresholds, ≤500ms p95 audio-stop, session priority, rubric baseline and consent/deletion SLA.
- **Gate states:** `GATE_T_VALUES_PARTIALLY_APPROVED__V0_3_PROPOSALS_OPEN__GATE_T_PENDING`; `GATE_R_PENDING`; `ARCHITECTURE_NOT_APPROVED`; `GATE_P_PENDING`; `GATE_E_NOT_AUTHORIZED`. No real-device test, model benchmark, privacy/legal verification or deployment is claimed.


## 2026-11-08 — Owner approves Gate T v0.3 Option B for GT-01..GT-07 (research OPEN)

- **Exact owner approval:** “Tôi chọn các phương án Gate T v0.3: GT-01=B; GT-02=B; GT-03=B; GT-04=B; GT-05=B; GT-06=B; GT-07=B. Ghi Decision Log và cập nhật Acceptance Contract trong đúng phạm vi các giá trị đã chọn; mọi mục nghiên cứu/verification vẫn OPEN, chưa tự PASS Gate T hoặc mở Gate E.”
- **Scope:** the explicit **Option B** candidate parameters/policies in `docs/voice-coach/GATE-T-DECISION-PACK-V0.3.PROPOSED.md` are now OWNER-SELECTED acceptance *design values*. All research prerequisites, methods, calibration, independent review and unspecified values marked OPEN remain OPEN. This entry supersedes the prior “v0.3 no owner selection” state, while retaining that proposal as historical evidence.

| ID | OWNER-SELECTED Option B, precise approval scope | Explicit unresolved work — still OPEN |
|---|---|---|
| GT-01 | 200 attempts continue split 50 each G50-W1..W4; **25 baseline + 25 constrained attempts per row**. Constrained network **candidate configuration selected as target**: RTT 150 ms, jitter 30 ms, random loss 1%, upstream 1 Mbps, downstream 3 Mbps; baseline is measured native network. | Shaping tool/topology, whether RTT is added/total and precise jitter distribution, calibration tolerance, Chrome Web Speech cloud path reachability, and repeatable actual measurements. Settings selected as acceptance design targets, **not verified injected network conditions**. |
| GT-02 | Separate latency/availability reporting; **≤5% unsuccessful attempted turns overall**, **≤10% per G50 row**, **≥45/50 successful measurable audible turns per row**; speech-end→first audible pooled successful-turn p95 ≤2s remains approved. **10s observation timeout** selected as proposed test-classification duration, not the latency objective. | Percentile estimator, independently calibrated physical timestamps, treatment of missing/censored/invalid attempts, statistical sample sufficiency and final composite metric implementation; no cherry-picking. |
| GT-03 | Separate positive and negative **trial cohorts**: **40 intentional interruptions + 40 AI-only/echo/noise controls for EACH audio route** (USB headset and built-in mic/speaker), split evenly quiet/moderate noise; independent observer labeling. Existing ≥95% success/echo protection and ≤500ms p95 actual audible-stop targets unchanged. These **160 additional specialist trials do not automatically count** as the 200 latency attempts. | Exact scripts, Chrome-version distribution, onset/stop measurement and observer calibration, environment/noise levels, double-talk/backchannel distinctions, and proper valid-trial denominators. |
| GT-04 | **5-second reconnect grace** proposed as selected default for transient transport disruption: suspend acceptance of new turns/stale output during grace; same authenticated session may resume before confirmation; after confirmed disconnect terminate old session permanently, **no auto report**, 100% deterministic no resurrection/duplicate. Proposed ≥30 deterministic test cases. | LiveKit/Chrome event ordering, distinction between transient vs confirmed failure, server authority and atomic termination, exact grace boundary behavior and cleanup timing, viability under GT-01 constrained network. |
| GT-05 | **Server-authoritative session deadline/state reducer** with browser-observed first-audible tutor audio handshake, deterministic event priority and pending-retry cancellation at expiry; bounded active turn may finish safely, never start a new cycle after expiry. | Trusted/clock-calibrated first-audible handshake, pause audio semantics (cancel/resume chunk policy), time bounds for active turn, exact expiry/retry simultaneous cases and client-server event tie-breaking. |
| GT-06 | **Staged blinded expert scoring validation:** **40-case pilot then 160-case candidate calibration set**, stratified learner levels A1–B2 and topics, two independent blind raters plus adjudication; target per-skill MAE **≤10/100**, **≥90% within ±15 points**, by-level reliability/disagreement reporting. Existing approved score rubric, ≥60s valid learner speech, n/6 arithmetic and pronunciation N/A policy remain unchanged. | Whether the “160” is additional versus total must be frozen in reviewed study protocol (Option B language says “then 160”, intended staged pilot + later 160); benchmark independence/consent, confidence/reliability/coverage, evidence validity (especially fluency timing/acoustics from browser STT), expert agreement and score stability. These numerical targets are **owner-selected proposed acceptance values, not demonstrated validity**. |
| GT-07 | **Just-in-time browser/cloud STT and Edge online TTS processing notice**, independent transcript/report and calibration opt-ins OFF by default, opt-in text/report ≤30 days, delete app-controlled stores/caches ≤7 calendar days upon authenticated request; **deletion tombstone/restore-time suppression + backup rotation proof** proposed policy. | Final consent wording/legal/service terms, backend/backup inventory, **backup propagation deadline NOT selected**, audit log retention/redaction, external provider data handling, actual restoration/deletion test evidence. Do not claim vendor-controlled data erased. |

- **Already-approved values remain intact:** stack LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS; Chrome Web Speech STT as swappable default to avoid local STT RAM usage; L3 G50 Windows/Chrome 4-row matrix; 200 attempted; latency p95 ≤2s; ≥95% intentional barge-in and echo protection, audible stop p95 ≤500ms; 100% deterministic no old-session resurrection; manual end > confirmed disconnect > expiry > new turn; original rubric vectors/N/A; separate OFF opt-ins, 30-day retention, 7-day app store/cache deletion.
- **Not approved/passed:** GT-08 complete Blueprint→AC→SC→oracle traceability and independent QA review, unresolved technical definitions/methodologies, Gate T final acceptance sign-off, Gate R integration/terms validation, Gate P final PASS, Architecture final ADR, Gate E implementation, Gate V release; **physical tests NOT RUN**.
- **Current state:** `GATE_T_V0_3_OPTION_B_VALUES_OWNER_SELECTED__METHODS_AND_QA_OPEN__GATE_T_PENDING`; `GATE_E_NOT_AUTHORIZED`. [Acceptance v2](../voice-coach/ACCEPTANCE-V2.REVIEW.md) reflects the selected values as a non-PASS amendment.

## 2026-11-08 — Continue Gate T Q-01..Q-08 verification planning (NO PASS)

- **Owner direction:** “Tiếp tục”, after recording approval of Gate T v0.3 Option B for GT-01..GT-07 and explanation that Q-01..Q-08 independent research/verification remains OPEN.
- **Scope executed:** created `docs/voice-coach/GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md`, a test-method and evidence workpack with the selected 25+25×4 G50 network allocation, 150ms RTT/30ms jitter/1% packet loss/1 Mbps up/3 Mbps down profile *target*, full 200-attempt ledger with <=5% overall failure/<=10% per row/min45 valid audibles and p95 <=2s, 160 specialist barge-in/echo trials, 5-second reconnect, server timer event oracles, 40+160 expert plan and privacy/backup deletion review.
- **Specific research findings from official documentation:** Chrome SpeechRecognition may use remote server-based processing and its browser-driven output is not a guaranteed offline service; LiveKit `lk.chat` can interrupt and start a response, but text-send transport success is not a verified application-level turn ACK; network impairment must show which paths, including Chrome recognition, are actually shaped.
- **Prohibited claims:** these are **protocol designs**, not calibrated physical network results, E2E testing, performance PASS, provider legal compliance sign-off, expert scoring validation or security fixes. No production code modification, deployment, Gate T PASS, Architecture PASS or Gate E authorization.
- **Status:** `Q01_Q08_PROTOCOL_DRAFT__EVIDENCE_NOT_RUN__INDEPENDENT_QA_PENDING`; `GATE_T_PENDING`; `GATE_E_NOT_AUTHORIZED`. Technical methods and external Blueprint traceability still require review and remaining OPEN resolutions.

## 2026-11-08 — Owner directs minilab/spec planning and independent review only

- **Exact owner direction:** “Cứ update để process minilab hiện tại tập chung lên plan tạo spec còn bước implementaion thì để bên khác process bạn chỉ việc review thôi.”
- **Scope interpreted and applied:** this workstream **reuses and reviews the current minilab, focuses on plan/spec/acceptance/test contracts, and independently reviews code/evidence furnished by an external implementation party**. It does **not** implement/refactor application code, run production Coding Agent, merge, deploy or self-report production acceptance.
- **Handoff artifact:** `docs/voice-coach/MINILAB-TO-SPEC-REVIEW-HANDOFF.md`, with role RACI, PR/evidence/review contract, minilab integration spike spec backlog ML-01..ML-06 and anti-bypass rules.
- **Implementation ownership:** separate team/agent/process to be designated by owner; no claim they have started. Their execution still requires formal prerequisites and distinct Gate E authorization.
- **Existing owner choices unchanged:** Chrome Browser STT default (pluggable), LiveKit, Ollama fixed Qwen2.5 0.5B, Edge TTS; Gate T Option B selections GT-01..GT-07 remain approved values, not measured results.
- **Gate state:** `PLANNING_AND_REVIEW_ONLY`; Gate T/R/P/Architecture still pending; Gate E **NOT AUTHORIZED**, G50 physical **NOT RUN**. No code was changed under this direction.

## 2026-11-08 — ML-01/ML-02 detailed minilab specification handoff (NOT EXECUTED)

- **Owner continuation:** “Tiếp tục”, after defining the review-only workstream and next planning priority ML-01 Browser STT→LiveKit and ML-02 Edge TTS→LiveKit.
- **Documents created:** `docs/voice-coach/minilabs/ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md` and `docs/voice-coach/minilabs/ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md`.
- **ML-01 scope:** distinguish LiveKit transport send from application ACK, verify documented text-input handling, dedupe/epochs/turn ownership, browser recognizer errors, real acoustic barge-in and echo negative controls. **14 planned scenarios, NOT RUN**.
- **ML-02 scope:** Edge TTS online stream MP3 format (verify pinned version), stateful streaming decode to valid PCM, native LiveKit playout, response epoch cancellation, service errors, CPU/RSS/backpressure on ~4GiB server, terms/privacy review. **12 planned scenarios, NOT RUN**.
- **Ownership:** this workstream authors specs and reviews external implementation/evidence, not product code. External minilab execution has not begun from this action; no developer authorization inferred. Fixed Ollama Qwen2.5 0.5B existing minilab reused, no runtime re-selection.
- **Gate status:** `ML01_SPEC_DRAFT__NOT_RUN`, `ML02_SPEC_DRAFT__NOT_RUN`; `GATE_T_PENDING`, `GATE_R_PENDING`, `GATE_P_PENDING`, `ARCHITECTURE_NOT_APPROVED`, `GATE_E_NOT_AUTHORIZED`. No L3 physical, capacity, provider-terms or integration verification claimed.


## 2026-11-08 — Owner approves ML-01 and ML-02 specification handoff

- **Owner response:** “Duyệt”, directly after delivery of the two minilab specification documents and the review-only external implementation handoff.
- **Approved exact scope:** `docs/voice-coach/minilabs/ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md` (14 planned cases) and `docs/voice-coach/minilabs/ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md` (12 planned cases) are **OWNER-REVIEWED / APPROVED AS MINILAB RESEARCH HANDOFF SPECS**, and can serve as scoped requirements for the separately assigned external minilab runner, subject to any necessary version-specific setup and existing authorization/gates.
- **Not inferred:** individual integration alternatives are not technically selected merely by approval of comparison specs; no minilab has executed; no real microphone/barge-in or Edge/PCM capability has passed; no production code, deployment, merge or implementation authority is granted to this review workstream or an external party by this decision.
- **Responsibility boundary preserved:** this workstream plans/writes specs and independently reviews external code/results; separate implementation team runs approved isolated experiments and later production implementation only with distinct Gate E authorization.
- **Next planning backlog:** ML-03 Browser STT resilience/echo and ML-04 4-GiB capacity specs may be drafted in this review-only workstream; not yet executed.
- **Gate state:** `ML01_SPEC_OWNER_REVIEWED`, `ML02_SPEC_OWNER_REVIEWED`; `ML01_RUN_NOT_RUN`, `ML02_RUN_NOT_RUN`; `GATE_T_PENDING`, `GATE_R_PENDING`, `GATE_E_NOT_AUTHORIZED`.

## 2026-11-08 — Continued planning: ML-03 recovery/echo and ML-04 4GiB load specs

- **Owner continuation:** “Tiếp tục”, after owner review/approval of ML-01 and ML-02 research specs, with planning priority explicitly announced as ML-03 Browser STT Recovery & Echo followed by ML-04 Resource & Load Capacity.
- **Created:** `docs/voice-coach/minilabs/ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md` (18 designed scenarios) and `docs/voice-coach/minilabs/ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md` (18 designed scenarios) for future external-runner review.
- **ML-03 research boundaries:** Chrome Web Speech error mapping and finite restart hypotheses; stale recognizer epochs; privacy-safe echo-vs-real barge-in on physical headset and laptop speaker devices, without relabeling mock results as L3. Exact retry budget/noise observer setup still OPEN.
- **ML-04 research boundaries:** reuse approved old Ollama Qwen2.5 0.5B engine minilab; instrument entire co-located ~3917 MiB/3 vCPU WSL footprint, CPU/RSS/swap/PCM backlog and safe admission under 1→2→3→4 **candidate exploratory load**. There is **no accepted supported concurrent-user cap**, no new measured capacity and no runtime/model re-selection.
- **Owner approval scope:** ML-01/ML-02 spec handoff was explicitly reviewed. ML-03/ML-04 are **new drafts for owner review**, not presumed approved by “Tiếp tục”.
- **Ownership and gates:** only documentation written here; external implementer executes separately when authorized; this workstream reviews evidence and PR. `ML03_SPEC_DRAFT__NOT_RUN`, `ML04_SPEC_DRAFT__NOT_RUN`; Gate T/R/P/Architecture pending, `GATE_E_NOT_AUTHORIZED`, L3/L4 NOT RUN.

## 2026-11-08 — Continued spec planning ML-05/ML-06 and six-minilab audit

- **Owner request:** “tiêp tục”, after creation of ML-03 Browser STT Recovery/Echo and ML-04 4GiB Resource/Load drafts, with announced next plan to draft ML-05 Network/Latency and ML-06 Session Security/Reconnect, then audit six-spec consistency.
- **New files:** `docs/voice-coach/minilabs/ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md` (18 planned scenarios); `docs/voice-coach/minilabs/ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md` (22 planned scenarios); `docs/voice-coach/minilabs/REVIEW-INDEX-ML01-ML06.md` (six-spec dependency and blocker matrix).
- **Planning completion:** 6 specs, **102 designed test-case rows**, not executions nor 102 physical turns. ML-01/02 owner-approved as research specs; ML-03/04/05/06 are **DRAFT AWAITING OWNER REVIEW**; all six `NOT_RUN`.
- **Decisions preserved:** GT-01..GT-07 Option B owner-selected; no new arbitrary network tolerance, retry count, percentile estimator, concurrency cap, auth token TTL, first-audible handshake, back-up deletion SLA or live report semantics approved from these spec drafts.
- **Source-observed blocker:** `apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py` labels token route `DEV_ONLY` and accepts caller user_id/room without auth. This is a production-readiness security gap, **not** a change made or tested in this planning update.
- **Role scope:** docs/spec/review only. Isolated minilab and production implementation are external-owned when authorized; no code/tests/physical verification, merge or deployment by this workstream. `GATE_T_PENDING`, `GATE_R_PENDING`, `GATE_P_PENDING`, `ARCHITECTURE_NOT_APPROVED`, `GATE_E_NOT_AUTHORIZED`.


## 2026-11-08 — Owner approves ML-03 through ML-06 research specifications

- **Owner response:** “approved”, directly in response to the request to approve the ML-03 through ML-06 minilab **spec documents** before handing them to the external execution team.
- **Approved scope:** `docs/voice-coach/minilabs/ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md` (18 designed cases), `ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md` (18 designed cases), `ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md` (18 designed cases), `ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md` (22 designed cases) approved **as research/minilab handoff specifications**. ML-01/02 were already approved. Total six spec docs and 102 proposed case rows.
- **Remaining OPEN:** implementation-specific candidate choices (recognizer retry budget, resource/concurrency limits, network shaping calibration/RTT method, percentile estimator and physical observer instrumentation, auth token TTL and 5-second boundary races), independent QA and security/vendor terms, exact lab execution evidence; no numeric capacity or compatibility PASS is inferred.
- **Not approved:** external experiments as already run, code changes, production Gate E, merging, deployment, physical Gate V, Gate T/R/P/Architecture final PASS. External runner must have independent operational authorization for scoped isolation and preserve all selected owner Gate T B thresholds.
- **Role contract:** this ChatGPT workstream writes planning/spec and reviews independent evidence; implementation and execution are owned by another workstream. Next docs-only task is consolidated minilab handoff/reviewer checklist.
- **Current state:** `ML01_ML06_SPECS_OWNER_APPROVED_FOR_HANDOFF`, `ALL_MINILAB_RUNS_NOT_RUN`, `GATE_T_PENDING`, `GATE_R_PENDING`, `GATE_E_NOT_AUTHORIZED`.

## 2026-11-08 — Owner approves Option A: coordinated Gate T/R/Architecture/P work and external isolated minilabs

- **Exact owner approval:** “Tôi phê duyệt phương án A: hoàn thiện Gate T/R/Architecture/P trong một đợt; cho phép đội thực thi bên ngoài tiến hành các minilab isolated theo 6 spec đã duyệt, tuân thủ an toàn, privacy và evidence. Bạn chỉ đảm nhiệm planning/spec và independent review. Không tự PASS gate chưa có bằng chứng; Gate E cần phê duyệt riêng sau readiness review. Ghi quyết định vào GitHub và chuẩn bị handoff.”
- **AUTHORIZED NOW — research only:** a separately assigned **external execution workstream** may run isolated ML-01..ML-06 experiments and experiment-specific ephemeral harnesses under the six owner-approved research specs, safe resource limits, provider terms, privacy protections, no real user credentials/audio persistence, immutable SHA/evidence and independent review. This approval is the external isolated execution authorization; a separate per-run product owner approval is not required merely to begin an in-scope nonproduction experiment, but the external runner must record its identity, environment, permissions and safety manifest before execution.
- **AUTHORIZED NOW — planning/review:** this ChatGPT workstream may prepare/reconcile Gate T/R/Architecture/P in **one coordinated review batch**, draft specs, author review checklists, and independently review externally supplied code/test evidence. It **does not** run minilabs or modify product code itself.
- **NOT APPROVED/PASSED:** Gate T final signed contract; Gate R integration compatibility PASS; final Architecture ADR; Gate P executable-ticket PASS; **Gate E production implementation**, merges, deployment, Gate V, release. **All 102 minilab cases remain NOT RUN here.** The approval does not resolve any OPEN technical definitions, vendor legal/terms, scoring, network clock/observer, token security or QA findings.
- **Handoff:** `docs/voice-coach/minilabs/EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md` (six-spec catalog, mandatory runner manifest, safe execution and independent review checklist); `docs/voice-coach/GATE-TRAP-READINESS-REVIEW-BATCH.V1.md` (T/R/ADR/P workplan, open blockers and owner Go/No-Go preflight).
- **Owner-reviewed spec status:** ML-01..ML-06 **APPROVED_FOR_ISOLATED_RESEARCH_HANDOFF**; execution outcome is **NOT RUN until external evidence arrives**. Gate states remain `GATE_T_PENDING`, `GATE_R_PENDING`, `ARCHITECTURE_NOT_APPROVED`, `GATE_P_PENDING`, `GATE_E_NOT_AUTHORIZED`.

## 2026-11-08 — One-shot minilab start runbook requested

- **Owner request:** “đã tạo plan trong minilab chưa ? để tôi có thể chỉ cần start đucowj luôn thay vì agent lại hỏi”.
- **Scope:** prepare a **start-ready external executor runbook**, not run product code here. Created `docs/voice-coach/minilabs/START-HERE-EXTERNAL-AGENT.RUNBOOK.md` with copy-paste `START ML-01` / `START ML-02` instructions, fixed owner-selected technology, isolated branch/worktree requirement, ordered fail-first tasks, safe defaults, evidence manifests, L1/L2 vs L3 separation, and hard STOP/BLOCKED conditions.
- **Decision preserved:** six isolated minilabs were already authorized under Option A; no new owner choice or agent self-approval. External agent should not ask for previously specified selections, but must honestly report missing necessary permissions/hardware/provider legality. No production implementation, merge/deploy, Gate T/R/P/Architecture PASS or Gate E authorization is inferred.
- **Status:** `START_RUNBOOK_READY_FOR_EXTERNAL_AGENT`, `ML01_ML06_EXECUTION_NOT_VERIFIED`, `GATE_E_NOT_AUTHORIZED`. Only documentation was changed in this workstream.

## 2026-11-08 — Owner requests ML-07 terminal STT→LLM→TTS hardware diagnostic

- **Owner request:** “vậy tạo minilab cho việc tạo scrip cho stt -> llm -> tts để tôi dùng thử qua terminal để check xem khả năng phần cứng xem như nào trước”.
- **Created research specification:** `docs/voice-coach/minilabs/ML-07-TERMINAL-STT-LLM-TTS-HARDWARE-SMOKE.SPEC.md`; 16 designed diagnostic test cases, local Chrome browser STT page feeding a Python terminal host, local Ollama fixed `qwen2.5:0.5b`, online Edge TTS only with reviewed provider terms/privacy, actual host/WSL CPU/RAM/swap and event timing.
- **Intent and limits:** prioritize owner-run hardware proof before production work. Chrome SpeechRecognition requires a browser context; do not replace owner-selected STT with another engine solely for terminal convenience. First smoke deliberately isolates STT+LLM+TTS without LiveKit and is labeled `NO_LIVEKIT_DIAGNOSTIC`, not full voice/latency Gate V.
- **Execution ownership preserved:** external coding agent is to implement temporary isolated research script with one-shot `START ML-07` prompt; this workstream drafts/reviews documentation, no implementation/testing in this action. Owner's request defines ML-07 scope within previously authorized isolated research approach, **not Gate E authorization**.
- **Open blocker:** prior ML-02 independent review has no cleared Edge TTS external provider terms; must not invoke live Edge service until legal/privacy reviewer signs. Offline decoder fixtures and Chrome/Ollama smoke may proceed with honest `TTS_BLOCKED_PROVIDER_TERMS`.
- **Current status:** `ML07_SPEC_CREATED__EXTERNAL_RUNNER_PENDING`, `ML07_SCRIPT_NOT_IMPLEMENTED`, `ML07_NOT_RUN`, `GATE_R_PENDING`, `GATE_E_NOT_AUTHORIZED`.

## 2026-11-08 — Pocket TTS 18M English voice audition: Alba selected for research only

- **Source:** owner supplied “Pocket TTS real-time voice audition — 2026-11-08” report. It states that the **owner selected Alba** after the live-stream audition and considers **this voice audition research task closed**. This log records that owner-reported decision and closure **for this limited research task**, without treating it as a new production technology choice.
- **Reported environment:** WSL2 Debian, Pocket TTS 3.3.0 / English 18M `english_18m_2026-10`, `RAYON_NUM_THREADS=3`, ffplay/WSLg; 3 final voice runs (Alba, Anna, Charles), generated WAV/JSON, `ffplay_exit_code=0` and ASR screen with faster-whisper base.en. Physical speaker audibility and human pronunciation quality were **not independently verified**.
- **Alba reported results:** first audio chunk 55.0ms, stream feed 4.615s, playback complete 9.201s, synthesized audio 8.44s, feed RTF 0.547 (includes playback backpressure, **not pure inference RTF**). Not a valid 4GiB co-location, Qwen concurrency, cancellation p95 or Gate V claim.
- **Documentation-only independent review:** `docs/voice-coach/minilabs/reviews/POCKET18-20261108-ALBA-AUDITION-INDEPENDENT-REVIEW.md`. At review time the repo branch's `scripts/benchmark-light-tts.py` lacked the described `--voice` and `--realtime-demo` switches; actual changed script and generated artifacts were not available in a reviewed immutable commit. Source/metrics remain runner-reported, not independently reproduced.
- **Frozen scope:** `POCKET18_AUDITION_ALBA_SELECTED_RESEARCH_ONLY`, `VOICE_AUDITION_TASK_OWNER_CLOSED`. **Do not repeat** comparative preset selection unless user reopens it. **Edge TTS remains owner-selected production direction**; Pocket CPU TTS is research candidate only. No alteration to T/R/Architecture/P or Gate E; external isolated runner owns future testing, this workstream reviews evidence only.

## 2026-11-08 — Owner clarifies full pipeline already run; focus on feature-level specs

- **Owner statement:** “Tôi đã run với full luồng rồi chỉ là tầng các tính năng chưa clear nên tôi mới cần lên các tính năng kỹ.”
- **Interpretation:** owner reports that **a complete STT→LLM→TTS pipeline has already been executed**; the actual unresolved work is to specify learner-facing features and exact behavioral acceptance in enough detail for an independent external team to implement/verify. Do not ask owner to rerun the generic pipeline or reapprove existing technology choices simply to proceed with feature planning.
- **Evidence boundary:** the earlier `ML-07` experiment was specifically a no-LiveKit / Edge-blocked terminal diagnostic; it is **not** necessarily the owner's other full-flow test. The latest owner statement is recorded as `OWNER_REPORTED_FULL_PIPELINE_SMOKE`, not `GATE_V_PHYSICAL_ACCEPTANCE_PASS` or a claim of independently seen logs; precise SHA, TTS and hardware of that particular run are not inferred.
- **New planning artifact:** `docs/voice-coach/FEATURE-FIRST-SPEC-REVIEW-PLAN.md` maps 11 feature packs FC-01..FC-11 to owner-approved rules, state/action responsibilities, negative scenarios, observable evidence and gates. Immediate priority FC-01..FC-06: session, turn ACK, barge-in/echo, coaching, retry, pause/timer/reconnect; later report/scoring, recovery, auth/privacy, accessibility and measured load.
- **No change to frozen stack:** owner-approved current production choice Edge TTS continues, Pocket18 Alba remains research preset; no re-selection implied. Docs/spec and independent review only here; external implementation separate; Gate T/R/Architecture/P pending and Gate E requires explicit later owner Go/No-Go.

## 2026-11-08 — Full v2.1 functional spec final review candidate (NOT OWNER APPROVED)

- **Owner request:** “Tự reflection để tạp spec hoàn thiện và gửi tôi final để duyệt” following clarification that the full voice pipeline was already exercised and feature layers needed precise specifications.
- **Prepared for review (documentation only):** `docs/documents/voice-speaking-coach-production-spec-v2.1-final-candidate.md`; companion `docs/voice-coach/FEATURE-ACCEPTANCE-CASES-V2.1.FINAL-CANDIDATE.md` (**73 FC Given/When/Then cases and 6 cross-feature races; all legacy AC-01..23 traced**); `docs/voice-coach/SELF-REVIEW-V2.1.FINAL-CANDIDATE.md`.
- **Self-audit:** reviewed historical v2.0.4 canonical spec, Gates 1–52, GT01..07 selected B, Acceptance v2, flows/ADR/DAG, evidence distinctions and latest owner pipeline clarification. Explicitly reconciled difficulty, 5/10/15 duration, first physical audible timer, selected 500ms interruption target vs older 300ms proposal, score N/A/n-valid mean, 5s reconnect, topic/version comparisons and research Pocket Alba vs selected Edge TTS.
- **Approval NOT inferred:** Owner has **not yet approved v2.1 final candidate**; original canonical v2.0.4 remains source of truth under later explicit decisions. Functional approval would allow controlled promotion to canonical **only**; independent Gate T/R/Architecture/P QA/technical sign-off and separate owner Gate E Go/No-Go remain necessary. All new scenario definitions are `NOT_RUN`, no code implementation, no Gate PASS, no release.
- **Remaining OPEN:** verified LiveKit TurnAck, Chrome barge-in/echo, Edge TTS streaming/terms, actual 4GiB, physical observer/network methods, first-audible timer handshake and disconnect tie, scoring validity/fluency, data backup/privacy and independent QA traceability. These are blockers for applicable technical gates, **not requests to rechoose already approved product behavior**.
- **State:** `V2_1_FUNCTIONAL_FINAL_CANDIDATE_AWAITING_OWNER_DECISION`, `GATE_T_R_ARCHITECTURE_P_PENDING`, `GATE_E_NOT_AUTHORIZED`.

## 2026-11-08 — Owner approves canonical Functional Specification v2.1 and 79 acceptance scenarios

- **Exact user approval:** “Tôi duyệt Full Functional Specification v2.1 và 79 Acceptance Scenarios làm baseline chính thức của sản phẩm. Giữ các vấn đề kỹ thuật/QA chưa xác minh ở trạng thái OPEN, không tự PASS Gate T/R/Architecture/P, không mở Gate E. Hãy ghi Decision Log, đồng bộ canonical spec và chuẩn bị Gate E Readiness Pack để tôi duyệt riêng.”
- **Approved now:** `docs/documents/voice-speaking-coach-production-spec-v2.1-final-candidate.md` functional content and 73 feature-level + 6 cross-feature acceptance scenario definitions, as **official product baseline**. This is **content/behavior/scenario-design approval**; all scenarios remain `NOT_RUN` until independent executor evidence.
- **Canonical sync:** prior v2.0.4 document preserved as `docs/documents/voice-speaking-coach-production-spec-v2.0.4-archive.md`; canonical filepath `docs/documents/voice-speaking-coach-production-spec-v2.md` now carries the owner-approved v2.1 functional baseline; immutable pre-approval candidate retained for audit. Approved scenario matrix published at `docs/voice-coach/FEATURE-ACCEPTANCE-CASES-V2.1.md`; its pre-approval candidate retained unchanged. Existing explicit owner decisions in this append-only log remain the tie-breaker.
- **Approval scope excludes:** independent QA method freeze, external integration evidence and provider terms, final Architecture ADR, executable ticket ownership, Gate T/R/P/Architecture PASS, **Gate E**, production source changes, merges, deployments, Gate V/G4/G5 release. No gate gets PASS merely from this approval or a docs commit.
- **Still OPEN:** application-level LiveKit TurnAck and Chrome barge-in/echo source, Edge TTS vendor/privacy/decode/cancel, ~4GiB true co-location, calibrated first-audible/network percentile, 5-second reconnect race authority, scoring/fluency validity, authenticated LiveKit token security, backup deletion/privacy, independent QA/owner readiness review. These are **technical/evidence issues**, not invitations to re-choose previously approved product behavior.
- **Requested next artifact:** `docs/voice-coach/GATE-E-READINESS-PACK.V1.md`: independent T/R/Architecture/P evidence matrix, owners and unblockers, explicit current No-Go and a separate, later owner Gate E Go/No-Go. Preparing the pack **does not constitute a Gate E request for immediate authorization**.
- **Current statuses:** `SPEC_V2_1_FUNCTIONAL_OWNER_APPROVED`, `ACCEPTANCE_79_BEHAVIOR_APPROVED_NOT_RUN`, `GATE_T_PENDING`, `GATE_R_PENDING`, `ARCHITECTURE_PENDING`, `GATE_P_PENDING`, `GATE_E_NOT_AUTHORIZED`. Workstream stays planning/spec/independent-review only, external implementation separate.

## 2026-11-09 — Owner approves Gate T/R closure plan and external isolated evidence work (NOT gate PASS)

- **Exact owner authorization:** “Tôi phê duyệt kế hoạch hoàn thiện Gate T và Gate R theo Functional Spec v2.1 và Readiness Pack hiện tại. Cho phép đội bên ngoài tiếp tục các minilab isolated cần thiết, hoàn thiện acceptance protocol, thu thập evidence và independent review. Không hỏi lại các quyết định sản phẩm đã chốt, không tự PASS Gate T/R khi thiếu bằng chứng, không thay đổi tech stack, không triển khai production và chưa mở Gate E. Chuẩn bị final Gate T/R sign-off pack cho tôi duyệt sau khi review xong.”
- **Approved activity:** progress Gate T method/protocol closure, Gate R **targeted** isolated compatibility minilabs, evidence/manifest collection and independent QA/architecture/privacy/security review. Previous owner-approved Functional Spec v2.1 and 79 BDD scenario definitions remain canonical. Do **not** reopen selected browser STT / LiveKit / fixed Qwen Ollama / Edge TTS, or re-run an already demonstrated full pipeline merely to make another report.
- **Prepared pack:** `docs/voice-coach/GATE-TR-FINAL-SIGNOFF-PACK.V1.REVIEW.md` — 8 Gate T methodological sign-off rows, 8 Gate R evidence rows, 9 explicit unresolved blockers, anti-bypass rules, immutable evidence manifest and reviewer/owner signature template plus copy-paste `START GATE-TR CLOSURE` for the **external** research agent. This is a **ready-to-fill sign-off package**; the *final evidence-backed owner decision version* will be prepared **after** real independent reviews arrive, not automatically now.
- **No gates auto-passed:** Existing T v0.3 GT-01..07 Option B values were already owner-selected; owner's message approves the **work plan**, not independent QA method freeze `GATE_T_APPROVED` or evidence-backed feasibility `GATE_R_PASS`. All 79 functional scenarios and Gate V full device/expert cohorts remain `NOT_RUN` as release acceptance; do not require those complete post-code tests as pre-E evidence.
- **Role and implementation boundary:** this ChatGPT planning/spec workstream authors docs and reviews; external team alone runs scoped isolated experiments in research worktrees and submits hashes/logs. **No production changes, merges, deployments, Gate E authorization or model/provider change.** Edge live calls remain blocked pending provider terms/privacy validation.
- **Status:** `GATE_TR_CLOSURE_PLAN_OWNER_APPROVED`; `EXTERNAL_ISOLATED_MINILAB_CONTINUATION_AUTHORIZED`; `GATE_T_PENDING`; `GATE_R_PENDING`; `ARCHITECTURE_PENDING`; `GATE_P_PENDING`; `GATE_E_NOT_AUTHORIZED`.

## 2026-11-09 — Owner approves Gate T/R sign-off pack v1 as external research/review handoff (NOT gate sign-off)

- **Owner response:** “approved” in direct response to the completed Gate T/R Sign-off Pack v1, Decision Log, external coding-agent handoff, and `START GATE-TR CLOSURE` instructions.
- **Interpretation / scope of this approval:** approve **using** `docs/voice-coach/GATE-TR-FINAL-SIGNOFF-PACK.V1.REVIEW.md` as the working **evidence-intake, research and independent-review handoff** for the external team. The pack is already clearly labeled `SIGNOFF_PACK_PREPARED__EVIDENCE_AND_INDEPENDENT_REVIEW_PENDING`, not an evidence-backed final gate decision.
- **Permitted:** scoped isolated ML-01..ML-06 research as required, GT-01..07/Q-08 protocol completion, collection of exact source SHA and safe logs, independent QA/architecture/security/provider-term evidence reviews, and updating the evidence register with honest `PASS_FOR_SCOPE/FAIL/BLOCKED/NOT_RUN` dispositions.
- **Not permitted:** modifying production code, silently changing Chrome STT / LiveKit / Ollama fixed Qwen2.5 0.5B / Edge TTS selection, invoking unauthorized online Edge synthesis, declaring Gate T or Gate R PASS without verified evidence, approving Architecture/P, opening Gate E, merging, deploying, or declaring physical Gate V/G4/G5 acceptance.
- **Explicit separation:** Functional Spec v2.1 and all 79 scenario *definitions* are owner-approved, but tests remain unexecuted unless later proved by actual artifacts. **Final Gate T/R owner sign-off remains a separate decision after independent evidence review**, followed by Architecture/P decisions and later independent Gate E Go/No-Go.
- **Status:** `GATE_TR_SIGNOFF_PACK_V1_WORKING_HANDOFF_OWNER_APPROVED`; `GATE_TR_RESEARCH_AND_INDEPENDENT_REVIEW_AUTHORIZED`; `GATE_T_PENDING`; `GATE_R_PENDING`; `ARCHITECTURE_PENDING`; `GATE_P_PENDING`; `GATE_E_NOT_AUTHORIZED`.
