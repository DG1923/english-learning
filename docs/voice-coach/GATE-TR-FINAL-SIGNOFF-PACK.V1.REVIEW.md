# Gate T + Gate R — Final Sign-off Pack v1 (evidence-intake edition)

> **Status:** `SIGNOFF_PACK_PREPARED__EVIDENCE_AND_INDEPENDENT_REVIEW_PENDING`  
> **Date:** 2026-11-09 | **Branch:** `feature/livekit-web-integration`  
> **Current adjudication:** **NOT READY FOR OWNER'S FINAL T/R SIGN-OFF**. Gate T = `PENDING`; Gate R = `PENDING`; Architecture = `PENDING`; Gate P = `PENDING`; **Gate E = `NOT AUTHORIZED`**.  
> **Owner authorization 2026-11-09:** proceed with T/R closure planning and external **isolated** minilab experiments, protocol completion, evidence intake and independent review. Do **not** mark Gate T/R PASS from this authorization or invent evidence. Owner will receive a completed **final owner decision edition** only *after* independent review of actual submitted evidence.
>
> **Normative inputs:** [Approved canonical Full Functional Spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md), [79 owner-approved acceptance scenario definitions](FEATURE-ACCEPTANCE-CASES-V2.1.md), [Decision Log](../documents/DECISIONS.md), [Gate T v2 contract](ACCEPTANCE-V2.REVIEW.md), [GT Q01–Q08 verification protocol](GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), [Gate R existing evidence](GATE-R-EXISTING-MINILAB-EVIDENCE.md), [Gate E Readiness Pack](GATE-E-READINESS-PACK.V1.md).

## 0. What the owner will approve, and what approval does NOT mean

- **Gate T:** Freeze *test contract and independent QA procedures* — precise feature oracles, measurements, denominators, scenario mapping, methods, repeatable negative controls and evidence requirements. It is **NOT** a declaration that all 79 functional cases, 200 physical conversation attempts or 160 barge-in/echo trials are already PASS. Those production/device verdicts come after implementation at Gate V.
- **Gate R:** Accept *feasibility and compatibility conclusions* for the selected stack on scoped, reproducible, independently reviewed **pre-production** experiments, or record explicit safe risk mitigation/critical NO-GO. It is **NOT** production implementation, product feature PASS or a TTS provider reselection.
- **Only later:** Architecture ADR owner sign-off, executable Gate P tickets, and separate explicit owner **Gate E Go/No-Go** before any production code. No auto-conversion of T/R approval into E.
- Previously selected product stack and behavior remain fixed: Chrome Web Speech as unique STT final authority with replaceable interface; LiveKit media; fixed Ollama Qwen2.5 0.5B; Edge TTS online production direction (vendor terms/privacy required); Pocket18 Alba **research audition only**. **Do not ask for model/voice/architecture selection again.**
- Owner reports an earlier full STT→LLM→TTS smoke run. Reuse that fact as an owner-reported baseline, **not** independently verified L3 gate evidence; it is **not** a mandate to rerun generic baseline connectivity.

## 1. Single evidence grading standard — no bypass

| Label | When allowed | Not enough |
|---|---|---|
| `OWNER_APPROVED_POLICY` | Owner has explicitly selected rule/threshold or approved 79 designs | Implementation passed or QA methodology automatically signed |
| `L1_REPORTED` | External report states deterministic test completed | Unprovided harness/logs counted as independently verified |
| `L1_VERIFIED` | Reviewer examined versioned test source, assertions, red/green logs, exit codes and SHA (and reproduced if required) | Test that asserts its own canned expected branch or uninvoked helpers |
| `L2_VERIFIED` | Pin/versioned actual interface with negative controls; clear mock boundaries | SDK documentation alone; send/HTTP 200 without app-level TurnAccepted |
| `L3_PHYSICAL_VERIFIED` | Consent-bearing real browser mic/audio output and qualified first-/last-audible observer, calibrated clocks, full trial ledger | ffplay exit 0; queued PCM; TTS chunk; fabricated speech_end |
| `L4_PEDAGOGY_VERIFIED` | Independent blinded experts, adjudication and validated rubric/dataset | LLM self-score, ASR string hit or transcript-only pronunciation claim |
| `S_LEGAL_SECURITY_VERIFIED` | Primary provider terms/clear lawful path; privacy data map; authenticated negative authorization/deletion audit | PyPI license alone; undocumented browser/provider storage assumptions |
| `BLOCKED` / `NOT_RUN` | Evidence/permission/physical rig unavailable or a required test not actually done | Replacing absent measurements with assumed PASS |

All research outcome rows require `run_id`, `research_base_sha`, `research_head_sha`, `spec_blob_sha`, test/test-file identifiers, exact commands+exits, raw/redacted evidence checksums, SDK/model versions, topology, worker/reviewer identity, date, explicit adverse/missing cases and limitation flags. No persisted raw learner audio, nonconsented transcript, secrets or external provider calls without reviewed authorization.

## 2. Gate T — protocol freeze checklist (GT-01…GT-07 and Q-08)

| Row | Already owner-selected contract | Required **pre-E** independent QA closure deliverable | Current adjudication |
|---|---|---|---|
| **T-01 / GT-01** | G50-W1..W4 Chrome+Win11 25H2 x64, 25 local baseline +25 constrained attempts each; constrained target 150ms RTT /30ms jitter/1% loss/1Mbps up/3Mbps down | QA-approved network path topology (includes browser remote STT service), whether RTT target is total or added, jitter/loss distribution, tolerances/calibration, exact Chrome versions/USB headset vs laptop speakers; eventual cohort manifest | `METHOD_OPEN` |
| **T-02 / GT-02** | 200 genuine attempted turns; ≥45/50 audible success each row; unsuccessful ≤5% pooled/≤10% each; successful speech-end→actual first audible p95≤2s; 10s timeout is classification limit | physical onset/first-audible clock synchronization protocol, observer independence, attempts/failure/censoring ledger, percentile estimator/invalid trace handling, per-stratum/pooled report schema | `METHOD_OPEN` |
| **T-03 / GT-03** | 40 intentional +40 echo/noise controls per headset/speaker route =160 specialist trials; ≥95% success both classes and physical old-audio stop p95≤500ms | scripts/labels, double-talk/backchannel/noise levels, per-configuration cohort allocations, independent acoustic observer/validity, controlled true-vs-echo negative cases | `METHOD_OPEN` |
| **T-04 / GT-04** | reconnect grace 5s; confirmed disconnect terminal and no report; ≥30 proposed deterministic cases, no session resurrection | confirm-loss authoritative signal, client/LiveKit/server distinction, 5s tie event precedence, testable grace vs terminal traces and fault injection method | `METHOD_OPEN` |
| **T-05 / GT-05** | server timer first actual audible tutor speech, pause timer+dialogue, precedence manual end > confirmed disconnect > expiry > new turn, bounded active-turn finish | first-audible handshake/trust, drift & origin, pause audio/LLM queues, expiry during learner/retry/agent speech, tie-breaking truth table and idempotent reducer tests | `METHOD_OPEN` |
| **T-06 / GT-06** | ≥60s valid learner speech eligibility; six skills; 5 approved weighted subcriterion triples; pronunciation N/A until calibrated; overall valid-skill arithmetic mean n/6; 40 pilot+160 blinded expert benchmark, 2 raters; MAE≤10 and ≥90% within ±15 for valid skill cases | educational reviewer-approved named subcriteria, evidence-validity rules (fluency timing not fabricated from transcript), n=0 UI interpretation, expert study protocol+independence/agreement/adjudication, calibration methods; real L4 benchmark later | `METHOD_OPEN` |
| **T-07 / GT-07** | JIT disclosure browser STT audio online possible and Edge online tutor text; 2 independent OFF opt-ins; no raw audio; opted-in text/report max30d; app store/cache delete ≤7 calendar days | approved notice and vendor data-flow inventory, authenticated opt-in/delete tests, backup tombstone/restore suppression plan, **backup propagation SLA** and third-party terms; legal/privacy sign-off | `METHOD_AND_LEGAL_OPEN` |
| **T-08 / Q-08** | Canonical approved 79 designs, legacy AC-01..23, SC-01..18 and BDD requirements | QA-signed machine-readable `requirements→FC→AC→SC→L1/L2/L3/L4/S→tickets` map, no orphan/duplicate exceptions, coherent real-vs-synthetic evidence rule and independent reviewers | `QA_SIGNOFF_OPEN` |

**Gate T exit:** QA signs all eight rows at the **method/contract level**; separate owner `GATE_T_APPROVED` on that signed exact spec/protocol SHA. Existing selected numbers need **not** be asked again; if actual feasibility forces a product-policy change, create a narrowly scoped owner decision request. **Before that: `GATE_T_PENDING`.**

## 3. Gate R — scoped compatibility and feasibility sign-off

| Row | Research question and artifact | Required scoped experiment/evidence to sign | Present evidence (as reviewed) | State |
|---|---|---|---|---|
| **R-01 / ML-01** | Browser final→LiveKit authenticated app ACK/dedup/barge-in | official pinned SDK event/hooks + actual runnable handler and negative forged/replayed/stale finals; no second STT authority; real media only when permitted | ML-01 spec/handoff exists, no accepted execution artifact in this review | `PENDING_EVIDENCE` |
| **R-02 / ML-02** | Online Edge encoded stream → stateful decode/PCM→LiveKit, cancel, typed failures | provider permission/terms & JIT privacy sign-off **before live Edge calls**; pinned SDK runtime traces and real MP3→PCM decoder; queue epoch stale cancellation; no silent `b""` | external R1/R2 text: 4 L1 PASS +2 synthetic-only +3 vendor blocked +3 NOT_RUN, harness/logs not independently available; old vacuous cap oracle corrected only by report | `BLOCKED_TERMS_AND_ARTIFACTS` |
| **R-03 / ML-03** | Chrome recognition `onend/onerror`, overlap/echo, lifecycle and resilience | real Chrome lifecycle, negative echo/backchannel and microphone permission, bounded recoveries; separate successful/failed cases, spec-based metadata | spec available; no accepted full lab artifact in this review | `PENDING_EVIDENCE` |
| **R-04 / ML-04** | Full stack constrained ~4GiB RAM CPU/co-location | profile actual constrained host/container with all resident processes, RSS/PSS/swap/CPU, queue/admission, safe abort, explicit topology | ML-07 16GiB native host and isolated Pocket TTS audition **do not** prove 4GiB | `NOT_VERIFIED_4GIB` |
| **R-05 / ML-05** | Latency instrumentation and network emulator feasibility | scoped calibration traces, browser STT service route coverage, error/censoring method; distinguish L2/limited L3 from future G50 full cohort | research method protocol only in this review | `PENDING_EVIDENCE` |
| **R-06 / ML-06** | Session auth/room/timer/reconnect races | scoped auth & race fault-injection including bad token/room, 5s and expiry collision, first-audible origin; reproducible negative tests | dev-only unauthenticated token route observed in prior repo audit; no production remediation approved yet | `PENDING_EVIDENCE` |
| **R-07 / reused evidence** | Reuse already tested baseline without restarting model-selection research | reconcile fixed Qwen runtime minilab + owner-reported full pipeline with exact proven scope; keep Pocket18 Alba research-only | legacy Qwen minilab; ML-07 partial browser final→Ollama report; Pocket18 Alba standalone and owner full pipeline statement each have distinct scopes | `REUSED_SCOPED_ONLY` |
| **R-08 / cross-cutting** | Version/API compatibility, provider/privacy/safe rollback | version manifest + provenance, independent reviewer verdict per R-01..06 and clear chosen runtime path; no undocumented service fallback | not complete | `PENDING_INDEPENDENT_REVIEW` |

**Gate R exit:** independently reviewed research SHA/logs and vendor/privacy evidence address **critical pre-E feasibility risks**. Unresolved safety/provider incompatibility => `BLOCKED` and **NO-GO**. Any residual *noncritical* risk requires explicit owner+QA acceptance with impact, workaround and assigned E-ticket. A basic full pipeline smoke (already owner-reported) alone cannot satisfy these feature-specific risks. Do not require complete post-implementation Gate V L3/L4 to sign *feasibility*.

## 4. Submission package required from external lab/QA

Create/submit exactly one immutable evidence index per lab and a consolidated register. Suggested repository location: `docs/voice-coach/minilabs/evidence/GATE-TR-<run_id>-INDEX.md`; individual harness/logs remain **isolated research only** and never get silently merged to the production branch. If evidence artifacts contain private or proprietary content, provide safe redacted hashes/reviewer-accessible references rather than dumping secrets.

```yaml
schema: gate-tr-evidence-v1
run_id: GT-R-YYYYMMDD-###
experiment_id: ML-01  # or ML-02, ...
research_branch: research/...
base_sha: "<exact SHA>"
head_sha: "<exact code SHA>"
spec_sha: "<immutable spec hash>"
environment:
  os: "<actual>"
  chrome_version: "<actual or N/A>"
  device_audio_route: "<USB headset/speaker etc or N/A>"
  ram_limit_mib: null
  network_route: "<actual, not assumed>"
  models_and_sdk_versions: {}
provider_terms:
  status: VERIFIED | BLOCKED | NOT_APPLICABLE
  reviewer_ref: null
tests:
  - case_id: MLxx-yy
    test_command: "<literal invocation>"
    exit_code: null
    disposition: PASS_L1 | PASS_L2 | PASS_L3 | FAIL | BLOCKED | NOT_RUN
    artifact_sha256: []
    negative_oracle: "<what would fail first>"
    scope_limit: "<synthetic/physical/terms etc>"
review:
  independent_reviewer: null
  review_date: null
  verdict: PENDING
  unresolved: []
```

**Evidence adjudication flow:** external runner submits SHA and manifest → independent reviewer validates scope, fixtures/negative oracles, commands, clock/resource/vendor claims → reviewer signs each row PASS/FAIL/BLOCKED/WAIVER_REQUESTED with risks → pack updated with links/immutable hashes → owner sees a **final Gate T/R approval request** only if all critical rows close. Do not write `owner_approved: true` before explicit reply.

## 5. Current blocker and owner-decision register

| ID | Blocking condition | Responsible role (assign, don't invent names) | Next action | Gate |
|---|---|---|---|---|
| TR-01 | App-level LiveKit TurnAck pinned SDK evidence unavailable | external ML-01 runner + architect reviewer | scoped SDK test, spoof/replay negative fixtures and SHA | R |
| TR-02 | Edge live provider rights/privacy not cleared; real codec+cancel not proved | legal/privacy reviewer + ML-02 runner | primary service terms assessment; safe offline fixture in meantime | R / T-07 |
| TR-03 | Physical/controlled STT overlap echo feasibility uncertain | external browser runner + acoustic QA | scoped device test + positive/negative oracle; later 160 cohort at V | R / T-03 |
| TR-04 | ~4GiB concurrent resource budget unknown | ML-04 resource runner + perf reviewer | actual constrained co-location safe stop measurements | R |
| TR-05 | Network and first-audible methods not independently frozen | QA + ML-05 runner | draft/calibrate clocks, network path and full attempt ledger | T-01/02 |
| TR-06 | Session timer/5s reconnection/expiry and identity race methods open | backend architect + QA + ML-06 runner | event precedence truth table, deterministic negative fixtures | T-04/05 / R |
| TR-07 | Score validity, expert protocol and N/A / fluency rules uncalibrated | pedagogy lead + independent QA | sign rubric/protocol; leave future dataset execution to Gate V | T-06 |
| TR-08 | Privacy/backup retention + dev JWT unauthorized route | legal/security architect + QA | terms, deletion-backup SLA, secure design/threat model; production fix after E | T-07 / R |
| TR-09 | AC/FC/SC/ticket matrix and reviewer assignments not signed | independent QA + product architect | Q-08 complete traceability and final review signatures | T-08 / Gate P handoff |

No new owner choices are presumed; user specifically approved **continuing research and method completion**, not sign-off. All reviewer identities and timestamps are **unassigned/unverified**, not fabricated.

## 6. Independent review board and sign-off form (UNSIGNED)

| Gate / discipline | Reviewer role | Artifact SHA / evidence IDs | Recorded decision | Owner action |
|---|---|---|---|---|
| Gate T — independent test/measurement QA | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |
| Gate T — pedagogy/scoring QA | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |
| Gate T — security/privacy & provider | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |
| Gate R — LiveKit/STT/turn | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |
| Gate R — Edge TTS/decoder/terms | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |
| Gate R — perf/4GiB/network | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |
| Cross-gate architect | **TO_ASSIGN** | **OPEN** | **PENDING** | **NOT REQUESTED** |

**Only after every critical blocker and independent signature:** create an immutable `GATE-TR-FINAL-SIGNOFF-PACK.V2.md` (or controlled revision of this file) containing exact SHA, per-row rationale, verified failures/waivers, suggested `T_APPROVE/R_APPROVE` or `NO_GO`, residual risks and an explicit **single owner decision** to accept/reject those *gate* conclusions. No generated proposal should ask for Gate E approval at that same moment. Continue to Architecture and Gate P afterwards.

## 7. Approved execution instruction — for external coding/research agent

```text
START GATE-TR CLOSURE — ISOLATED RESEARCH AND QA ONLY.
The owner has explicitly approved continuation of Gate T/R closure on 2026-11-09; do not ask again about existing product choices, stack or minilab research authorization.
Read the canonical Functional Spec v2.1, 79 approved acceptance scenarios, owner DECISIONS log, Gate T Q01-Q08 protocol, existing ML-01..ML-06 specs, external isolated handoff, and docs/voice-coach/GATE-TR-FINAL-SIGNOFF-PACK.V1.REVIEW.md.
Use isolated research branches/worktrees; do not edit, merge or deploy production code. WIP=1 per research stream. Reuse prior evidence when reliable. Execute targeted safe cases with fail-first negative controls; log actual commands, exits, baseline/head SHAs, topology and device/clock limitations. Never mislabel synthetic as physical or LLM/TTS response as audible.
Provider terms/legal/privacy must be reviewed before any live Edge TTS calls. Do not select a replacement model or bypass privacy guard. When a case needs unavailable permission/hardware or SDK evidence, record BLOCKED/NOT_RUN and a specific unblocker, rather than asking about frozen choices or claiming PASS.
Submit source/harness/reproducible logs/manifests and independent reviewer handoff covering GT-01..07 + Q-08 and ML-01..06. The planning/review workstream independently evaluates evidence; the owner signs final T/R only after the completed reviewed pack. Gate E remains NOT AUTHORIZED.
```

## 8. Decision status

`OWNER_APPROVED_T_R_CLOSURE_PLAN_2026-11-09`; `EXTERNAL_ISOLATED_RESEARCH_CONTINUATION_AUTHORIZED`; `OWNER_APPROVED_FUNCTIONAL_V2_1_AND_79_ACCEPTANCE_DESIGNS`; `GATE_T_PENDING`; `GATE_R_PENDING`; `ARCHITECTURE_PENDING`; `GATE_P_PENDING`; **`GATE_E_NOT_AUTHORIZED`**.

**This is a ready-to-fill owner review package. It is not a final evidence-backed T/R PASS request.**

## 9. 2026-11-09 owner acknowledgement — working handoff approved, sign-off pending

The owner replied **“approved”** after receiving the Gate T/R closure handoff, in addition to the previous explicit approval of completing T/R research/protocol work. **This approves the v1 evidence-intake pack as the external research and reviewer working handoff, not Gate T/R results.**

- External agent may use the `START GATE-TR CLOSURE` instruction in §7 to run already scoped isolated minilabs, submit manifests/logs, and seek independent reviewer input.
- No actual Gate T/R result, signed QA evidence, provider-term clearance, 4GiB validation or physical acoustic measurement was supplied in this acknowledgement; the open rows in §§2–3 remain unchanged.
- Status remains `GATE_T_PENDING`, `GATE_R_PENDING`, `ARCHITECTURE_PENDING`, `GATE_P_PENDING`, **`GATE_E_NOT_AUTHORIZED`**.
- Prepare a separate evidence-backed **v2 final decision edition** for an explicit owner gate sign-off only after reviewers sign the real evidence. Do not rewrite this approval as `GATE_T_APPROVED` or `GATE_R_PASS`.
