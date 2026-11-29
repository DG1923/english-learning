# Voice Coach — Minilab → Plan/Spec → External Implementation → Independent Review

**Effective date:** 2026-11-08
**Status:** OWNER-DIRECTED PROCESS BOUNDARY; review/spec work only, NOT a production execution authorization.
**Current branch:** `feature/livekit-web-integration`.
**Owner instruction:** “Cứ update để process minilab hiện tại tập chung lên plan tạo spec còn bước implementaion thì để bên khác process bạn chỉ việc review thôi.”

## 1. Explicit role split / scope

| Party | Does | Does NOT |
|---|---|---|
| **This ChatGPT planning/review workstream** | audit existing minilab, reconcile evidence and owner decisions, write/revise specs/ADRs/acceptance protocols, task DAG and review checklists; review external implementer's diffs, test logs and results; return actionable PASS/BLOCKED/FAIL **per review item** | write or merge product implementation code; run Coding Agent on the production branch; deploy; mark Gate T/R/P/E/V PASS without owner and reviewer evidence |
| **External implementation workstream** (owner assigns) | convert reviewed tickets into code; own failing-first tests, integration, controlled spikes where authorized, CI and physical test execution, security/privacy fixes, evidence collection, rollout/rollback | change product stack or STT provider on their own; assert tests passed without logs; bypass acceptance/architecture/owner gates |
| **Product owner** | approve product decisions, acceptance contract freeze, ADR and Gate E/release independently; resolve unresolved behavior choices | inferred automatic approval from docs merge, test green, or this reviewer's recommendation |
| **Independent QA/security/domain reviewers** | sign test methodology, physically validate voice where required, audit privacy/security, calibrate expert scoring | treat mock Chrome mic, synthetic `lk.chat`, source inspection or minilab text benchmark as physical voice evidence |

**No execution delegation has occurred:** external team exists as an architectural responsibility boundary, not a confirmed active process. The owner is responsible for assigning implementer identities and granting Gate E permission when prerequisites are met.

## 2. Source authority and existing minilab reuse

1. Latest owner Blueprint and explicit `docs/documents/DECISIONS.md`.
2. Owner-selected defaults: **Chrome Web Speech STT via pluggable provider interface**; LiveKit room/agent; **Ollama fixed Qwen2.5 0.5B**; **Edge TTS**. Local server approximately 4 GiB RAM; no additional local ASR model now.
3. Reuse `docs/research/qwen-runtime-minilab/{contract.md,report.md}`. Same Qwen2.5 0.5B Q4_K_M bytes; Debian WSL2 ~3917 MiB, 3 vCPU; 30 warm requests per engine and 3 cold runs, model runtime **selection evidence only**, not voice end-to-end or barge-in PASS.
4. Reuse `docs/voice-coach/GATE-R-EXISTING-MINILAB-EVIDENCE.md` and historical LiveKit synthetic demo only as **scoped observations**. They do not prove Edge TTS streaming, browser STT acoustics, real-mic interruption, service terms or full-duplex performance.
5. Source-code inspection identifies current gaps (e.g. browser final suppression while agent speaks, developer token auth, Pocket TTS/llama.cpp-coded branch). Current code remains observation, not selected desired design. Preserve provenance (path + commit SHA + line at time of review).

**Do not rerun Ollama-vs-llama.cpp model selection as a gate blocker.** A targeted non-production compatibility minilab may be **specified** and, if assigned to the external experimental runner, executed only with prior authorization and a versioned evidence contract.

## 3. Planning and review workflow

```mermaid
flowchart TD
  O[Owner Blueprint + Decision Log] --> M[Reuse existing minilab report and contract]
  M --> G[Gap register and evidence grades]
  G --> S[Specifications: ADR + data contracts + flows/state + acceptance]
  S --> P[Gate P tickets / isolated spike briefs]
  P --> H{Owner and independent gate reviews satisfied?}
  H -->|No| S
  H -->|Yes and Gate E separately authorized| E[External implementation team]
  E --> PR[PR + exact diff SHA + test and run evidence]
  PR --> R[This workstream: independent specification/evidence review]
  R -->|Changes required| E
  R -->|Reviewed, gates still independent| Q[QA physical + security + human scoring evidence]
  Q --> L{Owner releases?}
  L -->|No| E
  L -->|Yes| D[External deploy / release owner]
```

**Review-first, no self-implementation:** this workstream can commit `docs/` planning artifacts. Code/test harness changes needed for evidence are documented as implementation or isolated-spike tickets for others; not performed here.

## 4. Review output contract

Every externally implemented ticket/PR is reviewed with the following mandatory input bundle:

```yaml
ticket_id: E-XX
owner_decisions: [GT-01..GT-07, relevant gates]
accepted_adr_revision: <path and sha>
acceptance_revision: <path and sha>
base_sha: <exact sha>
head_sha: <exact sha>
changed_files: [<paths>]
implementation_summary: <what changed, including risks>
expected_red_test_log: <link, toolchain, sha, result>
green_test_log: <link, toolchain, sha, result>
make_check_log: <link, sha, exit code>
real_device_evidence: <if required; G50 run IDs, device patch/build, attempted ledger>
security_privacy_evidence: <permissions, token, provider notice, retention>
rollback_plan: <path, data considerations, rollback test>
known_limitations: [<explicit>]
```

The reviewer produces one **versioned review report**:

| Field | Required answer |
|---|---|
| Diff scope | Are changes limited to ticket and required dependencies? |
| Spec & decision compliance | Does it preserve owner-chosen LiveKit/Ollama/Qwen/Edge/Chrome STT and all approved invariants? |
| Evidence provenance | Actual command output + exact SHA vs mock/screenshot/manual claim |
| Correctness | RED/GREEN evidence, unit/integration negative tests, concurrency/epoch/cancellation |
| Voice claims | If physical L3 required: true mic, real browser, audible playback and independent onset/stop |
| Security/privacy | Auth and room scoping, no raw audio persisted, consent, logs, vendor boundaries |
| Risks and defects | Severity, reproduction, minimal correction request and owning external implementer |
| Decision | `REVIEW_ACCEPTED_FOR_SCOPE`, `CHANGES_REQUESTED`, `BLOCKED_MISSING_EVIDENCE`, or `REJECTED` |

**A review acceptance is not Gate V PASS or release authorization.** Reviewers must distinguish source inspection, simulated integration, real device results and independent human calibration. Never produce fake tests or silently re-label a failed check. The external implementer performs fixes; this workstream reviews and updates specs only.

## 5. Documentation deliverables maintained here

| Artifact | State / next owner-review activity |
|---|---|
| [Architecture v2](ARCHITECTURE-V2.REVIEW.md) | Review draft; reconcile authoritative turn ACK, Echo/barge-in design, auth boundaries |
| [Flows + state v2](FLOWS-STATE-V2.REVIEW.md) | Review draft; timer start/audible handshake, disconnect 5s, response epochs and retry races |
| [Acceptance v2](ACCEPTANCE-V2.REVIEW.md) | GT-01..GT-07 **Option B owner-selected**; detailed instrumentation and independent oracles still OPEN |
| [Gate T Q-01..Q-08 protocol](GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md) | Draft; specification of measurement and QA assignments; no physical tests run |
| [Implementation DAG v2](IMPLEMENTATION-DAG-V2.REVIEW.md) | Direction reviewed by owner; exact sub-ticket commands and responsibilities left for external executor after gates |
| [Minilab evidence](GATE-R-EXISTING-MINILAB-EVIDENCE.md) | Historical evidence scoped; SDK/Edge/STT integration verification not shown |
| This handoff | Rules for cross-team implementation/review and evidence, owner instruction captured |

## 6. External minilab / spike specification backlog (not execution instructions to this workstream)

| ID | Question / expected output | Inputs and negative controls | Provenance status |
|---|---|---|---|
| ML-01 | LiveKit text input `lk.chat` vs app ACK, duplicate turns and barge-in | pinned SDK, normal/replayed final, interrupted response epoch, authentic mic provenance | SPEC NEEDED / NOT RUN |
| ML-02 | Edge TTS first decoded PCM/LiveKit playout, cancellation and network failure | approved vendor terms, compressed-chunk handling, stop mid-sentence, old audio stale check | SPEC NEEDED / NOT RUN |
| ML-03 | Browser Web Speech STT failure/restart and echo during agent speech | exact Chrome versions, USB headset and built-in speakers, interim/final events, no phantom turn | SPEC NEEDED / NOT RUN |
| ML-04 | 4 GiB resource contention with Ollama/LiveKit/Edge runtime path | memory/RSS, CPU, bounded queue/admission, without server ASR, no suppressed failures | SPEC NEEDED / NOT RUN |
| ML-05 | Network impairment topology and timestamp calibration | selected GT-01 B / GT-02 B, external browser STT coverage, audible observer, no raw audio | SPEC NEEDED / NOT RUN |
| ML-06 | Auth+token lifecycle, 5s reconnect grace, pause/expiry races | forged user/room, session rejoin and duplicate end messages | SPEC NEEDED / NOT RUN |

For each minilab spec define an isolated environment, branch SHA, versions, command/fixture, failure/timeout ledger, expected evidence layer and explicit STOP/GO/BLOCKED **for the spike only**. Reuse previous benchmark instead of repeating fixed model selection. External team or QA performs the runs; this workstream reviews traces/results if provided.

## 7. Constraints and handoff rules

- **WIP=1 for this planning/review workstream.** Documentation and independent review can progress without waiting for implementation; no coding, deployment, production edits, migration or merge from here.
- **Gate T/P/Architecture/Release remain separate owner approvals**. GT-01..GT-07 option B selection did not PASS Gate T; Gate R compatibility and independent QA still OPEN. Gate E requires a distinct owner authorization before external execution; this role split does not waive gates.
- Every minilab is scoped as `REUSED_HISTORICAL`, `SPEC_READY`, `RUN_BY_EXTERNAL`, `EVIDENCE_REVIEWED`, or `BLOCKED` — never automatic `PASS`.
- The owner may send PR numbers, GitHub links, test logs or evidence later; this workstream reviews against exact current SHA and records findings in a docs-only review report. No claim of ongoing autonomous monitoring.
- **Reviewer can reject a release candidate or report blockers**, but cannot substitute the owner's final Gate E or release decision.

## 8. Detailed handoff-ready minilab specifications — 2026-11-08

- **ML-01 specification:** [Browser STT → LiveKit turn ACK, deduplication, barge-in](minilabs/ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md). 14 positive/negative cases, app acceptance ACK vs transport completion, three supported-interface candidate routes to evaluate, browser STT/LiveKit source baseline, future STT plugability, real-mic echo/barge-in criteria, evidence manifest. **SPEC DRAFT; NOT RUN.**
- **ML-02 specification:** [Edge TTS streamed MP3 → PCM → LiveKit playback and cancellation](minilabs/ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md). 12 controlled cases, source format/decoder contract, response epoch cancellation, 4 GiB RAM/CPU instrumentation, network/service error handling and provider terms review. **SPEC DRAFT; NOT RUN.**
- **External execution owner:** separately assigned implementer/minilab runner when authorized. **This workstream authors/reviews documentation and external evidence, never implements product code.** Existing fixed Ollama model-selection minilab remains historical evidence and must not be repeated merely to justify the current stack.

## 9. ML-03 and ML-04 detailed research specs

- [ML-03 — Browser STT error recovery, stale callbacks, real acoustic echo/barge-in](minilabs/ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md): 18 positive and negative research test scenarios; compares classified/finite retry policies without silently selecting new retry values; ties real L3 cohorts to the owner-selected GT-03.
- [ML-04 — constrained ~4 GiB resource and concurrent voice capacity](minilabs/ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md): 18 resource and overload scenarios; reuses historical fixed Qwen minilab without repeating model selection, specifies memory/CPU/queue, cancellation and explicit capacity-unknown behavior pending measurements.
- Both are **SPEC DRAFT / NOT RUN**, pending owner review and external runner execution. This workstream retains documentation/spec/PR evidence review responsibility only. No production code, gate PASS or automatic release.

## 10. ML-05/ML-06 and full six-spec review index

- [ML-05 network and real-audible latency protocol](minilabs/ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md) — 18 designed scenarios, owner-selected 25 baseline+25 constrained attempts in each G50 row, separate success/failure/timeout accounting and timebase/path calibration.
- [ML-06 auth/room identity, five-second reconnect and timer races](minilabs/ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md) — 22 designed scenarios, source-observed dev token security blocker, atomic session semantics and no-report terminal state.
- [Six-spec consistency audit and review status](minilabs/REVIEW-INDEX-ML01-ML06.md) — 102 total **designed** scenario rows, no physical test results. ML-01/02 already owner-reviewed; ML-03..06 still draft and require review.
- **No implementation delegation or Gate E authorization implied**. This workstream maintains spec+review and not product code; external runner executes approved experiments and supplies immutable logs.

## 11. New owner authorization — isolated research only, six specs

**Owner explicitly approved Option A on 2026-11-08**: coordinate Gate T/R/Architecture/P closure in one review batch and authorize an **external team** to execute **isolated non-production ML-01..ML-06 experiments** using all six approved specs. This supersedes older “spec pending” / “no execution authorization” descriptions **only for scoped isolated research**, not for production.

The [external minilab handoff](minilabs/EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md) sets the lab/safety/privacy/evidence contract. The [readiness review batch](GATE-TRAP-READINESS-REVIEW-BATCH.V1.md) sets the separate T/R/ADR/P review steps. This planning/reviewer workstream will not run any experiment or write product code. **No gate is self-PASSED; Gate E implementation requires separate owner Go/No-Go**. External runner identity and actual experiment logs are still absent.
