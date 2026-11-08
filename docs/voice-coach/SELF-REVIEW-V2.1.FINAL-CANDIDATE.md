# Self-reflection and independent pre-approval review — Voice Coach Full Spec v2.1

**Date:** 2026-11-08
**Role:** authoring/independent pre-approval review; **not owner approval and not QA execution**.
**Inputs reviewed:** canonical [Full Spec v2.0.4](../documents/voice-speaking-coach-production-spec-v2.md); [owner Decisions](../documents/DECISIONS.md) Gates 1–52, v0.2 T values and GT-01…07 B; [Acceptance v2](ACCEPTANCE-V2.REVIEW.md); [Architecture v2](ARCHITECTURE-V2.REVIEW.md); [Flow/State v2](FLOWS-STATE-V2.REVIEW.md); [Q01…Q08 methods](GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md); [Feature-first plan](FEATURE-FIRST-SPEC-REVIEW-PLAN.md); previously submitted ML-02 / ML-07 / Pocket18 reports as scoped observations.
**Artifacts reviewed:** [Full Spec v2.1 FINAL Candidate](../documents/voice-speaking-coach-production-spec-v2.1-final-candidate.md) plus [73 FC scenarios + 6 cross-feature scenarios](FEATURE-ACCEPTANCE-CASES-V2.1.FINAL-CANDIDATE.md). All scenarios are design-only **NOT RUN**.
**Verdict:** `READY_FOR_OWNER_REVIEW_OF_FUNCTIONAL_CONTENT__NOT_GATE_T_PASS`.

## 1. Self-reflection: earlier approach was too minilab-first

**Mistake caught:** Continuing to propose re-running generic STT→LLM→TTS and audition tests was not aligned with the owner's goal of defining a reliable coaching product. The owner explicitly reports having previously run the complete pipeline; isolated ML-07's restricted no-LiveKit/no-Edge test is only one later experiment and should not erase that statement. We must not demand baseline reruns simply to draft features.

**Correction implemented:** v2.1 treats the pipeline as an **owner-reported tested smoke baseline**, while being precise that no direct verifiable full-path log for that exact run is linked here. It shifts priority to feature contracts, truth of user-visible outcomes, and negative oracles. Targeted research stays only for a blocking interface/security/acoustic detail, not model-selection churn.

**Second mistake caught:** Describing Pocket18/Alba “real-time” streaming auditions as a candidate production TTS switch is premature. The owner chose Alba only for the preset research audition; 55ms chunk/0.547 ffplay feed RTF are not full voice first-audible on an actual 4GiB stack. v2.1 preserves **Edge TTS as selected production direction**, with explicit legal/decoder/cancel blockers. No provider change was made.

**Third issue:** A successful `lk.chat` write, model response, simulated recognition or TTS PCM queue isn't proof of **application acceptance**, genuine **physical audible** playback, or an interruption that stopped the **speaker**. v2.1 requires correlated app TurnAck, response epoch and independent physical observers; all hardware claims remain NOT VERIFIED.

## 2. Conflict audit — exact reconciliation, no silent selection

| ID | Contradiction or version drift | Resolution in v2.1 | Status |
|---|---|---|---|
| C-01 | Gate 6 hybrid auto-adaptive ability vs later Gate 36 | learner chooses A1–B2 and controls all difficulty changes; AI may adapt correction and suggest level **without changing selected difficulty** | RESOLVED from owner |
| C-02 | Older “10–15min conversation” requirement vs Gate 9 | explicit 5/10/15-minute choices; pilot must include all selected durations, never hardcode 15min | RESOLVED from owner |
| C-03 | Gate 42 “AI starts speaking” vs GT-05 trustworthy timer origin | require **actual first physically audible tutor speech** + backend-authoritative timer handshake; trust/calibration mechanics OPEN | Product behavior RESOLVED / method OPEN |
| C-04 | Old PERF-02 suggested **≤300ms** vs GT-03 selected **≤500ms p95** | only owner-selected 500ms is an acceptance target; 300ms historical optional engineering aspiration, not release FAIL | RESOLVED from owner |
| C-05 | “Overall mean six” vs Pronunciation N/A and Gate 30 revised | average only validated available skills; show n/6; when none valid, proposed N/A pending Gate T UI sign-off | RESOLVED formula / n=0 display review OPEN |
| C-06 | Report at all stops vs Gate 14/GT-04 | report only on normal timer expiry; manual early end or confirmed disconnect **no automatic report** | RESOLVED from owner |
| C-07 | Gate 13 “disconnect ends immediately” vs GT-04 5s | transient 5s grace then **confirmed** disconnect ends; verified in-grace reconnect may recover nonterminal session only | RESOLVED product / 5s tie policy OPEN |
| C-08 | Gate 48 headset+speakers vs “pause recognizer during tutor output” branch baseline | must preserve genuine barge-in on both audio routes and reject echo. Cannot simply drop every overlap final | RESOLVED requirement / acoustic implementation OPEN |
| C-09 | Gate 24 topic/version comparability vs Gate 39 rotating topics | rotation allowed; if no comparable same-topic session, show N/A/available reference rather than false progress | RESOLVED from owner |
| C-10 | Historical server streaming-native STT recommendation vs later browser-first decision | Chrome Web Speech is the one final authority behind swappable STT provider; server STT activation requires new owner choice | RESOLVED from owner |
| C-11 | Prior Pocket/llama.cpp baseline vs current fixed stack | fixed Ollama Qwen2.5 0.5B + selected Edge TTS; Pocket18 Alba research-only | RESOLVED from owner |
| C-12 | Synthetic/16GiB minilab readings vs actual ~4GiB production target | hardware capacity remains OPEN; no extrapolation, no automatic Gate R/E PASS | RESOLVED evidence semantics |
| C-13 | Initial OS observed build 26200 and later external 26300 vs G50 target 25H2 | owner-approved G50 target Windows 11 25H2 x64 with Chrome newest+previous Stable; **observations do not redefine supported scope** | RESOLVED from owner |
| C-14 | Owner reports full pipeline vs ML-07 recorded no Edge/no LiveKit | they are distinct runs with distinct evidence; neither nullifies the other; prior full smoke exact artifacts unspecified | RESOLVED provenance |
| C-15 | Scoring learner Fluency from transcript alone vs reliable acoustic timing | transcript may support content/grammar, but speaking duration/fluency requires validated temporal observations; absent proof → N/A | Safety restriction, methods OPEN |

## 3. Feature completeness test (manual document audit, NOT executed testing)

| Review criterion | Evidence in candidate | Result |
|---|---|---|
| Product intent and learner experience explicit | v2.1 §§0–2 | COVERED |
| Eleven FC feature contracts, owner rules vs OPEN separated | v2.1 §3 FC-01..FC-11 | COVERED |
| Input, output, event authority, state, idempotency and races | v2.1 §§4–5; F02/F03/F06 and CF cases | COVERED AT DESIGN LEVEL |
| Coaching correction/retry sample and silence behavior | FC-04/05, F04/F05 | COVERED |
| Full-duplex and echo positive+negative | FC-02/03; F03-01..08 | COVERED AT DESIGN LEVEL; PHYSICAL EVIDENCE OPEN |
| Distinct early/manual/disconnect/expiry outcomes | FC-06; F06/CF | COVERED; EXACT RACE TIMING OPEN |
| Scoring eligible/N/A/6 dimensions/valid mean/progress | FC-07; F07 and GT-06 | COVERED; EDUCATIONAL VALIDITY OPEN |
| Auth/consent/privacy defaults, deletion and third parties | FC-09; F09 + GT-07 | COVERED; LEGAL+BACKUP OPEN |
| Real hardware/network failure denominators | FC-11; F11 + GT-01..03 | COVERED; QA INSTRUMENTATION OPEN |
| Accessibility and failure states | FC-08/10; F08/F10 | COVERED |
| All canonical AC-01..23 mapped | companion “Legacy AC traceability” includes AC-01 through AC-23 | COVERED AT TABLE LEVEL |
| Gate separation and owner authority honored | v2.1 §§8–12, explicit no Gate E | COVERED |

**Document-level coverage is not a PASS result for any feature**. Exact code SDK event hooks, reproduced tests, acoustic observer methods, teacher judgments and security/provider sign-off are not supplied by a spec.

## 4. Anti-bypass challenge questions — would this spec catch common false successes?

| Possible false success claim | Document's rejection rule |
|---|---|
| “`sendText` resolved, therefore user turn accepted” | F02-07 requires separate validated app TurnAccepted before response |
| “SpeechRecognition paused while tutor speaks, therefore echo-free” | F02-06/F03-01..04 require real positive interruption plus negative echo |
| “Decoder emitted PCM, therefore tutor audio stopped within 500ms” | F03-07 and GT-03 require **physically measured** last audible, not server event |
| “Timer started on room join, close enough” | F06-01/02 require true audible start + verified clock handshake |
| “Manual end can show a report anyway” | F06-07/F07-02 block automatic report |
| “We can score pronunciation from text, it sounds good” | F07-04 blocks any unsupported phoneme score |
| “0 score for missing skills; average across 6” | F07-03..06 require N/A and n-valid mean |
| “One failure removed because no timestamp” | F11-03/04 retain attempts, timeout and failure denominator |
| “Dev token URL is already working in local” | F09-01..03 require scoped authenticated production rejection |
| “Edge call returned blank bytes, count success” | F08-05 requires typed failure, no `b""` silent success |
| “Pocket18 sound fast on WSL, replace Edge now” | v2.1 technology authority and Gate R legal/ADR separate |
| “We passed tests on 16GiB Windows, production 4GiB is fine” | F11-01/06 prohibit extrapolation |

## 5. Known gaps that cannot honestly be closed by writing more prose

| Severity | Gap | Responsible follow-up | Gate impact |
|---|---|---|---|
| BLOCKER | Provider terms/legal privacy for online Edge + JIT notice | privacy/legal & external ML-02 runner; primary service terms | R/ADR/E |
| BLOCKER | Real verified LiveKit text input ACK/idempotency and browser STT overlap behavior | external ML-01/03 and architecture reviewer | R/ADR/E |
| BLOCKER | Authenticated server-bound LiveKit token/room; current dev-only route unsafe | external E-01 implementation after Gate E, pre-code ADR/security contract now | ADR/SEC/V |
| BLOCKER | Acoustic real barge-in/echo reliability on headset+speakers | independent QA physical plan + eventual real Gate V | T method / V evidence |
| BLOCKER | Network RTT path/physical audible clocks/percentile and 5s disconnect boundary | external ML-05/06 researcher + QA | T |
| BLOCKER | Scoring subcriterion labels/validity, expert agreement, truthful fluency timing | pedagogy + scoring QA; GT-06 | T/score display |
| BLOCKER | Backup restore suppression and third-party data handling | privacy/security reviewer; GT-07 | T/ADR/E |
| BLOCKER | Actual ~4GiB resource envelope, safe concurrency and queue bounds | ML-04 external perf runner | R/E feasibility |
| PROCESS | Gate T/R/Architecture/P review separately signed; exact external ticket owner/rollback/CI | owner + QA/architect | Gate E |
| PROVENANCE | Exact owner full-pipeline smoke SHA/config/log unavailable in this document review | may reuse existing original test evidence if supplied, no automatic repeat demanded | Not a spec-drafting blocker, evidence for later specific gate |

These issues are **not newly invented product choices**. They are technical validation, methods or security/legal work under the existing approved scope; any change in provider/model or learner behavior requires a new owner decision.

## 6. Authoring limitations and honesty check

- No product code modified, no L1/L2/L3/L4 tests executed, no Chrome real-mic measurements performed in this review.
- No independent audit of a new code revision or actual primary vendor terms by authoring these documents.
- Owner-reported “full flow already run” and externally reported narrow minilabs kept distinct. Do not mark old synthetic reports as L3.
- Estimated spec completeness is a **document coverage verdict**, not a quantified product quality score.
- Explicitly unspecified values are intentionally **OPEN**: browser/server clock trust; reconnection exact boundary; TTS provider authorization; full-duplex echo detection; retry budgets; speech segmentation; skill subcriterion labels/method; physical sample and rater agreement details. Adding guesses to make a document superficially “complete” would undermine its safety and usefulness.

## 7. Self-review disposition and request for owner

**Ready for owner's approval of functional requirements content?** **YES** — complete FC-01..11 learner-facing rules, 73 feature BDD cases +6 cross-feature cases, all legacy AC-01..23 traced, past conflicting owner choices reconciled and all major open technical/QA areas exposed.

**Ready to label Gate T/R/ADR/P PASS, implement production code or release?** **NO.** Those require independent evidence/sign-offs and **separate Gate E** Go/No-Go.

**Requested approval scope:** `OWNER_APPROVES_V2_1_FUNCTIONAL_SPEC_CONTENT_AND_ACCEPTANCE_CASES` only, while all X-01..09 and Gate T/R/Architecture/P technical/QA blockers remain open and are assigned to independent review/external execution. After owner approval, mark this candidate as the source of truth **via explicit controlled promotion**; do not self-approve. External implementation tasks still remain blocked until separate Gate E.

**Final verdict:** `SPEC_V2_1_FINAL_CANDIDATE_READY_FOR_OWNER_DECISION`.
