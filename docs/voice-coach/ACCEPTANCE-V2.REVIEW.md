# Voice Coach — Gate T Acceptance Contract v2 (OWNER REVIEW DRAFT)

**Date:** 2026-11-08
**Status:** `GATE_T_VALUES_APPROVED_PARTIALLY__BLOCKERS_OPEN`; **NOT FROZEN, NOT RUN, NOT PASSED**.
**Normative precedence:** latest owner Blueprint and append-only Decision Log > this reconciled review draft > previous v0.1/Decision Pack (retained audit trail). This file **does not invent owner approval** for unresolved details.
**Related:** [Architecture v2](ARCHITECTURE-V2.REVIEW.md), [Flow & state v2](FLOWS-STATE-V2.REVIEW.md), [Task DAG v2](IMPLEMENTATION-DAG-V2.REVIEW.md).

## 1. Acceptance gates, evidence and anti-bypass

| Layer | Valid evidence | Explicitly insufficient |
|---|---|---|
| L1 deterministic/unit | test source+SHA, asserted expected output, exit code, injected race/duplicate conditions | a voice-ready claim |
| L2 integration/browser-simulated | actual API/agent wiring or bounded fakes, contract assertions, logs; mocked scope declared | physical mic/echo proof |
| L3 physical Chrome | real human microphone and audible device playout, observer/calibrated event timestamps, exact OS/Chrome/device, real LiveKit/LLM/TTS route | prerecorded fake mic, `lk.chat` synthetic final, HTTP 200, room connected, developer-console 'playing' alone |
| L4 independent human assessment | blinded coaching examples, labeling rubric, disagreements/adjudication, rater identity, method version | automatic string hits or LLM self-rating |
| Security/privacy audit | authenticated access-control probes, storage/data inventory, consent/deletion evidence, service terms review | absence of an obvious file or mocked authorization |

All test runs record `run_id`, `code_sha`, requirement and AC, fixture/protocol revision, model digest, browser+OS full build, network profile, devices, provider versions, attempts, failures, missing timestamps and independent reviewer. Avoid persisted raw audio; use authorized text only. **Gate T approval is approval of complete contract definitions; product L3/L4 test PASS is later Gate V.**

## 2. Requirement → acceptance → test scenario matrix

| Req / AC | Scenario | Positive oracle | Negative / failure oracle | Layer | Proposed implementation tasks |
|---|---|---|---|---|---|
| AC-01/17 STT audio | SC-01 Mic and browser recognition | real authorized Chrome mic, browser recognizer interim/final, final accepted once, audible tutor | denied/unplugged mic, fake injected final, browser STT unavailable never marked ready | L2+L3 | E-01,E-02,E-03,E-09 |
| AC-02/07 interruption | SC-02 Barge-in & cancel | real learner interrupts playing tutor; old audio stops, new accepted final; target success >=95%, stop p95 <=500ms | echo/noise/backchannel never triggers false destructive turn; no stale PCM | L1+L3 | E-02,E-04,E-05,E-09 |
| AC-03/04/05 turntaking | SC-03 Pauses, echo, turn segmentation | hesitations preserved; no premature meaningful utterance cutoff | AI speaker leaks not treated as user utterance; duplicate finals ignored | L1+L3 | E-02,E-03,E-04,E-09 |
| AC-06 uncertain transcript | SC-04 STT uncertainty/failure | missing/unintelligible transcript -> clarification or explicit unavailable status | no synthetic meaning, forced grammar correction or invented phoneme fault | L1+L2+L4 | E-02,E-06 |
| AC-08 level/topic | SC-05 Learner control | user chooses A1-B2/topic; AI follows and offers level change without auto-applying | no London-only forced topic; no implicit level switch | L2+L4 | E-06 |
| AC-09/10/11 coaching | SC-06 Correction & retry | after-turn selective correction, meaning preserved, English-first explanation, optional retry/hint | no mid-sentence correction, repeated retry pressure or fabricated error | L2+L4 | E-06 |
| AC-12 pronunciation | SC-07 Evidence honesty | no numeric pronunciation without acoustic assessor; safe repeat/modeling | no transcript-only phoneme diagnosis | L1+L4 | E-07 |
| AC-13/15/18 lifecycle | SC-08 Stop/pause/expiry/disconnect | timer 5/10/15 starts on first audible AI speech; pause freezes both; normal expiry visual-only report; confirmed disconnect/early end no report; new session clean | old room resurrection, duplicate session, stale 409, unauthorized replay | L1+L2+L3 | E-01,E-04,E-08,E-09 |
| AC-14 fixed runtime | SC-09 Fixed LLM | configured Ollama fixed Qwen2.5 0.5B acknowledged, unsupported model rejected | no fallback to llama.cpp/LFM or legacy client model switch | L1+L2 | E-05 |
| AC-16 security | SC-10 Auth boundary | token for authenticated owner and scoped room only; expired/cross-user tokens rejected | forged `user_id`, arbitrary room access, unauthorized session delete denied | L2+security audit | E-01,E-08 |
| AC-19 accessibility | SC-11 Accessible controls | keyboard/screen-reader use for start/mute/pause/end and transcript; errors announced | controls not inert or hidden from assistive technology | L2+manual | E-02,E-08,E-09 |
| AC-20 privacy | SC-12 Consent/retention/deletion | two independent OFF opt-ins; opt-in text/report <=30 days; delete app stores/caches within 7 calendar days | raw audio never persisted; revoked consent respected; third-party disclosure required | L2+security audit | E-08 |
| AC-21 normal expiry | SC-13 Expiry boundaries | finish safe current turn, no new question or retry, visual-only review; insufficient speech -> N/A | expiry during learner/AI speech or retry never starts a new coaching cycle | L1+L2+L3 | E-04,E-07,E-09 |
| AC-22 scoring/progress | SC-14 Six-skill score | validated available 0–100; simple mean `n/6`; `n=0` N/A; >=60s valid learner speech; compare only eligible first and previous comparable sessions | no unsupported scores; no incorrect cross-topic/rubric comparison or zero-reference percentage | L1+L4 | E-07 |
| AC-23 language | SC-15 Explanation language | English-default, Vietnamese only on explicit request, corrected English remains English | no language switch merely because learner used Vietnamese once | L2+L4 | E-06 |
| Cross-cutting resilience/perf | SC-16 Latency and capacity | 200 genuine attempts 50 per G50; speech-end→first audible pooled p95 <=2s; report p50/p95/failure distribution | no fake audio, simulated mic, dropped failures, unbounded queues or hidden timeout | L2+L3 | E-04,E-05,E-09 |
| Cross-cutting STT plugability | SC-17 Provider contract | BrowserSttProvider and future stub implement common event schema; no dual final authority | stale epoch, duplicate final, stop→restart race; no future server STT secretly activated | L1+L2 | E-02,E-03 |
| Cross-cutting Edge TTS | SC-18 Audio streaming | Edge produced valid, decoded playable audio, per-epoch cancel, errors surfaced | buffered whole-response disguised as streaming; compressed bytes treated as PCM; silent empty-byte success | L1+L2+L3 | E-05,E-09 |

**Traceability:** all legacy AC-01…23 appear above; SC-16…18 extend cross-cutting controls. Each mapped scenario must get executable preconditions, fixtures, assertion/observer and report IDs before final Gate T sign-off. QA catalog legacy case IDs are reference-only until independently reconciled; this table is a *coverage draft*, not a fully frozen catalog.

## 3. Physical G50 matrix and performance protocol

| Config | OS | Chrome version | Audio I/O | Attempts |
|---|---|---|---|---:|
| G50-W1 | Windows 11 25H2 x64 | newest Stable | USB headset/mic | 50 |
| G50-W2 | Windows 11 25H2 x64 | newest Stable | laptop mic+speakers | 50 |
| G50-W3 | Windows 11 25H2 x64 | immediately preceding Stable | USB headset/mic | 50 |
| G50-W4 | Windows 11 25H2 x64 | immediately preceding Stable | laptop mic+speakers | 50 |

**Owner-approved:** 200 **attempts** (not 200 guaranteed successful), count all failures in attempted denominator, two profile categories (local baseline and constrained), target pooled p95 <=2s from learner speech-end to **actual first audible**; scripted intentional barge-in >=95% success and old-audio stop p95 <=500ms; false-echo/noise turns prevented >=95%; 100% no old-session resurrection/duplicate in deterministic disconnect cases.

**Latency computation rule (partially approved):** report p50/p95 over measurable successful turns and failure/timeout/missing-timestamp percentages separately, both per stratum and pooled. Do NOT silently count timeout as zero or exclude it from overall attempts. A favorable p95 from 5 successful turns among 50 attempts **cannot** pass without approved failure-ceiling and minimum successful sample. Do not claim full PASS until policy is signed.

**OPEN GT-01…GT-04:** exact network RTT/jitter/loss/bandwidth; allowed failed-turn rate and censoring composite; event timestamp instrumentation and calibrated first-audible measurement; acoustic environment/trial denominators; disconnect debounce/SLA. Trial allocations across the two network profiles per 50 attempts are also OPEN.

## 4. Session and coaching oracle notes

- Owner precedence: `manual end > confirmed disconnect > expiry > new turn`. No report after manual end or disconnect.
- Countdown is anchored to actual tutor speech beginning once ready, not just room connection. **OPEN:** source of that first-audible signal, browser-server time sync, expiry while active retry, audio cancellation when paused, and simultaneous-event tie-breakers.
- Learner selects 5/10/15 minutes, topic and A1/A2/B1/B2; AI may suggest level but must not switch automatically.
- English-first explanation, Vietnamese when explicitly requested. Corrections are selective and after-turn, not an immediate interruption of learner speech.
- Valid score subcriteria baseline approved: Fluency 40/35/25; Clarity 50/30/20; Grammar 45/35/20; Vocabulary 45/30/25; Natural expression 40/35/25. Pronunciation N/A until acoustic validation. Overall **UNWEIGHTED** mean of valid scores; n=0 N/A.
- **OPEN GT-05/GT-06:** rubric evidence-validity definitions, blinded dual expert benchmark size/tolerance, timer race exact oracles; learner valid-speaking-time computation and language evaluation.

## 5. Security and privacy gates

- Token endpoint must authenticate user and authorize session+room, enforce scoped token TTL, no arbitrary supplied identity or room, and reject cross-session requests.
- No persisted raw learner audio in production or QA; Browser STT may use external browser-hosted speech processing; Edge TTS sends text to an external service. Provider terms, disclosure wording, lawful use and failures to be independently audited.
- Transcript/report storage only on separate opt-in OFF by default; calibration separate opt-in also OFF. Max 30-day retention, authenticated deletion request in app-controlled stores/caches within seven calendar days.
- **OPEN GT-07:** backup propagation semantics, signed third-party notice/consent UX, audit-log retention, provider service/terms verification. No claim of external vendor deletion guarantee.

## 6. Formal Gate T review / release of Executor

- [ ] Blueprint requirements reconciled against owner Decision Log; all AC-01…23 mapped and reviewed.
- [ ] Scenario steps and independent positive/negative oracles reviewed; mock vs real boundary enforced.
- [ ] GT-01 network profiles and GT-02 failed-turn/timeout denominators signed.
- [ ] GT-03 interruption/echo independent measurement, GT-04 disconnect timing signed.
- [ ] GT-05 timer races, GT-06 scoring calibration plan/tolerances, GT-07 privacy details signed.
- [ ] Browser-stt / LiveKit text-input ACK and state contracts reviewed.
- [ ] Explicit owner `GATE_T_APPROVED` and independent test reviewer sign-off recorded. **Not present.**
- [ ] Related Gate R/P and final Architecture approvals; separate implementation authorization. **Not present.**

**Status remains `PENDING_BLOCKERS`. L3/L4 and 200-turn physical tests `NOT_RUN`; implementing future work cannot retroactively approve criteria.**
