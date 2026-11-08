# Voice Speaking Coach — Full Functional Specification v2.1

> **CANONICAL FUNCTIONAL SPECIFICATION v2.1 — OWNER APPROVED 2026-11-08**  
> Date: 2026-11-08 | Scope: private pilot R1, 1:1 English speaking coach  
> Previous canonical draft: [v2.0.4 historical archive](voice-speaking-coach-production-spec-v2.0.4-archive.md) | Owner decisions: [DECISIONS](DECISIONS.md)  
> Companion: [FC-01..FC-11 acceptance scenarios](../voice-coach/FEATURE-ACCEPTANCE-CASES-V2.1.md) and [independent self-review](../voice-coach/SELF-REVIEW-V2.1.FINAL-CANDIDATE.md).  
> **Authority:** Owner approved v2.1 functional requirements and all 79 acceptance scenarios on 2026-11-08. The append-only [Decision Log](DECISIONS.md) remains the owner-decision authority for exact choices. This is the canonical functional baseline; **Gate T/R/Architecture/P remain pending**, Gate E production implementation is **NOT AUTHORIZED**, and no technical or QA evidence is deemed passed by this content approval.

## 0. Executive product decision

Build a **coaching-first, real-time English speaking tutor**. The learner speaks naturally on a selected topic. The system handles true intentional interruption, provides accurate context-sensitive corrections **after** each completed learner turn, supports learner-controlled retry, and ends by the agreed session policy. Learning experience quality—not simply STT→LLM→TTS connectivity—is the release requirement.

**Owner's latest clarification:** the owner has already run a complete STT→LLM→TTS pipeline; the remaining problem is **feature behavior and acceptance completeness**. Record that smoke as owner-reported evidence, not independent Gate V. Do not insist on repeating a generic connectivity/voice/model audition merely to write feature specs. Request targeted integration tests only when a feature contract needs specific evidence.

### Normative scope and evidence language

- **MUST**: R1 functional or safety obligation. **SHOULD**: preferred design; deviations need documented rationale and test. **OPEN**: unresolved engineering or independent QA sign-off; no implicit default. **TARGET**: numeric acceptance goal, not actual measurement. **VERIFIED**: only with exact artifact, code SHA and reviewer.
- **Owner-approved behavior** here stays fixed. Implementation alternatives, thresholds not previously approved, and unresolved provider terms remain OPEN.
- **This ChatGPT workstream:** document/spec/independent review only. Separately assigned external team performs isolated minilabs and—only following a separate Gate E owner authorization—production implementation. No software was implemented by creating this spec.

## 1. Scope, actors, release

**Primary actor:** A1/A2/B1/B2 learner using Chrome Desktop on Windows 11 25H2 x64 with real microphone and headphones or laptop speakers. Learner chooses initial level **explicitly**; levels are self-assessed, not certified CEFR. They choose **5, 10 or 15 minutes explicitly**. One learner and one tutor per session.

**Core R1:** authenticated session, disclosure/consent, microphone/state indicators, browser STT, LiveKit full-duplex media, Ollama conversational tutor, speech output, natural topical conversation, barge-in/echo safeguards, adaptive *correction selection* while **learner controls difficulty**, retry, timer/pause/reconnect/end, visual report, trustworthy scores or N/A, privacy/accessibility and resilience.

**Out of R1:** mobile native app, group lessons, video avatars, RAG as dependency, payments, LLM/model switching, server-hosted alternate STT, public GA before private pilot PASS, phoneme-level pronunciation diagnosis or number without verified acoustic assessment, re-running already closed voice-audition choices.

**Versioned technology baseline (selected; not automatically production-compatible):**
- Learner transcript authority: **Chrome Web Speech SpeechRecognition**, with a pluggable **SttProvider** boundary; browser's remote speech service may process audio; do not create a second server-side authoritative final.
- Transport/agent: **LiveKit** (reuse native WebRTC/media/turn APIs before writing equivalents).
- LLM: **Ollama fixed Qwen2.5 0.5B**, single allowed runtime/model; no fallback or silent switch.
- Speech output: **Edge TTS online** is selected production direction subject to independent service-terms/privacy and streaming/decode/cancel verification. **Pocket TTS 18M / Alba** has an owner-selected **research audition voice only**, not an authorized production provider change.
- Host constraint: approximately **4 GiB available resource envelope** on target server; actual co-location, 3vCPU/WSL, memory and concurrency require measurement; do not infer from a native 16GiB host or a standalone TTS RTF.

## 2. Canonical learner journey (end-to-end feature behavior)

1. **Preflight/notice:** accessible Start screen shows voice-processing disclosure (Chrome may send learner audio to provider; Edge gets tutor text), storage opt-ins initially OFF, microphone permission status, level A1–B2 and duration 5/10/15. Learner can explicitly select/change AI-suggested topic; no silent level/duration selection.
2. **Join/ready:** secure authenticated session and room scoped to learner; browser acquires media permission, LiveKit room audio connected, recognizer ready and tutor starts response. **Server-authoritative wall-clock timer is anchored to the first actually audible tutor speech** via a trusted/calibrated handshake. No timer merely on token issued, model text or queued TTS bytes.
3. **Natural turn:** mic remains available while tutor speaks, unless learner muted/paused; browser STT interim caption is **not a committed turn**, authoritative final is accepted exactly once by session/turn/epoch identity with app-level acknowledgement. In case of uncertainty, ask for clarification rather than invent meaning.
4. **Coaching:** tutor answers the actual meaning with concise, level-appropriate English, normally ≤1 main follow-up question. A communication-impacting error is corrected **after** the learner finishes: corrected English sentence + short English reason + invitation to retry. Minor/awkward-but-clear issues can be batched for later coaching.
5. **Retry:** if first retry remains wrong, offer learner-controlled **retry again or continue**. Silence/non-retry: one gentle reminder, then progress without pressure. Difficulty never changes without learner selection, even if AI suggests it.
6. **Interrupt:** intentional learner speech while tutor audio is physically playing interrupts generation/output and accepts a new learner turn; stale queued/late audio cannot play. Agent echo, noise and ordinary backchannels cannot wrongly create destructive learner turns. Echo handling must work both with USB headset and built-in speakers on the supported matrix; unsupported acoustic behavior is a release blocker, not a silent feature disable.
7. **Control:** learner can request explain/repeat/slower/rephrase/translate explanation to Vietnamese/change topic, pause/resume/mute/end. Pause freezes session timer and conversation. Full control state must be visible and usable by keyboard/screen reader.
8. **End:** early manual End = immediate terminal **without automatic report**. Transient network issue enters **up to 5s grace**; authenticated recovery prior to confirmation may resume the same nonterminal session. Confirmed disconnect is terminal, with **no report** and no resurrection. Normal timer expiry allows only the bounded current turn to finish and a short acknowledgement if needed, then visual-only structured report; never start a new question/retry.
9. **Review/progress:** strengths, evidence-linked high-priority corrections/natural alternatives, retry/improvement notes and next practice focus. Numeric scores only if their skill's evidence/validation permits; pronunciation **N/A** pending acoustic validity. Insufficient eligible speech does not yield fabricated scores. Text/report retention only if opted in.

## 3. Feature contracts (FC-01 through FC-11)

### FC-01 — Onboarding, topic and session initialization (P0)

**Input:** explicit learner A1/A2/B1/B2, explicit 5/10/15min, selected/accepted AI-suggested topic, permissions and privacy preferences. **Output:** authenticated scoped session ID, room, selected level/topic, visible connection/microphone state. AI suggests suitable rotating topics across sessions; learner can change topic/difficulty only by explicit user choice. No forced placement test, silent default or auto-level change.

**Preconditions:** minimal session identity authorization; applicable voice-provider notices; Chrome device support. **Negative outcomes:** denied mic or STT unavailable → explicit unavailable/retry UI, never voice-ready. Room connected alone cannot start timer or count meaningful conversation.

**Owner-selected:** hybrid onboarding refers to starting-level selection/learning ability assessment for coaching; Gate 36 explicitly overrides any automatic difficulty switch.

### FC-02 — STT provider and one authoritative learner turn (P0)

**Inputs:** browser SpeechRecognition interim/final events, lifecycle `stt_epoch`, unique `turn_id`, authenticated `session_id`, `session_epoch`, provider name, final transcript/text. **Output:** validated application-level Accepted/Duplicate/Rejected ACK before LLM is triggered.

**MUST:** interim is transient caption only; a final is accepted once, only for current authenticated active session and epoch; stale, replayed, empty, wrong-owner, paused, expired or already terminal turns are rejected. A successful LiveKit transport send/HTTP 200 alone **is not** an app-level ACK. WebRTC microphone audio may be transported concurrently but may **not** generate a second authoritative STT final.

**OPEN technical proof:** exact documented LiveKit text integration event hook guaranteeing pre-response ACK; Chrome STT lifecycle under AI speech; no guessed API behavior or magic error recovery.

### FC-03 — Real full-duplex, barge-in, echo and TTS cancellation (P0)

**MUST:** keep real mic capture/recognition viable during tutor playback, permit genuine user interruptions to supersede active response epoch, stop previously audible speech, cancel/drain LLM/TTS/PCM/output queues, and reject late chunks. Do not solve echo by dropping **every** final while tutor speaks. Distinguish true barge-in from agent-speaker echo, background noise and low-stakes backchannel using a reviewed candidate/confirmation policy.

**Observable:** candidate speech-start; verified human intention; current `response_epoch`; `cancel_requested`, `output_stopped`, accepted user turn and first new audio. Do not label server `tts.cancel()` as physical output stopped. **Unresolved design:** realistic acoustic separation in Chrome Web Speech; physical headset+speaker results and exact SDK emitter cancel behavior decide whether proposed implementation is viable.

### FC-04 — Conversational behavior and selective coaching (P0)

**MUST:** maintain coherent learner-chosen topic; contextual, concise, friendly English; normally at most one core question per tutor turn; preserve user meaning. Adapt **which errors to correct** to severity and learner ability, *not* automatically change difficulty. Correction is selected after completed learner turn: give corrected English utterance, one short explanation, and opportunity to practice. Low-impact mistakes are stored transiently only as consent allows, for later feedback. For unclear STT, ask clarification and do not assert grammar/phoneme faults.

**OPEN product subdetail:** no numeric correction-per-turn cap approved; avoid inventing one. A bounded spoken reply for latency is an engineering proposal subject to review, not permission to omit essential coaching.

### FC-05 — Correction retry and learner agency (P0)

**States:** `NO_CORRECTION`, `CORRECTION_OFFERED`, `WAITING_FIRST_RETRY`, `FIRST_RETRY_EVALUATED`, `CHOICE_RETRY_OR_CONTINUE`, `RESOLVED`. Retry content must relate to the original correction and preserve intent.

**MUST:** after first incorrect retry, ask learner to choose another try or continue; if learner wants to continue, do not force extra repetition or retroactively mark that correction correct. After silence or not retrying, give **one** gentle reminder then move forward. English-first explanations; Vietnamese only on explicit request and corrected example stays English. A session expiry or manual end cancels pending retry without launching a new coaching cycle.

### FC-06 — Session clock, pause, disconnect and terminal ordering (P0)

**Duration:** 5/10/15 minutes of actual practice wall-clock (learner+tutor+coaching+ordinary waiting), frozen only by explicit accepted pause. Timer state authoritative server-side; starts from trusted/calibrated first **physically audible** tutor speech once runtime ready. Relative clock timestamps may cross machines only after calibration.

**Priority:** `manual_end > confirmed_disconnect > expiry > new_turn`. Reconnect grace **5s**, confirmation source and exact boundary tie-breaker **OPEN to technical/QA sign-off**; before confirmation suppress stale turns/responses. Terminal transitions are idempotent and cannot resurrect. Pause freezes clock and dialogue; cancel/mute/resume of in-flight tutor audio is **OPEN to exact race contract**, not auto-assumed.

**Normal expiry:** allow only the already-active bounded turn, and a short acknowledgment after a learner utterance if needed; no new topic question, no new retry; then visual report. **Early end or confirmed disconnect:** close immediately, no automatic report.

### FC-07 — Visual review, scoring and progress (P1 with quality-critical controls)

**Delivery:** only at normal expiry; text/visual **not spoken**. Show four focused groups: strengths; corrections and natural alternatives with attributed learner evidence; retry/improvement notes; next practice focus. One important point per group; English default, Vietnamese only when requested.

**Six 0–100 dimensions:** Fluency, Communication Clarity, Grammar Accuracy, Vocabulary Usage, Natural Expression, Pronunciation & Intelligibility. **Pronunciation is N/A until expert-calibrated acoustic scoring**; a transcript alone must not be used for phoneme accuracy. More generally any skill without reliable evidence is N/A with reason. Eligible session for longitudinal progress: normal duration and **≥60 seconds valid learner speech**, with sufficient validated evidence. Speaking time must come from auditable timing; if browser STT transcript lacks trustworthy onset/offset markers, speaking duration or fluency measurement must be N/A rather than fabricated.

**Weighted subcriteria:** approved *weight triplets only*, in order Fluency **40/35/25**, Clarity **50/30/20**, Grammar **45/35/20**, Vocabulary **45/30/25**, Natural Expression **40/35/25**; exact subcriterion labels/operational score computation still require educational QA freeze. **No other arbitrary weights**. Overall = **unweighted arithmetic mean of available validated dimension scores**, displayed with **n/6** count; proposed if n=0 → N/A (Gate T presentation review pending). Display one decimal on score/point delta/relative percent.

**Progress:** compare both first eligible baseline and immediately previous eligible session **only when same topic AND rubric/model comparability requirements are met**; use signed point delta and relative percent; reference score=0 or no matching reference → percent N/A / show only available valid reference. Do not silently compare across topic rotation or uncalibrated version.

**Calibration direction already chosen:** 40-case pilot + 160-case expert benchmark (method still to freeze), independent two blinded raters with adjudication; per valid skill MAE ≤10/100 and ≥90% of scored examples within ±15 of adjudicated labels, stratified A1–B2 and topic. These are **targets, not achieved data**. Avoid treating CEFR self-selection as formal certification.

### FC-08 — Failure handling and safe recovery (P1)

**MUST:** explicit user states for mic permission/device, Chrome recognition `onend/onerror`, temporary provider/network refusal, LiveKit drop, Ollama timeout/overload, Edge streaming/decode/network failure. Retry must be classified, bounded and epoch-fenced; no silent `b""` TTS success, endless spinner, second STT authority, model/provider switch or phantom transcript. Distinguish STT service failure from LiveKit confirmed disconnect. On critical loss safely stop new turn acceptance and expose retry/end; do not invent speech.

**OPEN:** numerical retry budgets/backoff and user fallback interaction require reviewed research, never hidden code defaults.

### FC-09 — Authentication, consent, privacy and deletion (P1 safety-critical)

**MUST:** authenticated session ownership and room/token mapping server-side, scoped short-lived tokens, replay/cross-user/foreign-room rejection, rate and input bounds, private secrets, encrypted signaling and media. Existing **dev-only unauthenticated token endpoint accepting supplied room/user** is a production blocker; must be corrected externally before production exposure.

**Privacy:** just-in-time disclosure that Chrome browser speech recognition may send **learner speech** to browser provider and Edge TTS online receives **tutor output text**. Two independent OFF-by-default consent controls: storing transcript/report, and using opt-in calibration data. Do not persist raw learner microphone audio. For opted-in app-managed text/report, max **30 days**, authenticated delete app-managed store/caches within **7 calendar days**. Tombstones/restored backups must not make deleted data visible again. Third-party terms, actual provider processing/retention, backups propagation SLA, precise notice copy and operational log-retention remain OPEN for legal/security review. Don't imply external providers obey app-side deletion.

### FC-10 — Accessible controls and observability (P1)

**MUST:** keyboard/screen-reader accessible Start/Pause/Resume/Mute/End, retry/continue/topic/level controls, captions synchronized to accepted turn/current response, clear permission/recovering/error/ended state, reduced ambiguity while AI/learner overlap. No inert controls or hidden state; display privacy/disclosure before mic access.

**Trace contract:** `run_id`, `session_id`, `turn_id`, `session_epoch`, `response_epoch`, versions, timestamps in known clock domains, attempt outcome, cancellation/error. No raw audio/transcripts in debug logs by default; no JWTs. Trace must correlate actual audio response rather than infer it from LLM text.

### FC-11 — Resource envelope and end-to-end SLO (P2 engineering, pilot blocker)

**Target host:** ~4GiB practical RAM, measured **all actually co-located** LiveKit worker/server, Ollama Qwen model/runtime, TTS decoder/queue, process overhead and OS/WSL/container limits. Load/admission/queue/concurrency caps only from observations; do not assume the historic Ollama text-only minilab or a native 16GiB benchmark represents full production capacity.

**Acceptance:** see §8 G50/GT targets. Standalone Pocket18 Alba audition (55ms first chunk/0.547 stream-feed RTF reported) remains **research-only**; it doesn't replace Edge production or prove full voice p95 and 4GiB co-location.

## 4. Runtime state and invariants

**Session top-level:** `CREATED → READY → ACTIVE ↔ PAUSED`; `ACTIVE/PAUSED → RECONNECTING → ACTIVE/PAUSED` only inside authenticated 5s grace; `ACTIVE → EXPIRING → EXPIRED_WITH_REVIEW`; from any nonterminal state `→ TERMINATED_MANUAL` or `TERMINATED_DISCONNECT`. Recovery after terminal is forbidden; new session gets new ID/epoch. Exact expiry tie boundary is an **open contract**.

**Independent dimensions—not a single mutually exclusive state:**
- Mic: PERMISSION_REQUIRED / LISTENING / MUTED / STT_RECOVERING / UNAVAILABLE.
- Learner: SILENT / SPEECH_CANDIDATE / SPEAKING / END_CANDIDATE / FINAL_ACCEPTED.
- Agent: IDLE / GENERATING / SPEAKING / CANCELLING / COMPLETE / FAILED.
- Coaching: CONVERSING / CORRECTION / RETRY / LEARNER_CHOICE.

**Hard invariants:** final interim separation; exactly-once logical learner acceptance; no response after terminal fence; no stale PCM after interruption; consent OFF implies no persisted transcript; no fabricated acoustic judgment; no silent model/STT/TTS swap; no report after manual end/disconnect. State transition and event ID replay are idempotent.

## 5. Proposed data and API/event contract (design review, not final SDK API)

**Identity envelope (each app event):** `schema_version`, `authenticated_session_id`, `session_epoch`, `event_id`, `producer`, `timestamp_monotonic + clock_domain`; learner final additionally `turn_id`, `stt_epoch`, `provider_id=chrome_web_speech`, `final_text` transient; response events additionally `response_epoch`, `text_segment_id`, `audio_chunk_seq`; timer/reconnect events have server authority and wall-clock metadata.

**Required event classes:** `SessionCreated`, `AudioReady`, `FirstAudibleObserved`, `TimerStarted`, `SttInterim`, `SttFinalProposed`, `TurnAccepted/TurnRejected/TurnDuplicate`, `SpeechCandidate`, `InterruptConfirmed`, `ResponseCancelRequested`, `OutputStopped`, `PauseAccepted`, `ResumeAccepted`, `ReconnectPending/ConfirmedLost/Recovered`, `ExpiryReached`, `ManualEnd`, `SessionTerminated`, `ReportReady`.

**Ownership:** browser owns Chrome recognizer lifecycle and proposed final; authenticated server/gateway owns session validation, turn dedupe and event order; LiveKit owns media transport/agent orchestration; Ollama generates response text; TTS adapter decodes to PCM, manages queue/cancel; **physical client observer** provides measured audible signal, not mere LLM/TTS event. Score/report service owns validated results and consent checks. Native LiveKit text and audio API binding remains evidence-dependent.

## 6. Product UX acceptance

**Screens:** (1) consent+level/duration/topic and mic setup; (2) conversation with visible speech/mic/timer/learning controls and captions; (3) retry/learner choice nonblocking prompt; (4) recovery/degraded state; (5) expiry-only visual report. No hidden mandatory placement.

**Visible promises:** if tutor is speaking, learner may interrupt; if echo separation fails, do not claim full-duplex PASS. If provider unavailable, display meaningful status rather than freezing or silently switching. If score cannot be defended, show N/A with reason. Public GA must not market measured pronunciation without calibrated assessor.

## 7. Security and operational boundaries

- No production exposure of the dev token endpoint; exact auth/room-derived identity, token lifecycle and authenticated end/delete paths require code-level review. Use least privileges and rate limits.
- Do not persist learner raw audio even for QA. Any saved transcript/report requires explicit opt-in and privacy notice; secure logs carry only authorized non-content metadata. Lab fixtures may use synthetic or consented speech in ephemeral test memory; no silent storage.
- Private pilot infrastructure and public media connectivity have separate release considerations. HTTPS and WebRTC ICE/TURN viability must be verified physically. A successful room join isn't media delivery.
- Capture exact Chrome/Windows, Web Speech mode, LiveKit SDK, model digest, Edge TTS version, device and network profile in evidence; failures count in denominator.
- Emergency rollback to a previously validated, clearly labeled **degraded/text-only** mode MAY be offered by separate approval; never label degraded as full voice PASS.

## 8. Test acceptance contract — frozen selected product targets, methods still under QA review

| Gate T v0.3 | Owner-selected requirement | Required evidence / caveat |
|---|---|---|
| **GT-01** | **G50-W1…W4**, 25 baseline + 25 constrained **real attempts each** = **200 total**; constrained target **150ms RTT,30ms jitter,1% loss,1Mbps up/3Mbps down** | Chrome newest/previous Stable × headset/speaker on **Windows11 25H2 x64**; verify network shaping actually touches browser STT provider path; RTT total vs added/tool tolerance OPEN |
| **GT-02** | unsuccessful ≤5% pooled and ≤10% per 50-row; ≥45 valid audible success/row; success-only **p95 speech-end→physically first audible ≤2s**; 10s observation to classify no-audio | all attempted/failure/timeout rows retained, physical clocks calibrated, p50/p95 by stratum, estimator/invalid handling OPEN |
| **GT-03** | 40 true barge-ins +40 echo/noise controls **per audio route**, 160 independent trials quiet/moderate noise; ≥95% each positive/negative, **p95 physical old-audio stop ≤500ms** | independently labeled true vs echo, observer & device calibration; no fake mic proof |
| **GT-04** | **5s** reconnect grace, terminal no-revival/no auto report, propose ≥30 deterministic fault-injection cases with 100% no duplicates | exact confirmation authority and 5s boundary OPEN |
| **GT-05** | server-authoritative timer from first physically audible tutor output; manual end > confirmed disconnect > expiry > new turn; pause freezes | cross-clock handshake, bounded active turn and pause audio policy OPEN |
| **GT-06** | 40 pilot +160 blinded expert study, two raters and adjudication; MAE≤10/100 per valid skill, ≥90% within ±15; ≥60s actual learner speech eligibility | fluency timing evidence, 5 weighted subcriteria triplets, pronunciation N/A without acoustic scorer, validation and rater agreement OPEN |
| **GT-07** | JIT disclosure; transcript/report storage OFF, calibration OFF; opt-in ≤30d; delete app-controlled stores/cache ≤7d; no raw audio | provider terms, backup propagation, log retention and third-party retention OPEN |

**Status interpretation:** user-approved values are normative **targets/oracles**, NOT observed PASS. Gate T can freeze a method after independent QA review before code implementation; actual G50 200 real turns and L4 calibration are Gate V later. Any missing method or unsafe/legal provider condition must be marked BLOCKED, not covered with fabricated samples.

**Required evidence layers:** L1 unit/state/candidate; L2 actual integration and fault injection; L3 real human mic + actual audible speaker on exact G50 matrix; L4 blinded pedagogy/scoring experts; S independent auth/privacy/terms audit. A source observation or fake-mic Playwright test never equals L3.

## 9. Acceptance and implementation traceability

This approved functional baseline is accompanied by a feature-by-feature [Given/When/Then test matrix](../voice-coach/FEATURE-ACCEPTANCE-CASES-V2.1.md) with positive, negative, race and evidence-layer criteria. Existing canonical **VOICE-001..009, CONV-001..004, COACH-001..005, ONBOARD-001, SESSION-001..002, REPORT-001 and PLATFORM-001..006** remain applicable; legacy **AC-01..23** and SC-01..18 must be individually mapped, not discarded. Implementation DAG **E-00..E-10** remains externally owned and blocked until Gate E. No production code tickets are authorized by this functional content approval.

**Release sequence:** full functional content owner review → independent Gate T methodology/coverage freeze and Gate R integration/privacy research → signed Architecture ADR → Gate P executable ticket handoff → **separate Gate E owner Go/No-Go** → external implementation RED/GREEN with independent code review → Gate V physical expert and security QA → G4 private pilot PASS → G5 public GA evaluation and separate release owner decision.

## 10. Known open contracts, not disguised product decisions

| ID | Type | Needed sign-off | Consequence if unavailable |
|---|---|---|---|
| X-01 | engineering | app-level LiveKit text TurnAck / identity + epoch compatibility on pinned SDK | block FC-02/03 architecture |
| X-02 | engineering/provider | Edge TTS online terms, data flow, actual compressed→PCM stream, cancellation | block live Edge integration / production |
| X-03 | acoustic QA | simultaneous Chrome STT with tutor speech; reliable true barge-in vs echo | block FC-03 physical voice acceptance |
| X-04 | technical/performance | measured ~4GiB co-location, queue bounds, safe concurrency | block capacity claim/production resource readiness |
| X-05 | network QA | 150ms RTT added-vs-total, jitter distribution/tolerances, Chrome STT service path, physical first-audible clocks, percentile estimator | block formal Gate T methodology |
| X-06 | security/backend | dev-only token remediation, 5s precise boundary/authority, first-audible trust, pause in-flight output semantics | block security/Architecture |
| X-07 | pedagogical QA | weighted subcriterion labels + score computation/evidence validity for Fluency, expert rater agreement; n=0 UI | no unsupported numeric score |
| X-08 | privacy/legal | provider terms/notices, backup deletion SLA, third-party text retention, logs | block sensitive/live service rollout |
| X-09 | release/process | independent Blueprint/AC traceability, exact E-ticket owner/QA/rollback/SHA | block Gate T/P/E |

These are **bounded review tasks**, not a request to reopen product choices. Each needs a recorded resolution, independent evidence reference and eventual owner sign-off where applicable. Any truly new product decision requires a new explicit owner approval, never defaulted by the agent.

## 11. Definition of Done and owner approval boundary

**Approved FULL SPEC CONTENT baseline (owner 2026-11-08):** this document accurately expresses all owner decisions; each FC-01..11 has positive/negative/race oracles in its companion; all legacy AC requirements remain mapped; contradictions are explicitly resolved by later owner choices; OPEN items have responsible reviewer and evidence to close. No claim of implementation or test PASS is included.

**For later functional release:** Chrome full-duplex real headset/speakers + 200 G50 attempts/160 barge-in/control; calibration and coaching quality; correct no-report/visual review; secure scoped room tokens, explicit consent/retention; observed 4GiB safe behavior; robust recovery; approved SDK/provider terms; owner/QA sign-offs. No waiver by a working STT→LLM→TTS demonstration.

**Owner action recorded:** approved **v2.1 functional specification content and 79 companion acceptance scenarios** as the canonical baseline. This approval **does not** imply Gate T/R/Architecture/P PASS, Gate E authorization, model/TTS provider change or production release. Only a later explicit owner Gate E Go/No-Go after satisfied readiness prerequisites can permit production coding.

## 12. Source provenance and supersession

- Canonical historical parent: [v2.0.4 archive](voice-speaking-coach-production-spec-v2.0.4-archive.md). This approved v2.1 baseline resolves later-owner-decision precedence and adds feature-level contracts without silently modifying historical canonical baseline.
- Decision source: [DECISIONS.md](DECISIONS.md), Gates 1–52, T-01..10, GT-01..07 B, owner clarification full pipeline smoke, Pocket Alba research-only.
- Evidence/review: [Feature-first plan](../voice-coach/FEATURE-FIRST-SPEC-REVIEW-PLAN.md), [Acceptance v2](../voice-coach/ACCEPTANCE-V2.REVIEW.md), [Architecture v2](../voice-coach/ARCHITECTURE-V2.REVIEW.md), [Flow/State v2](../voice-coach/FLOWS-STATE-V2.REVIEW.md), [GT Q01-08](../voice-coach/GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), [Minilab handoff](../voice-coach/MINILAB-TO-SPEC-REVIEW-HANDOFF.md), [Task DAG](../voice-coach/IMPLEMENTATION-DAG-V2.REVIEW.md).
- Existing independently reviewed ML reports describe **different scoped experiments**; do not extrapolate the owner-reported full-flow demonstration, ML-07's non-TTS terminal path, or Pocket18 Alba's standalone audition to production acceptance.

**Document status:** `V2_1_FUNCTIONAL_BASELINE_OWNER_APPROVED__ACCEPTANCE_DESIGNS_APPROVED__QA_AND_TECH_GATES_PENDING__GATE_E_NOT_AUTHORIZED`. No scenario execution or independent QA sign-off is inferred.
