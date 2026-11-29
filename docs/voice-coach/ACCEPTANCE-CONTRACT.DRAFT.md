# Voice Coach — Gate T Acceptance Contract (REVIEW DRAFT v0.1)

**Date:** 2026-11-07
**Status:** OWNER AUTHORIZED TO DRAFT; **NOT APPROVED / NOT FROZEN / NOT TESTED**
**Scope:** latest owner-approved Voice Coach Blueprint, Windows 11 25H2 x64, Chrome Desktop current + preceding Stable, four device configurations G50-W1..W4.
**Tech direction:** LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS. Installed/operational integration is NOT proven.
**Precedence:** full owner Blueprint > this synchronized contract > code baseline (observed implementation) > old GitHub documents.
**Historical cross-reference:** `docs/acceptance/VOICE-001.md` AC-01..23 and the existing QA pack are useful catalogs but **not frozen normative criteria**.

## Evidence levels / anti-bypass
| Layer | Proves | DOES NOT prove |
|---|---|---|
| L1 unit | deterministic functions, state and score arithmetic | real speech |
| L2 integration/simulated browser | API contracts, transition handling, mock failures | acoustic interruption or echo |
| L3 physical-device real mic/real audible playback | media route, echo/barge-in, real voice latency | coaching pedagogy judged independently |
| L4 independent human expert review | correction accuracy, fluency/naturalness, scoring stability | transport security unless separately audited |

**Hard stops:** no synthetic STT injected into L3; no mock LiveKit for L3; no "connected" label as audio proof; no HTTP 200 as voice proof; no fabricated scoring; no production persisted raw audio/video; never suppress or drop failing turns from metric denominator without an approved exclusion rule. Independent evidence includes code SHA, test IDs, timestamps, non-content traces, device/build, reviewer identity or approval marker and failures. No recordings persisted.

## Ten scenario groups and provisional acceptance oracles

| Group | Scenarios / focus | Positive oracle | Negative / failure oracle | Layer |
|---|---|---|---|---|
| G01 | Mic, permissions, device switching, mute | explicit permission, real mic publishing, audible agent response | denial/unplug/mute prevents fake input | L2+L3 |
| G02 | Topic conversation, learner levels, unscripted flow | coherent topic continuity, appropriate language, learner controls level | no fabricated understanding, no automatic level change | L3+L4 |
| G03 | Coaching and correction/retry | correct after learner turn, English-first, concise model, retry invitation, learner decides further retry | no mid-sentence correction, no forced retries, no invented corrections | L2+L4 |
| G04 | True barge-in, echo, double-talk | intentional speech can interrupt audible TTS and start new turn; old chunks cancelled | AI self-echo, filler, noise not mistaken for interruption | L1+L3 |
| G05 | 5/10/15-min timer, pause/resume, expiry/early exit | countdown starts when runtime ready and AI begins speaking; pause freezes both; normal expiry visual-only report | early exit/disconnect no auto report; expiry never opens new retry/question | L1+L2+L3 |
| G06 | Network/service failures, reconnect | confirmed disconnect ends session, new session clean; failures visible | no old-session resurrection, duplicate turns or stale audio | L2+L3 |
| G07 | Latency/responsiveness | >=200 real turns, p50/p95 and failures measured; target p95 speech end -> first audible <=2s | no cherry-picking, no silent timeout exclusion | L3 |
| G08 | Six-skill score, evidence and progress | validated available skills only, overall mean/count n/6, missing N/A+reason; comparable baseline/previous refs | no pronunciation score without validated acoustics; no invalid cross-topic/rubric progress | L1+L4 |
| G09 | Consent, text retention/deletion | separate opt-in; transcript/report <=30 days, request deletion; no raw audio saved | opt-out no persistence, revoked consent reflected; external data disclosures | L2+security audit |
| G10 | Faults, regression, security, accessibility | authorized token/session, unique turns, accessible controls, safe recovery | forged user/room access denied, old chunks ignored | L1+L2+L3 |

## G50 physical acceptance matrix (OWNER APPROVED SCOPE, NOT EXECUTION)
| ID | OS | Browser selection | Input/output |
|---|---|---|---|
| G50-W1 | Windows 11 25H2 x64 | Chrome newest Stable | USB headset + mic |
| G50-W2 | Windows 11 25H2 x64 | Chrome newest Stable | laptop mic + speakers |
| G50-W3 | Windows 11 25H2 x64 | Chrome immediately previous Stable | USB headset + mic |
| G50-W4 | Windows 11 25H2 x64 | Chrome immediately previous Stable | laptop mic + speakers |

**At run:** capture full OS build and Chrome patch/build, exact hardware model, acoustic route, browser STT provider/mode if observable, LiveKit/client/agent versions, Ollama/Qwen digest, Edge TTS version, network profile and code SHA. If previous Stable cannot be reproduced safely, mark **BLOCKED**; do not silently substitute Canary/Beta or skip cases.

## Latency protocol (PARTIALLY APPROVED)
- Approved high-level: minimum **200 real Chrome desktop learner turns**, report p50/p95/failures, target speech-end→first audible **p95 <= 2 seconds**.
- **PROPOSED, NOT APPROVED:** split equally (50 valid attempts planned per each W1–W4) to cover both version/device dimensions; report per-stratum and pooled distribution.
- **PENDING OWNER:** network profiles, inclusion/exclusion and exact failure/timeout censoring, minimum successful sample per stratum, repeated-measure/independence, timestamp instrumentation and allowed error rate. The 200-attempt requirement must not be falsely presented as 200 successful clean turns.
- Test report must attach metrics and failure counts; do not claim latency PASS without L3 evidence.

## Scoring oracles (PARTIALLY APPROVED)
- Approved: 6 named skills, score 0–100 per validated skill; overall is **unweighted mean of validated available skill scores**, count displayed `n/6`; missing skill `N/A` + reason.
- Approved: pronunciation score deferred pending validated acoustic method; transcript alone cannot diagnose pronunciation.
- Approved: session eligible only at natural timer expiry and with sufficient real learner speech; minimum **>=60 seconds valid learner speech**, additional skill evidence validity checks still TBD.
- Approved: same topic and rubric/version comparability; compare to first eligible baseline and immediately previous eligible comparable session; signed points and relative % to 1 decimal, denominator zero => relative percent N/A.
- **PENDING OWNER:** exact weighted subcriteria table (not the overall mean), independently labeled benchmark dataset size/sampling, score tolerance/stability and pass thresholds, precise validity semantics and n=0 UI. Do not auto-close.

## Privacy/security oracles (PARTIALLY APPROVED)
- No persistent raw learner audio in product/QA artifacts; non-content timestamps and trace IDs may serve evidence under reviewed data policy.
- Separate opt-in to save transcript/report, <=30-day max; explicit deletion request; separate opt-in for calibration data.
- **PENDING OWNER:** disclosure wording, consent UX, deletion propagation SLA, third-party Edge TTS / Chrome STT data boundary audit, lawful service use, operational logs retention and verification tooling.
- Existing dev-only unauthenticated `/livekit/token` is a production blocker.

## Independent review checklist
- [ ] Requirement-to-AC-to-scenario mapping reconciled with newest Blueprint.
- [ ] Every scenario has reproducible preconditions, steps, independent oracle, negative control and test layer.
- [ ] G50 W1–W4 matrix, OS/browser versions and hardware identities captured.
- [ ] L3 test protocol can distinguish actual learner speech, VAD/STT provenance, audible stop and echo.
- [ ] All metrics have timestamps, numerator/denominator, failures, exclusion rules and approved threshold.
- [ ] Six-skill scoring evidence, human calibration and N/A behavior independently reviewed.
- [ ] Security/privacy consent, deletion and third-party processing reviewed.
- [ ] All OPEN decisions resolved via explicit owner entry; untested outcomes remain NOT RUN.
- [ ] Separate owner signs off Gate T: `ACCEPTANCE_APPROVED`; **never by document commit**.

## Current sign-off register
| Gate | Status |
|---|---|
| Authorization to prepare Gate T draft | **APPROVED** (owner 2026-11-07) |
| Contract content/oracles/numeric thresholds | **v0.2 explicit values APPROVED; remaining OPEN/PENDING** |
| G50 product matrix scope | **APPROVED** |
| G50 complete acceptance + physical outcome | **PENDING / NOT RUN** |
| Gate T | **NOT APPROVED** |
| Gate R | **NOT APPROVED** (isolated research/prototype allowed only) |
| Gate P | **NOT APPROVED** |
| Architecture ADR | **NOT APPROVED** |
| Implementation / release | **NOT AUTHORIZED / NOT APPROVED** |

## Owner review update — 2026-11-07

**Owner response:** “Duyệt”, following the Gate T summary. This approves the **present draft's reviewed direction/baseline**, not the unresolved numerical/operational acceptance contract. Status: `REVIEWED_CONDITIONALLY / DRAFT`.

**Still OPEN and blocking formal Gate T approval:** (1) 200-turn allocation across G50 configurations; (2) network profile, failure/timeout exclusions/denominators, and latency timestamps; (3) concrete PASS/FAIL thresholds for barge-in, echo, and recovery; (4) scoring subcriteria weights/benchmark tolerances and missing-data UI; (5) timer/event/expiry ordering; (6) consent interface, deletion propagation SLA and third-party data disclosures. Resolve each through explicit owner decision before `ACCEPTANCE_APPROVED`.

**Prohibited inference:** this review does not mean any mock or physical test ran, does not verify LiveKit/Ollama/Edge TTS integration, does not approve Architecture, and does not authorize production implementation.

## Gate T v0.2 follow-up proposals (HISTORICAL SNAPSHOT — see owner-approved amendment below)

The owner-reviewed Draft v0.1 remains the baseline. See [GATE-T-OPEN-DECISIONS.PROPOSED.md](GATE-T-OPEN-DECISIONS.PROPOSED.md) for ten independently reviewable questions, network and 200-turn latency denominators, proposed barge-in/echo/recovery thresholds, timer precedence, rubric weights and privacy deletion SLA. All new quantitative suggestions are **PROPOSED ONLY**, not fixed acceptance standards. `GATE_T_PENDING` and `REAL_DEVICE_NOT_RUN` remain unchanged.

## Gate T v0.2 owner-approved acceptance parameters — authoritative amendment (2026-11-07)

**Owner command:** selected Option B, approving the explicit proposals in [Gate T Decision Pack v0.2](GATE-T-OPEN-DECISIONS.PROPOSED.md) **without closing OPEN items**. This section supersedes earlier statements in this file that listed all v0.2 values as merely proposed or pending owner. This is an approval of **specific acceptance values**, **not** acceptance-contract completion or test PASS.

| ID | OWNER-APPROVED v0.2 acceptance content | Remaining OPEN / blocker |
|---|---|---|
| T-01 | 200 physical learner-turn attempts; 50 per G50-W1/W2/W3/W4; retain failures in attempted denominator | exact device/Chrome builds and run evidence |
| T-02 | Two network categories: local baseline + constrained network, represented across physical matrix | concrete emulated RTT/jitter/loss/bandwidth and profiles |
| T-03 | Device speech-end to first audible AI output p95 target <=2s; separate successful latency samples and all failed/timeout counts | max failure rate, treatment of censored latencies, timestamp calibration |
| T-04 | Scripted intentional barge-in acceptance >=95% success; audible agent-stop p95 <=500ms | onset/offset instrumentation and scripted cohort details |
| T-05 | Echo-negative-control >=95% no false learner turns, intentional interruptions >=95% accepted | trial conditions, denominators and environment |
| T-06 | 100% deterministic scripted runs without old-session resurrection or duplicate response on confirmed disconnect | exact debounce and disconnect confirmation timing |
| T-07 | Precedence: manual end > confirmed disconnect > expiry boundary > start new turn | event-race/active retry handoff edge-case oracles |
| T-08 | Five text/evidence-capable skill subcriteria weight vectors: Fluency 40/35/25; Clarity 50/30/20; Grammar 45/35/20; Vocabulary 45/30/25; Natural Expression 40/35/25. Pronunciation N/A without acoustic evidence; overall unweighted average of available validated skills, n/6; n=0 => N/A. Dual blind experts stratified A1–B2/topic with disagreement adjudication | rubric validity algorithm, benchmark dataset volume, score stability/tolerance |
| T-09 | Save transcript/report and separate calibration consent both OFF by default; app-controlled stores/caches delete text/report within 7 calendar days after authenticated request; <=30 days retained opt-in; never retain raw audio | exact UX/disclosure, backup deletion propagation, provider terms/data handling |
| T-10 | Formal freeze needs explicit sign-off of remaining blockers, complete traceability, independent QA review | sign-off not issued and evidence missing |

**Contract status:** `GATE_T_VALUES_PARTIALLY_APPROVED__GATE_T_PENDING_BLOCKERS`. Do not mark `GATE_T_APPROVED`, `GATE_T_PASS` or begin production Executor. Real-device tests `NOT_RUN`. Previous v0.1 review notes and the v0.2 original proposal wording remain historical snapshots; the owner decision log + this amendment govern approved values.
