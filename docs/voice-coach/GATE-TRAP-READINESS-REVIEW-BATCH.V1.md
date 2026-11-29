# Gate T / R / Architecture / P — consolidated readiness review batch v1

**Created:** 2026-11-08  
**Owner approval:** Option A — coordinated closure work and external isolated ML-01..ML-06 execution authorized.  
**State:** `BATCH_WORK_AUTHORIZED__GATE_T_PENDING__GATE_R_PENDING__ARCHITECTURE_DRAFT__GATE_P_PENDING__GATE_E_NOT_AUTHORIZED`.  
**Scope boundary:** Review workstream authors/reconciles specs and independently reviews external evidence. No production code in this workstream. No minilab results or independent QA findings are fabricated by creating this batch.

## 1. Freeze candidates by gate — not approval statements

| Gate | Authoritative candidate artifact | Required independent input | Readiness record to generate | Current disposition |
|---|---|---|---|---|
| T | [Acceptance v2](ACCEPTANCE-V2.REVIEW.md), [Q-01…Q-08](GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), owner GT-01..07 B decisions | QA methodology, current Blueprint traceability, security/privacy and scoring expert review | signed AC revision, methods/oracles + denominator decisions, list of deferred nonblocking items | **BLOCKED: OPEN Q-01..Q-08 and no separate owner sign-off** |
| R | [minilab handoff](minilabs/EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md), [historic reuse](GATE-R-EXISTING-MINILAB-EVIDENCE.md), ML-01..06 specs | isolated runner's exact SHA, tests, timestamps, observed integration/terms evidence | independent technical review per minilab, compatibility/limitations ledger | **BLOCKED: no new run evidence** |
| Architecture | [Architecture v2](ARCHITECTURE-V2.REVIEW.md), [state/flows](FLOWS-STATE-V2.REVIEW.md), STT pluggable ADR | ML-01 ACK, ML-02 TTS decode/cancel, ML-03 real echo/barge-in risks, ML-06 auth/timer and vendor terms research | complete ADR with open choices resolved and documented risk acceptance, separate owner approval | **BLOCKED: outstanding decisions** |
| P | [Implementation DAG v2](IMPLEMENTATION-DAG-V2.REVIEW.md), E-00..E-10 | external executor assignment, commands, environment baseline SHA, checks, rollback, exact AC links | executable ticket packet and owner `GATE_P_APPROVED` | **BLOCKED: dispatch metadata + T/R/ADR prerequisites** |

**Gates do not pass by simultaneous review.** Evidence from an isolated minilab may support one or more gates if scope and provenance match; still require gate-specific independent reviewers and explicit owner sign-offs.

## 2. Single review batch order

1. **Intake:** freeze six spec blob SHAs, assign external runner, collect lab topology / vendor permissions, confirm isolation and safety stops.
2. **ML-01/02** research first: authoritative turn ACK/barges and Edge streaming decode/cancel with correct failure paths; then ML-03/04; ML-05/06 after dependency checks.
3. **T:** independent QA reconciles selected Option B metrics and Q-01…Q-08, especially browser STT remote-path shaping, audited fail denominator, physical observer and scoring validity.
4. **R:** reviewer grades experimental evidence without inflating synthetic or historic reports to L3/L4, records SDK/terms compatibility.
5. **Architecture:** update final ADR with **observed** compatible design, contract ownership, drift/rollback and remaining explicitly justified risks.
6. **P:** produce per-ticket runnable external implementation contract with baseline SHA, owners, RED/GREEN, tests and rollback; mark blocked tickets appropriately.
7. **Go/No-Go:** generate a single owner packet with **T/R/Architecture/P readiness individually PASS/BLOCKED and evidence references**, then request separate Gate E decision. This batch does **not** automatically authorize Gate E.
8. **After Gate E only:** external team implements product code; this workstream reviews PR/evidence; later independent Gate V L3 (G50 200 attempts) / L4 / security/privacy and release sign-off remain separate.

## 3. Known immutable product requirements

- Coaching-first, adaptive post-turn corrections and learner-controlled retry; topic/level controlled by learner; English-first explanations with Vietnamese upon request.
- 5/10/15-minute timer; first genuinely audible tutor audio anchors start, pause freezes conversation/timer, manual end and confirmed disconnect no report; normal expiry visual-only summary with bounded last turn.
- Chrome Web Speech browser-first STT with provider interface, one final authority. LiveKit media. Fixed Ollama Qwen2.5 0.5B and Edge TTS on ~4GiB constrained server; no unauthorized fallback.
- Owner GT-01..07 B metrics and consent policy preserved; no raw learner audio persistence, independent opt-ins OFF, 30d opted-in text retention, app-controlled delete within 7 calendar days; external provider disclosure and backup SLA still OPEN.
- Gate 50 Windows 11 25H2 x64, newest and previous Chrome Stable, headset or built-in mic/speakers, 50 attempts per row, 25+25 baseline/constrained.
- Non-reporting of unverified pronunciation, no fake L3 test using `lk.chat` or prerecorded mic.

## 4. Explicit open-decision register for owner/QA (not auto-chosen)

| ID | Open matter | Responsible reviewer | Cannot assume |
|---|---|---|---|
| X-01 | pinned LiveKit `lk.chat` text handlers and pre-response TurnAck/idempotency | architect + external ML-01 | `sendText`=app ACK |
| X-02 | Edge TTS stream frame format, decoder, cancel, external service terms | architect + security + ML-02 | MP3 is raw PCM / vendor permitted |
| X-03 | browser recognizer retry budgets and real echo vs barge-in feasibility | audio QA + ML-03 | dropping every tutor-overlap final meets barge-in |
| X-04 | minimum headroom, max concurrency, queue caps on actual 4GiB host | perf QA + ML-04 | 4 concurrent sessions supportable |
| X-05 | network shape path, RTT added/total, jitter distribution, percentile estimator, observer error | network/perf QA + ML-05 | configured profile equals actual STT path |
| X-06 | scoped token auth, reconnect exactly at 5s boundary, first-audible attestation, pause active audio | security + backend reviewer + ML-06 | unauthenticated dev endpoint production-safe |
| X-07 | expert scoring validity, dual raters, evidence for fluency and pronunciation N/A | education QA + Q-06 | transcript supports audio fluency measures |
| X-08 | storage/cache/backup deletion, service terms/consent wording and log retention | privacy/legal QA + Q-07 | browser/Edge vendor erase guarantees |
| X-09 | external owner Blueprint traceability, exact E-ticket run/rollback, reviewer assignment | independent QA + P owner | six spec docs alone freeze contract |

## 5. Go/No-Go review checklist (must stay unchecked until evidence exists)

- [ ] Gate T: QA-signed test methods, complete AC/scenario traceability, owner explicit Gate T approval.
- [ ] Gate R: independently reviewed minilab compatibility and terms evidence; failures and constraints reconciled.
- [ ] Architecture: v2 ADR finalized with agreed turn and audio/session/security contracts, owner explicitly approved.
- [ ] Gate P: executable scoped E-00..E-10 ticket pack, frozen baseline, independent reviewers and rollback, owner explicitly approved.
- [ ] External team identity and safe production environment confirmed.
- [ ] **Separate** owner Gate E Go/No-Go decision recorded; otherwise E stays NOT AUTHORIZED.

**This document is a readiness work plan and checklist, not an implementation authorization or claim of tested acceptance.**

## Owner-approved functional v2.1 baseline and Gate E packet dependency

As of 2026-11-08, the owner **approved** [canonical Full Functional Spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md) and [79 BDD acceptance definitions](FEATURE-ACCEPTANCE-CASES-V2.1.md). This completes **product-content baseline approval only**. All 79 scenarios remain **NOT RUN** and independent QA methods/technical compatibility remain OPEN.

The [Gate E Readiness Pack v1](GATE-E-READINESS-PACK.V1.md) consolidates one-batch T/R/Architecture/P sign-offs, evidence, responsibilities and an **explicit pre-E vs post-E split**. Current readiness is **NO-GO**; the owner retains a separate Gate E Go/No-Go after proof. Do not require the 200 real G50 turns or full post-implementation Gate V as a circular **pre-E** prerequisite.

## 2026-11-09 — Approved T/R closure continuation (not gate PASS)

Owner explicitly approved continuing the Gate T/R research+protocol/evidence workplan. [Current Gate T/R Sign-off Pack v1](GATE-TR-FINAL-SIGNOFF-PACK.V1.REVIEW.md) is the consolidated, reviewer-fillable T-01..08/R-01..08 matrix with independent evidence and blocker register. This is an **authorization of work**, not sign-off of results; `GATE_T_PENDING`, `GATE_R_PENDING`, Architecture/P PENDING and **Gate E NOT AUTHORIZED**. A final owner sign-off request is appropriate only after independent review is completed, without inventing missing vendor/legal, hardware or QA evidence.
