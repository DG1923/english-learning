# Gate T — Open Decision Pack v0.2 (PROPOSED, NOT APPROVED)

**Date:** 2026-11-07  
**Branch:** `feature/livekit-web-integration`  
**Authority:** latest owner Voice Coach Blueprint; this file only proposes unresolved acceptance details.  
**Owner approval received:** prior Gate T Draft *direction and baseline* reviewed. No blanket acceptance of OPEN parameters.  
**State:** `GATE_T_PENDING`; real-device voice tests `NOT_RUN`; no production implementation authorization.

## Decision table — explicit owner selections required

| ID | Proposal (NOT APPROVED) | Why / risk | Required evidence |
|---|---|---|---|
| T-01 | 200 attempted physical learner turns split 50 each G50-W1/W2/W3/W4; count failures as attempts | Covers version × audio route, prevents cherry-picking. Fifty per stratum is *proposed*, not previously selected | Per-run matrix, raw non-content event timestamps, attempt IDs, fail reasons |
| T-02 | Two network profiles: local baseline and constrained network (precise RTT/loss/bandwidth chosen after reconnaissance); run both Chrome versions and audio modes | Network characteristics materially affect p95; avoid inventing one universal threshold. Profile settings still OPEN | Network tool config, measured RTT/jitter/loss, trace IDs |
| T-03 | Primary p95 from speech-end to first *audible* AI audio, measured on device, threshold <=2s (approved target); timeout and failed-turn handling defined below, error-rate limit separately PENDING | Missing failures from latency distribution could falsely PASS | Timestamp calibration, complete attempted-turn ledger |
| T-04 | Two-stage barge-in oracle: (a) intentional learner utterance starts during TTS, (b) old audio stops and fresh turn is processed; propose preliminary stop p95 <=500ms and >=95% intentional-interruption success **for owner discussion only** | Needs false-interrupt negative control under speakers/headset. Numerical thresholds require user approval | L3 interruption onset/stop markers, assessor labels, cancel epoch traces |
| T-05 | Echo guard: propose >=95% of scripted AI-only speech/noise trials create no learner turn; >=95% legitimate learner interruptions accepted; denominator and quiet/noisy environments to be specified | Avoid a system that "passes" by disabling listening while AI speaks | Separate echo/intent confusion counts on both audio configurations |
| T-06 | Recovery: propose confirmed disconnect ends old session; no resurrected session or duplicate response in 100% of scripted deterministic runs; exact detection time SLA PENDING | Product policy already approved, timing not | L1/L2 transition traces + L3 reconnection scenarios |
| T-07 | Timer concurrency truth table below; propose precedence `manual end > confirmed disconnect > expiry boundary > start new turn` when simultaneous, but **ordering precedence is NOT YET APPROVED** | Avoid new coach cycle when timer expires during retry | Deterministic event-sequence tests, boundary timestamps |
| T-08 | Rubric subcriteria weights proposed below for evaluation *only*. Overall score remains UNWEIGHTED mean of validated available skills | Pedagogical weights must be approved separately; do not infer acoustic score | Expert-labeled reference data, blind annotation, tolerance/stability review |
| T-09 | Privacy: propose visible save toggle OFF by default, separate calibration opt-in OFF by default; text/report deletion request completed within 7 days and no later than retention expiration; **SLA is proposal** | Operational deletion targets need measurable evidence; third-party terms might prevent acceptance | DB/storage inventory, consent/event ledger, deletion tombstone receipts |
| T-10 | Gate T acceptance freeze only after explicit owner approval of each blocking decision, finalized requirement↔scenario mapping and independent QA reviewer | A checked document is not a PASS | signed decision entries, approved contract revision |

## T-01/T-03 measurement ledger proposal

- Every attempted turn has `run_id`, `attempt_id`, `g50_config`, `chrome_full_version`, `os_full_build`, `device_model`, `audio_route`, `network_profile`, `speech_start`, `speech_end`, `first_audio_audible`, `status`, `failure_reason`, `clock_source`, `code_sha`.
- `attempted` includes speech detected with a legitimate intent to interact under the scripted protocol, including failures/timeouts. `successful` requires matching audible reply without stale response.
- Compute p50/p95 from observed **successful measurable** turn latencies; separately report non-success count/rate and missing timestamp count by stratum. **Do not** claim global PASS when the failure rate has no approved limit; do not encode failures as zero seconds.
- A timeout without audible response is a **failure**, not an exclusion. Report censoring separately; decision on whether to assign a sentinel latency for composite gate calculation stays PENDING.
- `<=2s p95` is an owner-selected target, **not an observed result**.
- Proposed 50 turns × 4 configs: two versions × headset/speakers; if only 200 attempts and any turns fail, report both denominator and eligible-latency sample rather than declaring 200 valid p95 observations.

## T-07 timer and termination scenario table (expected product behavior only)

| Event / timing | Already owner-approved behavior | Open oracle |
|---|---|---|
| Voice runtime ready, tutor begins speaking | Countdown starts here | exact authoritative start event emitted by which component |
| Learner presses Pause | Stop timer AND conversation; Resume remaining time | concurrent in-flight TTS/audio cancellation and ordering |
| Learner stops early | Immediate end, **no automatic report** | how shutdown is acknowledged with dropped network |
| Confirmed network disconnect | End session; reconnect creates new session | confirm/debounce time and simultaneous expiry |
| Expiry while learner speaks | finish current learner turn, optional short acknowledgment, no new question | event timing and optional acknowledgment cap |
| Expiry while AI speaking | finish current AI turn, no new turn | bound on one AI turn, cancellation if stalled |
| Expiry during outstanding retry | finish safe active turn, **do not finish pending retry cycle** | identity of active vs pending retry, UI handoff |
| Normal expiry with inadequate speaking evidence | visual report with N/A rather than invented scores | exact report empty-state copy |

## T-08 scoring weight options (proposal; no score policy changes authorized)

Six skills: Fluency, Communication Clarity, Grammar Accuracy, Vocabulary Usage, Natural Expression, Pronunciation & Intelligibility.

- **Overall:** continue owner-approved simple arithmetic mean of available **validated** skill scores; display contributing `n/6`. If `n=0`, proposed Overall `N/A`, explicitly pending owner.
- **Per-skill subcriteria** candidate, subject to expert review:
  - Fluency: continuity 40%, hesitation/restarts 35%, rhythm 25%.
  - Clarity: understandable intent 50%, relevance 30%, coherent response 20%.
  - Grammar: structure 45%, agreement/tense 35%, meaning-preserving self-repair 20%.
  - Vocabulary: appropriate word choice 45%, range 30%, collocation accuracy 25%.
  - Natural Expression: idiomatic phrasing 40%, conversational fit 35%, pragmatic tone 25%.
  - Pronunciation: **N/A until approved acoustic assessor**; do not infer from STT transcript.
- Benchmark proposal: blinded dual expert annotations, stratified by A1–B2 and topic, adjudicate major disagreements; numeric dataset count and admissible drift/MAE remain OPEN.
- 60 seconds minimum **valid learner speaking** for session eligibility is approved, but validity computation and speech-quality exclusions remain OPEN.

## T-09 privacy contracts proposal

- No persistent raw audio; no QA voice/video recording. Only minimized, non-content event traces and authorized text evidence.
- Opt-in transcript/report storage (max 30 days) separate from calibration-data opt-in; both default OFF (default is proposal).
- Request deletion must remove persisted text/report from all application-controlled stores and caches. Proposed SLA seven calendar days after authenticated request; exact propagation and backup behavior PENDING.
- Consent notice must disclose Chrome STT provider processing where applicable and online Edge TTS text sent for synthesis. Validate terms and third-party processing independently in Gate R.

## Status and next transition

| Gate | Current |
|---|---|
| Gate T direction reviewed | OWNER REVIEWED |
| T-01..T-10 detailed options | PROPOSED / PENDING OWNER |
| Physical G50 acceptance | NOT RUN |
| Gate T formal approval | PENDING |
| Gate R isolated prototype | PERMITTED, not demonstrated here |
| Architecture ADR | DRAFT / NOT APPROVED |
| Production implementation | NOT AUTHORIZED |

**No fabricated PASS:** the proposals above may be rejected or modified independently. Do not write these numbers into code/tests as fixed release standards until each applicable owner decision is recorded.
