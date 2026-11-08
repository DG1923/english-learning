# FC-01..FC-11 — Feature Acceptance Scenarios v2.1

**Status:** `OWNER_APPROVED_FUNCTIONAL_ACCEPTANCE_BASELINE_2026-11-08__INDEPENDENT_QA_METHOD_PENDING__ALL_79_NOT_RUN`.  
**Scope:** detailed executable oracles for [Full Functional Spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md). These are scenario definitions, **not** test results, code and release permission.  
**Legend:** L1 = deterministic/unit; L2 = actual integration/fault injection; L3 = human real microphone + audible physical Chrome/audio; L4 = blinded teaching/scoring expert; S = independent security/privacy audit. A label lists evidence needed, **not** observed test execution.  
**Evidence:** test ID, owner-approved FC/AC ID, preconditions, action, expected event/state/UI, negative control, layer, exact SHA, source versions, device, all attempts including fail/timeout, QA reviewer, red/green and clock-domain proof. Critical security or echo/false-turn bypass is FAIL, not compensated by other passes.

## FC-01 — Start / explicit level / topic (AC-01,08,17)

| ID | Given | When | Then (PASS oracle) | Layer |
|---|---|---|---|---|
| F01-01 | Start screen, none chosen | press Start without explicit level/duration | block Start and show required A1–B2 and 5/10/15 controls; no silent default or room token | L1+L2 |
| F01-02 | A1 +5min explicitly selected, authorized identity | accept AI-suggested beginner topic and Start | room/session identity matches owner; topic visible, tutor starts relevant English introduction | L2+L3 |
| F01-03 | Level B1 and active talk | AI suggests B2 | visible suggestion only; remains B1 until learner explicitly selects B2 | L1+L2+L4 |
| F01-04 | Topic in progress | learner says “Can we talk about work instead?” | conversation changes topic without resetting session timer or voice model; no forced old-topic script | L2+L4 |
| F01-05 | New eligible session with prior topics | learner requests AI choice | suggest level-appropriate topic with approved rotation policy; topic ID logged without personal data leakage | L1+L2 |
| F01-06 | Mic denied / browser recognizer absent | learner presses Start | accurate permission/unavailable state; no false LISTENING badge, no timer or fake transcript | L2+L3 |

## FC-02 — Browser STT and canonical learner turn (AC-01,05,06,14,17)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F02-01 | Active authenticated session, speech interim only | recognizer emits partial phrase | update transient caption only, zero committed turns/LLM calls | L1+L2 |
| F02-02 | One valid Chrome final with current session/epoch | deliver over supported LiveKit app path | app-level TurnAccepted with matching turnId BEFORE response, exactly one learner turn | L1+L2 |
| F02-03 | Same final turnId retried via transport | deliver again | TurnDuplicate, no second coach response | L1+L2 |
| F02-04 | Recognizer restarted into new stt_epoch | stale old callback/final arrives | TurnRejected as stale, no model call | L1+L2 |
| F02-05 | Session belongs to learner A | forged session ID from learner B sent | unauthorized; no data/room/turn accepted | L2+S |
| F02-06 | Agent is still speaking | real learner final arrives during overlap | valid intentional utterance not universally discarded by speaking flag; echo safeguards applied | L2+L3 |
| F02-07 | LiveKit text send promise resolves | app handler is absent or rejects | transport success does **not** appear as TurnAccepted; retry/error visible and no unauthorized reply | L1+L2 |

## FC-03 — Intentional barge-in, echo and audio epoch (AC-02,03,04,07,17)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F03-01 | Tutor physically audible via USB headset | learner clearly interrupts | old audio stops and new turn accepted; independently measured latency, ≥95% positive success and ≤500ms p95 old-audio stop on full cohort | L3 |
| F03-02 | Tutor audible via built-in speaker+mic | learner clearly interrupts | real barge-in works despite echo path; measure separately, don't silently downgrade | L3 |
| F03-03 | Speaker tutor audio leaks into mic, no human learner | Chrome STT detects echo-like text | no false destructive turn, no duplicate AI reply; record negative/control trial | L1+L3 |
| F03-04 | Random cough/background noise | overlap with AI | no destructive false turn under independently approved control definition | L3 |
| F03-05 | Learner says ordinary “mm-hmm” without takeover intent | overlap with tutor | do not abandon tutor turn incorrectly; classify according to reviewed backchannel policy | L3+L4 |
| F03-06 | Response epoch 7 queued PCM; epoch 8 begins | delayed epoch-7 encoded/decoded chunk arrives | stale bytes discarded; old audible content cannot reappear | L1+L2 |
| F03-07 | LLM streaming, TTS started | confirmed interrupt then cancel | model/TTS/queue stop; physical AudioStopped is distinct from cancel call | L1+L2+L3 |
| F03-08 | User pauses naturally mid-word/phrase | 0.5/1/2s hesitant speech | no premature forced correction; count early cutoff on physical scripted dataset | L2+L3 |

## FC-04 — Coaching-first conversation and selective correction (AC-08,09,11,12,23)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F04-01 | A2 learner finishes “Yesterday I go London” | meaning preserved | offer “went” correction after completed turn + short English why + retry; no interruption mid-sentence | L2+L4 |
| F04-02 | Grammar issue does not obstruct understanding | learner completes contextual point | reply meaningfully and queue lower-priority issue for later review rather than reflexive correction | L2+L4 |
| F04-03 | STT final is low confidence / unintelligible | tutor prepares correction | ask clarification instead of inventing learner grammar/phoneme error | L1+L2+L4 |
| F04-04 | Learner gives unexpected meaningful answer | topic conversation continues | reply to actual content and at most one core follow-up, not next prewritten question | L2+L4 |
| F04-05 | Learner says “I don't know how to say this” | word-search / hesitates | short hint or phrase starter and return speaking control, not forced completion of learner sentence | L2+L4 |
| F04-06 | Learner asks “Can you explain in Vietnamese?” | language switch request | explanation in Vietnamese; corrected model sentence remains English; otherwise English is default | L2+L4 |

## FC-05 — Retry recovery and choice (AC-09,10,11,23)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F05-01 | Coach has just corrected a meaning-affecting error | learner attempts first retry correctly | acknowledge progress briefly, continue topic, mark retry resolved with evidence | L1+L2+L4 |
| F05-02 | First retry still wrong | learner finishes retry | offer **try again or continue** without automatically forcing an additional attempt | L1+L2+L4 |
| F05-03 | Choice prompt active | learner explicitly chooses Continue | close practice loop and continue; no hidden unbounded retry | L1+L2 |
| F05-04 | Retry prompt active; learner silent | silence state reaches approved boundary | one gentle reminder only, then continue; timer still counts unless paused | L1+L2 |
| F05-05 | Retry active | expiry/manual end/confirmed disconnect occurs | no new retry/correction prompt after terminal priority event; report only on normal expiry | L1+L2 |

## FC-06 — Server timer, pause, reconnection and final end (AC-13,21)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F06-01 | Session created / room connected, no speaker audio | model/TTS queued but not audible | timer remains unstarted; mere connection or first byte not sufficient | L1+L2+L3 |
| F06-02 | Tutor first speech becomes physically audible | trusted observer + server time handshake | timer starts once, authoritative selected duration; clock-domain calibration recorded | L2+L3 |
| F06-03 | Timer active and tutor/learner speaking | learner presses Pause | wall-clock and conversation freeze, no fresh turns; in-flight audio semantics must match signed race contract | L1+L2 |
| F06-04 | Paused with 3:20 remaining | Resume accepted | same remaining duration resumes, no double timer or old TTS leak | L1+L2 |
| F06-05 | Network drops for less than 5s; owner authenticated | validated recovery before confirmed disconnect | resume same session and epoch with no duplicate tutor, pending safe STT recovery | L1+L2 |
| F06-06 | Network absence persists beyond 5s and confirmed | reconnect arrives after terminal | terminal without report; no resurrection, cached audio or old turn | L1+L2 |
| F06-07 | Manual End collides with expiry or disconnect | apply same timestamp events | manual End wins, immediate termination, no auto report; idempotent replay | L1+L2 |
| F06-08 | Deadline reached during learner or tutor active turn | complete bounded active turn | short acknowledgment if needed, no next question or retry; visual report shown | L1+L2+L3 |
| F06-09 | Deadline vs new final at same boundary | reducer processes in adversarial order | expiry priority blocks starting new turn; time boundary/tie rule explicitly reviewed | L1+L2 |

## FC-07 — Report, skill scoring, comparisons (AC-12,21,22,23)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F07-01 | Valid normal expiry and reliable observed dialogue | report generated | **visual only** four focused groups, concrete learner evidence/next focus, no spoken review | L2+L4 |
| F07-02 | Early End or confirmed disconnect | session terminates | no automatic report, no stored fallback report | L1+L2 |
| F07-03 | Valid learner speech <60s | normal expiry | session ineligible for progress scoring; show reason/N/A, no fabricated baseline | L1+L2 |
| F07-04 | No calibrated acoustic assessor | pronunciation requested/scored | provide target model if requested but Pronunciation & Intelligibility score N/A, no phoneme fault guessed from transcript | L1+L4 |
| F07-05 | Five validated skill values and one N/A | overall requested | unweighted mean of 5 valid, display “n=5/6”; don't divide by six | L1 |
| F07-06 | Zero valid dimension scores | report displayed | overall N/A proposed pending Gate T; no 0/0 or synthetic 0 score | L1 |
| F07-07 | Eligible current session, baseline same topic + versions | progress displayed | signed point and relative percent deltas to valid baseline and previous comparable session, one decimal | L1 |
| F07-08 | Different topic/model/rubric or baseline score zero | user views progress | incomparable reference omitted/N/A; if reference=0, point delta valid but relative % N/A | L1+L2 |

## FC-08 — Recoverable errors / hard failure (AC-05,06,15)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F08-01 | Microphone permission denied or unplugged | attempt new voice turn | STT_UNAVAILABLE visible; no fabricated final, permission guidance and End path | L2+L3 |
| F08-02 | Chrome recognizer `onend` while LiveKit connected | retry eligible under reviewed policy | classify as STT event, not room disconnect; bounded epoch-safe restart | L1+L2 |
| F08-03 | Chrome network recognition service refuses | retries exhausted | visible failure, no covert server STT/model switch | L1+L2 |
| F08-04 | Ollama timeout/overload | learner final accepted | agent records failure and safe interruption, never infinite response or falsely playable TTS | L1+L2 |
| F08-05 | Edge encoded stream malformed / silent `b""` | synth step fails | typed error visible and no zero-byte success, no stale audio | L1+L2 |
| F08-06 | LiveKit transient connection loss | Chrome STT still active | safe session recovery follows FC-06; do not conflate browser provider failure with disconnect authority | L1+L2 |

## FC-09 — Auth, scoped rooms, consent/privacy (AC-16,20)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F09-01 | Unauthenticated caller | POST dev-style token request with arbitrary user_id/room | **production variant rejects**; no public exposure of legacy unauthenticated token behavior | L2+S |
| F09-02 | Authenticated learner B | mint token for learner A room | unauthorized; no JWT or room metadata leaks | L2+S |
| F09-03 | Valid learner room session | reuse expired/wrong-room/tampered token | denied, least-privilege grants, safe audit metadata | L2+S |
| F09-04 | First mic interaction | notice displayed | accurately disclose browser-provider audio processing and Edge service text egress before required consent/permission | L2+S |
| F09-05 | Both opt-ins OFF | normal conversation and expiry | no persisted transcript/report/calibration; no raw microphone audio anywhere | L2+S |
| F09-06 | Transcript storage opt-in ON, calibration OFF | session completes | transcript/report ≤30d application storage, no calibration dataset; revoke and delete available | L2+S |
| F09-07 | Authenticated deletion request, backup restoration later | delete app-managed data/cache within 7 calendar days | tombstone prevents restoration visibility, backup/vendor obligations accurately documented; proof required | L2+S |

## FC-10 — Accessible UI and traceable observation (AC-09,19)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F10-01 | User keyboard only | navigate and activate Start/Pause/Mute/Resume/End | all controls usable, focus/order and status accessible, no inert button | L2+manual |
| F10-02 | Screen reader | recognizer unavailable/timer expiry | descriptive announcements, no audio-only required information | L2+manual |
| F10-03 | Tutor response canceled due to barge-in | captions and audio response update | caption lineage follows current response epoch; stale reply not shown as active | L1+L2 |
| F10-04 | Timeout/missing audio and all other turns counted | metrics export | all attempts and failures retained with clock domains and exact versions; no 0ms fabricated success | L1+L2+L3 |
| F10-05 | Privacy controls OFF | inspect debug, network, logs and artifacts | no JWT/raw audio/unauthorized learner text persisted | L2+S |

## FC-11 — 4GiB and observed latency (AC-17,18, multi-feature)

| ID | Given | When | Then | Layer |
|---|---|---|---|---|
| F11-01 | 4GiB actual WSL/cgroup host + all co-located processes | run 1 real conversation | sample process/host RSS/PSS, CPU, swap, queue, crash; safe bounded operation with accurate topology | L2+L3 |
| F11-02 | Additional concurrent sessions 2→3→4 as research variants | bounded admission test | no assumed max; unsupported load rejected predictably; preserve timeout/failure totals | L2 |
| F11-03 | Approved G50 four rows | 25 baseline+25 constrained each | ledger contains **200 real attempted turns**, every failure/censored case retained | L3 |
| F11-04 | Valid successful first-audible observations | calculate latency | p95≤2s on successes, unsuccessful overall≤5%, ≤10% each row, ≥45 valid/row; 10s only failure timeout | L1+L3 |
| F11-05 | Network profile target selected | apply emulator | independently prove actual browser STT route coverage and calibrated RTT/jitter/loss/bandwidth; else BLOCKED | L2+L3 |
| F11-06 | Standalone 16GiB Pocket/ML07 evidence only | attempt 4GiB capacity or Gate V claim | reject extrapolation; mark capacity/physical voice N/A until measured on target | L1+review |

## Cross-feature adversarial cases (no bypass)

| ID | Concurrent conditions | Required oracle | Layer |
|---|---|---|---|
| CF-01 | Real barge-in and pending retry/coach explanation | old response epoch canceled, new learner turn honored; no stale coaching audio/question | L1+L2+L3 |
| CF-02 | Pause while tutor audio queued and browser STT final pending | timer frozen, no newly committed turn; explicit signed in-flight audio handling; no ghost TTS on resume | L1+L2 |
| CF-03 | Manual End, confirmed disconnect and expiry at same boundary | manual End wins and no report; terminal fence monotonic | L1+L2 |
| CF-04 | Expiry during active retry while network reconnecting | priority and 5s semantics applied deterministically; no new retry/question after expiry; terminal may suppress report on confirmed disconnect | L1+L2 |
| CF-05 | Chrome provider service error but WebRTC still connected | do not mark confirmed LiveKit disconnect; report STT recovery state | L1+L2 |
| CF-06 | Learner changes topic between eligible scoring sessions | compare same-topic/version references only; missing prior match yields N/A, no cross-topic fake progress | L1+L2 |

## Legacy AC-01..AC-23 traceability (must not be orphaned)

| Existing AC ID | Primary feature scenario IDs |
|---|---|
| AC-01 | F01-01/02/06, F02-01/02, F11-03 |
| AC-02 | F03-01/02/07 |
| AC-03 | F03-05/08 |
| AC-04 | F03-03/04 |
| AC-05 | F02-04, F03-08, F08-02 |
| AC-06 | F04-03, F08-01/03 |
| AC-07 | F03-06/07 |
| AC-08 | F01-03/04/05, F04-04 |
| AC-09 | F04-01/02, F05-01/02 |
| AC-10 | F05-02/03/04 |
| AC-11 | F04-05, F05-04 |
| AC-12 | F04-03, F07-04 |
| AC-13 | F06-01..09, CF-02/03/04 |
| AC-14 | F08-04, F11-01, fixed model state in Full Spec |
| AC-15 | F08-01..06 |
| AC-16 | F09-01..03 |
| AC-17 | F01-02, F03-01..08, F11-03..05 |
| AC-18 | F06-05/06, F11-05 |
| AC-19 | F10-01/02/03 |
| AC-20 | F09-04..07, F10-05 |
| AC-21 | F06-08/09, F07-01/02 |
| AC-22 | F07-03..08 |
| AC-23 | F04-06, F05-01..05 |

**Traceability quality:** every legacy AC-01..23 appears at least once, but test execution implementation is not yet supplied. Before Gate T PASS, independent QA must cross-validate canonical VOICE/CONV/COACH/SESSION/REPORT/PLATFORM requirements, physical instrumentation, datasets, correct method and exact case fixtures; a table alone cannot pass Gate T.

## Evidence manifest and review readiness

Every test outcome must include: `run_id`, `case_id`, `code_sha`, spec/rubric/protocol versions, L1/L2/L3/L4/S level, OS build/Chrome versions, headset/speaker model, STT provider/mode, LiveKit SDK and media route, fixed Ollama model digest and response ID, TTS version/codec, network topology and measured profile, clock calibration, attempt status, correlated session/turn/epoch and observer attribution. Do not persist raw audio or nonconsented text.

**QA exit:** independent reviewer must approve negative cases, real-device/script cohorts, scoring validity/uncertainty and privacy/legal evidence. Product owner explicitly approved these 79 scenario definitions as the functional baseline on 2026-11-08; independent QA still must sign execution methods and evidence. Current artifact `SPEC_TEST_MATRIX_OWNER_APPROVED_FOR_FUNCTIONAL_BEHAVIOR__ALL_NOT_RUN__GATE_E_NOT_AUTHORIZED`.
