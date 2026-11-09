# External isolated minilab execution — approved handoff v1

**Date:** 2026-11-08  
**Owner authorization:** **OPTION A APPROVED** — external implementation/research team may **execute isolated minilab experiments ML-01..ML-06** under their already approved specifications, safety/privacy/evidence controls. Gate T, Gate R, Architecture and Gate P should be progressed in one coordinated review batch.  
**Boundaries:** `ISOLATED_MINILAB_EXECUTION_AUTHORIZED` is **not** `GATE_R_PASS`, `GATE_T_APPROVED`, `ARCHITECTURE_APPROVED`, `GATE_P_APPROVED`, or `GATE_E_AUTHORIZED`. This planning/review workstream **never writes production code, runs experiments, merges or deploys**. Production implementation starts **only after a separate owner Gate E Go/No-Go** following readiness review.

## 1. Scope of delegated work

**Authorized external execution:** use isolated lab branches/containers/development environments to implement temporary research harnesses and run the six approved minilabs. Collect test evidence, report failures and research conclusions to this independent planning/review workstream. Experiments may probe SDK integration and controlled resource/network behavior; code remains **research-only** and must not be silently promoted into production.

**Not authorized:** application feature implementation on production/deployment branches, unreviewed runtime/provider changes, unauthorized external-provider data collection, use of real user voice data, unsafe destructive stress on shared host, exposing dev token minting to internet, merging to release branches, deployment, Gate V/release PASS.

**Technology held fixed:** Chrome Web Speech default learner STT behind swappable provider, LiveKit, Ollama fixed Qwen2.5 0.5B, Edge TTS, ~4GiB host. Existing Ollama runtime-selection benchmark is reused, not re-run for selection.

**Attribution:** Product owner has approved scope for an **external team**; the actual executor identity/account, machine and isolated branch are **not provided/verified here**. The runner must fill the manifest below before first execution. Document publication does not trigger any agent or background execution.

## 2. Handoff catalog — all six specifications approved for research scope

| ID | Approved spec | Case rows | Execution goal / first review blocker |
|---|---|---:|---|
| ML-01 | [Browser STT→LiveKit final/ACK/barge-in](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md) | 14 | prove app-level accepted turn, idempotency before tutor response; test with actual pinned SDK |
| ML-02 | [Edge TTS encoded→PCM stream and cancel](ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md) | 12 | validate PCM decoder/LiveKit emitter and end-to-end cancellation; vendor terms check |
| ML-03 | [Browser STT recovery/echo](ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md) | 18 | classified retry/epoch handling; real human barge-in vs speaker echo |
| ML-04 | [~4GiB resource/load/admission](ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md) | 18 | measure actual co-located RSS/CPU/queues and safe load, don't invent concurrency cap |
| ML-05 | [Network shaping/audible latency](ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md) | 18 | verify affected paths including Chrome's potentially remote STT and calibrated first audible |
| ML-06 | [Auth/token/reconnect/timer races](ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md) | 22 | demonstrate dev-only unauthenticated token exposure in isolated baseline and propose production fix; verify 5s race |
| **TOTAL** | 6 research specs | **102 planned case rows** | **NOT RUN** as of authorization |

**The 102 rows are scenario designs, not pre-run evidence.** Independent owner-selected Gate T v0.3 Option B numeric targets remain unchanged. Failure/timeout denominator is never dropped.

## 3. Minimal prerequisites before running each isolated experiment

1. **Ownership + isolation:** record external runner ID, permission to use chosen environment, non-production branch, exact base SHA and intended changed paths. No production credentials or public services with real learners. Avoid source branch writes from this planning workstream.
2. **Version and provenance:** record installed Chrome/Windows, JS/Python LiveKit SDK, Ollama version/model digest, Edge TTS client version, OS/container/WSL cgroup topology and 4GiB machine limits; no claims from historic unpinned SDK behavior.
3. **Safety:** memory/CPU cap, resource headroom, safe abort/timeout, bounded concurrency/queues, controlled network shaping and restore procedure. Do not force intentional OOM on shared machine.
4. **Privacy:** raw learner audio not persisted; synthetic/consenting volunteer test input only as permitted; no JWT/secrets in repository or logs; Chrome remote-STT and online Edge TTS recipient disclosure/terms reviewed before testing provider service. Separate optional text/calibration storage defaults OFF.
5. **Test plan:** each MLXX case has expected positive and negative oracle, scope `L1|L2|L3|L4`, setup, command, tool version and evidence path. No fake mic `L3`, no manual screenshot `L4`.
6. **Review:** if an experiment requires an unresolved product decision or unapproved provider, STOP and submit a Decision Request, not an implicit default. Independent reviewer may report `BLOCKED`, not fabricate `PASS`.

## 4. Proposed execution order and dependency graph

```mermaid
flowchart TD
   B[Freeze environment and evidence manifest] --> M1[ML-01 Browser STT / ACK research]
   B --> M2[ML-02 Edge streaming + decoder]
   M1 --> M3[ML-03 STT lifecycle and echo]
   M1 --> M6[ML-06 session/auth/reconnect]
   M2 --> M4[ML-04 4GiB resource/admission]
   M1 --> M5[ML-05 route + timing calibration]
   M2 --> M5
   M3 --> Q[Review Q-01..Q-08 acceptance methods]
   M4 --> Q
   M5 --> Q
   M6 --> Q
   Q --> R[Gate T/R/Architecture/P readiness review]
   R --> E{Owner separate Gate E Go/No-Go}
   E -->|Go, prerequisites met| X[External production implementation]
   E -->|No or evidence incomplete| H[Continue research/spec; no production code]
```

**WIP=1 for planning/review; runner may sequence isolated tests as resources safely allow.** Review ML-01/ML-02 in priority order; avoid blocked duplicate workloads. Minilab execution does not imply operational support for a specific device, a release configuration, or paid vendor access.

## 5. Exact external submission manifest

```yaml
handoff_version: 1
run_id: "<immutable unique ID>"
minilab_id: "ML-01|ML-02|ML-03|ML-04|ML-05|ML-06"
runner: "<assigned external owner>"
environment: "<isolated, authorized lab>"
spec_path: "<spec full path>"
spec_blob_sha: "<pinned spec blob sha>"
base_sha: "<branch SHA at start>"
head_sha: "<isolated experiment commit SHA>"
source_branch: "<lab-only branch>"
toolchain:
  windows_build: "<if applicable>"
  chrome_build: "<if applicable>"
  livekit_js: "<exact if applicable>"
  livekit_python: "<exact if applicable>"
  edge_tts: "<exact if applicable>"
  ollama: "<exact version/model digest>"
  host_ram_cpu_cgroup: "<actual>"
run_policy:
  safe_stop_condition: "<approved>"
  privacy_and_vendor_terms_review: "<review ref>"
  test_ids: ["MLXX-01", "..."]
result:
  attempted: null
  succeeded: null
  failed: null
  skipped: null
  invalid: null
  timeouts: null
  evidence_layer: "L1|L2|L3|L4"
  code_and_command_logs: "<immutable references>"
  metrics_and_calibration: "<references or NOT_RUN>"
  negative_controls: "<references or NOT_RUN>"
  limitations: ["..."]
  reported_status: "NOT_RUN|COMPLETE_WITH_FAILURES|BLOCKED|INCONCLUSIVE|COMPLETE_FOR_SCOPE"
review:
  reviewer: "<independent>"
  disposition: "PENDING|REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE|CHANGES_REQUESTED|BLOCKED_MISSING_EVIDENCE|REJECTED"
  observed_at: "<UTC>"
```

**Evidence requirements:** complete case-level ledger including failed/skipped/timeout outcomes and reason; command+exit code; CI log and SHA; anonymized non-content event traces, clock offsets when crossing hosts; hardware audio observer only for real L3; objective first audible not first token; reproducible bug cases; leak/overload and retry limits. Use a per-case linked report with attachments separate from secrets.

## 6. Independent review checklist (this workstream)

- [ ] Scope and SHAs match approved spec; no production file/code promotion.
- [ ] All attempted scenarios included, each with execution-level provenance, failures and negative oracles.
- [ ] SDK use matches installed version and supported LiveKit/Edge SDK documented APIs.
- [ ] Chrome STT remains **one** final authority, no silent model/server STT fallback, no spoofed ACK.
- [ ] Encoded Edge MP3 is decoded to correct PCM, cancellation rejects stale epochs, no silent empty-byte success.
- [ ] Echo/noise negative controls and genuine human barge-in separated. Real device measured only if actual L3/observer run.
- [ ] 4GiB footprint includes all truly co-located services, queue bounds, overload and crash results.
- [ ] GT-01 network path shaping and GT-02 calibrated speech-end→first audible measured or explicitly blocked.
- [ ] Scoped token auth negative checks (dev-only unsafe token endpoint cannot be called production-safe); five-second reconnect and timers preserve priority.
- [ ] No persisted raw audio, unauthorized transcript/report/calibration, real credentials or unsupported provider-deletion claim.
- [ ] Remaining OPEN technical choices elevated to owner/QA; never infer numeric thresholds or independent approvals.
- [ ] Review report gives findings, severity, exact reproduction, file/line/commit, evidence class and `REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE|CHANGES_REQUESTED|BLOCKED_MISSING_EVIDENCE|REJECTED`.

## 7. Gate readiness packet — one coordinated batch, not automatic PASS

| Gate | Batch activity permitted now | What blocks PASS | Final authority |
|---|---|---|---|
| **T** | close research Q-01..Q-08, reconcile latest Blueprint→AC→SC→test oracle, freeze latency/network/failure/acoustic/scoring/privacy methods | incomplete oracles/independent QA, open measurement methods, privacy/security | independent QA + product owner explicit `GATE_T_APPROVED` |
| **R** | run six authorized isolated minilabs, review compatibility/errors/vendor terms | no verified browser STT turn ACK/Edge decode/cancel/livekit behavior, missing safe evidence | independent technical reviewer + owner Gate R review |
| **Architecture** | reconcile v2 ADR with actual pinned integration results and selected stack | unresolved turn authority, auth, echo/barge-in, timer/event and fallback/terms contracts | product owner explicit ADR approval |
| **P** | freeze E-00..E-10 DAG, dependencies, commands, exact SHA, reviewers/rollback and blocked red-first tests | missing prerequisites, executable commands, owner+reviewer assignments and acceptance mapping | product owner explicit `GATE_P_APPROVED` |
| **E** | **NO production-code dispatch** in this batch | any T/R/ADR/P blocker, absent separate owner Go/No-Go | separate explicit product-owner `GATE_E_AUTHORIZED` |
| **V** | no claim of release tests | real G50 physical/independent human/privacy QA only after authorized implementation | separate independent QA and release owner |

**Note:** Gate T contract can be approved on **reviewed test methods**, not by claiming the 200 G50 physical attempts have already run. Real-device Gate V is later; all agreed non-physical prerequisites remain mandatory for an eventual Gate E approval.

## 8. Review findings / escalation template

```markdown
# ML-XX Independent Review — run <ID>, head <SHA>
Disposition: CHANGES_REQUESTED | BLOCKED_MISSING_EVIDENCE | REJECTED | REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE
Scope actually reviewed:
L1 / L2 / L3 / L4 evidence available:
- F-01 [severity] [case] [expected vs observed] [reproduction] [file:line SHA]
- F-02 ...
Missing evidence / untested requirements:
Owner or QA decision needed:
External implementer next action:
Gate consequences: T/R/ADR/P remain PENDING until separate sign-off; Gate E NOT AUTHORIZED.
```

## 9. Explicit scope and current state

**Owner selected Option A** for one coordinated T/R/Architecture/P closing effort and **approved external execution of ML-01…ML-06 in isolated environments**. This is not proof that an external executor has actually started, and no experiment has run from this planning conversation. All 102 case rows remain `NOT_RUN` unless an external runner later supplies verifiable evidence. This workstream remains **documentation/spec and independent review only**. **Gate E NOT AUTHORIZED**. Read [Decision Log](../../documents/DECISIONS.md) for approval and [Review Index](REVIEW-INDEX-ML01-ML06.md) for linked specs.

## 10. One-shot START runbook for external agent

**Start here:** [One-shot external agent runbook](START-HERE-EXTERNAL-AGENT.RUNBOOK.md). The owner requested a launch-ready plan so an external coding agent can receive **`START ML-01`** or **`START ML-02`** without asking to reselect previously owner-approved model/TTS/STT/branch or reauthorize isolated execution. It specifies preflight, safe worktree, baseline commands, phase-by-phase experiment, fail-first cases, immutable evidence and block-with-reason behavior. **Documentation is ready; actual execution has not occurred.** Gate E remains unapproved.

## 2026-11-09 — External handoff for approved Gate T/R closure

The owner explicitly approved continuing **Gate T/R closure work** on 2026-11-09: isolated ML-01..ML-06 experiments only where evidence is missing, independent QA/protocol review, privacy/security review and immutable artifact handoff. All earlier chosen product behaviors/technology remain frozen. **No production work, T/R self-PASS, Gate E, merge or deployment is authorized.**

**Primary contract:** [Gate T/R Sign-off Pack v1 — evidence-intake edition](../GATE-TR-FINAL-SIGNOFF-PACK.V1.REVIEW.md), including the copy-paste `START GATE-TR CLOSURE` external-executor prompt, T-01..08/R-01..08 rows, 9 blockers and manifest schema. External runner should use this in addition to per-lab specs and the [one-shot START runbook](START-HERE-EXTERNAL-AGENT.RUNBOOK.md), not ask the owner to reapprove the frozen stack or repeat generic pipeline testing. Mark provider permissions, physical rigs or missing artifacts **BLOCKED/NOT_RUN**, not fabricated PASS; Edge online use requires reviewed vendor terms/privacy.
