# Voice Coach — Implementation Readiness & Task DAG v2 (REVIEW DRAFT)

**Status:** `PLANNER_DRAFT / ALL PRODUCTION TICKETS BLOCKED`. WIP=1. No production code, merge, deployment or release authorized by creating this plan.
**References:** [Architecture v2](ARCHITECTURE-V2.REVIEW.md), [flows/state](FLOWS-STATE-V2.REVIEW.md), [Acceptance v2](ACCEPTANCE-V2.REVIEW.md).
**Target branch:** `feature/livekit-web-integration`. **Do not blindly apply this plan to another SHA.** Capture fresh baseline and verify actual paths/tests before executor dispatch.

## 1. Gate dependency and explicit authorization

```mermaid
flowchart TD
    B[Owner Blueprint + Decision Log] --> T[Gate T contract review + blockers closed]
    B --> R[Gate R reuse evidence + isolated compatibility findings]
    B --> A[Architecture diagrams and ADR owner review]
    T --> P[Gate P ticket DAG review]
    R --> A
    A --> P
    P --> E{Explicit Gate E owner authorization?}
    T --> E
    R --> E
    A --> E
    E -->|Yes and all prerequisites approved| V[One production task at a time: RED → GREEN → verify]
    E -->|No| H[STOP: documentation only]
    V --> Q[Gate V real device and expert validation]
    Q --> L{Separate release sign-off?}
    L -->|No| H
```

Current reality: Gate T is pending blockers, Gate R has a reusable Ollama minilab but compatibility gaps, Architecture v2 and Gate P are new drafts. **No ticket marked READY**.

## 2. Delivery slices and dependency table

| Ticket | Slice | Prerequisites | Scope/owned surface (proposed) | AC/Scenario | RED evidence → GREEN criterion | Rollback |
|---|---|---|---|---|---|---|
| E-00 | Baseline + safeguards | Owner Gate E authorization & all approvals | Record SHA, installed versions, actual commands, current behavior; no functionality changes | all | baseline tests recorded and defects triaged, no invented pass | reset only owned changes |
| E-01 | Auth/session foundation | E-00 | FastAPI `livekit_router.py` + auth/session services; enforce room/user identity and session ownership | AC-13/16/20, SC-08/10/12 | RED unauthorized token/room accepted; GREEN cross-user/arbitrary room denied & new-session works | feature flag/previous verified auth deployment only; never restore insecure dev endpoint in production |
| E-02 | STT provider port | E-00,E-01 | `webSpeech.ts` → typed `BrowserSttProvider` + `SttCoordinator`; status/error/epoch, no hidden switch | AC-01/05/06, SC-01/04/17 | RED stale final/duplicate/stop-restart tests; GREEN one canonical final and truthful unavailable state | revert new provider feature behind flag; degraded label |
| E-03 | LiveKit final/ACK | E-02,E-01 | `VoicePage.tsx`, LK text gateway, canonical server ACK, one transcript authority | AC-01/02/07, SC-01/02/03/17 | RED duplicated `lk.chat` finals or false accepted sends; GREEN idempotent accepted turn + provenance; official SDK handling verified | rollback to explicitly degraded text-only; no fake full duplex |
| E-04 | Turn/session control | E-03,E-01 | coordinator event reducer, timer/pause/expiry/disconnect, response epochs; keep business state outside raw SDK callbacks | AC-02/03/07/13/21, SC-02/03/08/13 | RED race, interrupted/late PCM, stale session; GREEN deterministic precedence, terminal end, no resurrect | revert state reducer by controlled flag, preserve consent/auth |
| E-05 | Fixed LLM + Edge TTS | E-04, Gate R compatibility evidence | `livekit_agent.py`, Ollama adapter, Edge TTS streaming/cancel/decode, remove llama.cpp/Pocket runtime usage in selected path | AC-02/14/17, SC-02/09/18 | RED invalid model, empty-byte TTS success, compressed-as-PCM, uncancelled epoch; GREEN genuine Edge audible chunks, correct fixed model, cancellation & error propagation | rollback ONLY to a separately verified allowed degraded path; no Pocket as silently accepted substitute |
| E-06 | Coaching policy | E-04,E-05 | Application/domain coaching orchestrator, level/topic and retry decisions, tutor prompt policies | AC-08/09/10/11/23, SC-05/06/15 | RED forced retry, unrequested level change, meaning flip; GREEN fixed scripted policy tests plus L4 review readiness | policy version rollback preserving session schema |
| E-07 | Evidence/report | E-06,E-04 | score validity, progress comparisons, timer-expiry visual report, N/A handling | AC-12/21/22, SC-07/13/14 | RED unsupported pronunciation, n=0 wrong, first/previous mismatch; GREEN deterministic score and no-score conditions | versioned rubric/report schema rollback with migration |
| E-08 | Privacy+observability | E-01,E-04,E-07 | consent and text retention/deletion, security audits, safe timing metrics, accessibility UI | AC-16/19/20, SC-10/11/12 | RED opt-out persisted, unauthorized delete, raw audio trace, inaccessible controls; GREEN authenticated deletion within SLA, no raw audio, screen reader controls | stop persistence feature, preserve deletion path and audit trail |
| E-09 | Integrated real-route | E-02..E-08, Gate T protocol frozen | real browser mic to LK tutor audible route, four physical configs, 200 attempted turns, barge-in/echo, failures & capacity | AC-01..23; SC-01..18 | RED missing real audible evidence, abnormal fail denominator; GREEN only if all independently reviewed L3/L4 acceptance criteria PASS | rollback feature availability; label degraded honestly |
| E-10 | Release prep | E-09, Gate V PASS | release checklist, security/term compliance, version/rollback plan, migration | all | RED any incomplete gate/evidence; GREEN independent review + separate owner release sign-off | do not deploy |

**Critical path:** E-00 → E-01 → E-02 → E-03 → E-04 → E-05 → E-06 → E-07 → E-08 → E-09 → E-10. Some orthogonal tests can be researched earlier, but **executor WIP=1** and no task may bypass its prerequisites.

## 3. Per-ticket executor contract (must be completed before dispatch)

```yaml
ticket: E-XX
status: BLOCKED
baseline_sha: <exact SHA, confirmed on branch at dispatch>
owner: <assigned human reviewer/agent role>
scope_files: [<exact paths after fresh audit>]
product_requirements: [AC-..]
scenario_ids: [SC-..]
dependencies: [E-..]
interfaces_and_migrations: <schemas, compatibility>
expected_red:
  command: <exact command>
  assertion: <expected initial failure proving missing functionality>
green:
  invariant: <observable behavior>
  evidence_layer: L1|L2|L3|L4
  command: <exact runnable verification>
security_privacy: <data flow + negative tests>
observability: <non-content metrics, versioned traces>
rollback: <proven safe path, data migration precautions>
review: <independent reviewer>
exit: <evidence links; no fake PASS>
```

**Do not fabricate exact commands:** repo root has `make check`, backend uses `uv` and web uses `pnpm`; determine scoped test commands from current `Makefile`, scripts, `package.json` and CI at each task, especially on Windows + WSL. `make check` must be run under the correct prerequisites and its actual failures reported.

## 4. Planning tasks that ARE authorized now (documentation / research only)

| Plan ID | Task | Evidence deliverable |
|---|---|---|
| PL-01 | Reconcile historical source/Blueprint and previous Decision Pack conflicting 'PROPOSED' vs approved wording | owner decision mapping, conflict inventory |
| PL-02 | Complete ACK, interruption and browser STT authority contract | LiveKit version API research + sequence test model |
| PL-03 | Complete timer/disconnect/pause state race table | signed product oracle proposals |
| PL-04 | Isolated Edge streaming/decode/cancel and LiveKit adapter experiment | no production code, logs, SDK/model versions, provider terms |
| PL-05 | Frozen performance/network methodology and scoring/privacy validity rules | approved Gate T contract and independent QA reviewer |
| PL-06 | Independent ADR/security review and formal architecture owner decision | separate `ARCHITECTURE_APPROVED` or BLOCKED |
| PL-07 | Convert each E ticket to actual executable one-file/small-scope tasks, verify commands | reviewed `GATE_P_APPROVED` plan |

**Do not redo** the already completed Ollama-vs-llama.cpp selection minilab to justify the owner-selected stack. Reuse `docs/research/qwen-runtime-minilab/report.md` as scoped CPU text runtime evidence.

## 5. Gate readiness matrix

| Gate | Present status | Required before first product code |
|---|---|---|
| Owner Product direction | Stack, browser STT default and coaching direction selected | reconcile remaining latest Blueprint OPEN items |
| T Acceptance | explicit v0.2 values owner-approved, blockers still OPEN | independent scenario/threshold review + owner `GATE_T_APPROVED` |
| R Research/reuse | minilab evidence reused, adapter compatibility OPEN | reviewed isolated compatibility/terms evidence |
| Architecture | v2 design DRAFT | separately owner-approved complete ADR, unresolved decisions documented |
| P Implementation plan | this document DRAFT | exact tickets, commands, risk, reviewer and owner `GATE_P_APPROVED` |
| E Execution | NOT AUTHORIZED | explicit approval after required gates |
| V Physical QA/release | NOT RUN | real G50+200 attempts + L4 quality + security/privacy; owner release approval separately |

## 6. Failure mode / self-review

- A feature flag is not security. Do not leave a dev-only unauthenticated token route reachable in a production-compatible deploy.
- E-03 turns sent by Chrome cannot become authoritative just because `lk.chat` returned successfully. ACK/idempotency must be independently verified.
- E-05 is a major integration risk: Edge streaming, compressed audio decode, cancellation and 4 GiB CPU contention are NOT covered by the Ollama minilab.
- E-09's G50 test suite is not the same as a fixed 200-turn LLM benchmark; Chrome hardware, actual audio, observer timing and all failures matter.
- Refusing to enable speech features is allowed under unsafe overload, but counting silence as a pass is not.
- If any Gate prerequisite remains OPEN, retain task `BLOCKED`, update the owner decision record and do not dispatch.

## Owner execution boundary — external implementer, this workstream reviewer only

See [Minilab-to-spec and external implementation handoff](MINILAB-TO-SPEC-REVIEW-HANDOFF.md). Owner instructed that **this workstream prepares/reviews minilab evidence, specs, task plans and independent implementation reviews ONLY**. Tickets E-00..E-10 and their sub-tickets are **handoff specifications for an externally assigned implementer**, NOT executor tasks for this workstream. Implementation party owns RED/GREEN tests, CI/physical runs, code fixes, deployment and evidence collection after required gate authorization; this reviewer evaluates PR/diff/test evidence and requests corrections. No production code changes, release, or automatic Gate E PASS under this assignment. Do not rerun fixed Ollama model selection minilab.

## Owner Option A — research authorization is not Gate E dispatch

Effective 2026-11-08: the owner authorized **external isolated ML-01..ML-06 research execution** and **one coordinated Gate T/R/Architecture/P readiness review batch**. See [external minilab handoff](minilabs/EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md) and [batch plan](GATE-TRAP-READINESS-REVIEW-BATCH.V1.md). This authorization permits **ephemeral isolated research harnesses**, not production E-00..E-10 dispatch; those tickets remain `BLOCKED` until independently reviewed gate prerequisites and **separate `GATE_E_AUTHORIZED` owner Go/No-Go**. Implementation is external-owned; this workstream remains independent reviewer only.

## v2.1 canonical owner approval — planning DAG still blocked until Gate E

The owner approved [canonical functional v2.1](../documents/voice-speaking-coach-production-spec-v2.md) and [79 scenario definitions](FEATURE-ACCEPTANCE-CASES-V2.1.md) on 2026-11-08; this supersedes prior v2.0.4 **product-content** status, not the E-00..10 implementation authorization policy. Before dispatch, each ticket must map to the relevant new FC/BDD scenario IDs and existing AC/SC, freeze an exact current source SHA, name external executor and independent reviewer, and specify reproducible RED/GREEN commands and safe rollback.

See [Gate E Readiness Pack v1](GATE-E-READINESS-PACK.V1.md) for the **pre-E** QA/research/ADR/P deliverables versus later **post-E** production acceptance and Gate V physical results. **Current verdict: NO-GO, Gate E NOT AUTHORIZED.** No ticket in this file was started/approved by the functional baseline promotion.
