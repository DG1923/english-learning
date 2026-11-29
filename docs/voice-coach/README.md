# Voice Coach — authoritative blueprint entrypoint

**Status:** Functional Spec v2.1 and 79 acceptance designs OWNER APPROVED; Gate T/R/Architecture/P pending; Gate E NOT AUTHORIZED.
**Updated:** 2026-11-08. **Branch:** `feature/livekit-web-integration`.

## Precedence (mandatory)
1. Latest owner-approved Voice Coach Blueprint and its append-only DECISIONS log (external artifact, owner-controlled). No older GitHub document may override it.
2. This directory is the repository-side **synchronized planning summary**, NOT a replacement for the original complete Blueprint. If any discrepancy arises, stop and reconcile using an explicit decision entry.
3. Branch source code establishes actual implemented behavior, **not** desired product behavior.
4. Legacy GitHub docs, old experiments, research and archived commits are historical evidence only.

### Explicit owner technology decision
- **LiveKit** is the real-time WebRTC transport / agent platform; first evaluate and reuse LiveKit's existing hands-free voice, turn detection, interruptions, media/room lifecycle, agents and tracing features before proposing custom equivalents. Existing API availability is **not proof** of successful end-to-end integration.
- **Ollama**, serving fixed **Qwen 2.5 0.5B**, is the tutor LLM runtime; existing code still references llama.cpp: migration needed, not done.
- **Edge TTS** is the selected TTS; the current LiveKit worker uses PocketTTS: migration needed, not done.
- STT topology and its evidence/provenance require explicit acceptance and compatibility proof; do **not** infer permission to swap STT provider from an old design.
- Coaching-first, correction/retry and learner-controlled difficulty remain per owner Blueprint. Pronunciation score deferred until validated, overall from valid skill scores only; no fabricated scores.
- Gate 50 scope: **Windows 11 25H2 x64; Chrome Desktop current Stable and immediately previous Stable; four physical audio configurations G50-W1..W4**. Scope approved, test execution and remaining acceptance contract PENDING.

## Gate state (must not be inflated)
- Draft specification content reviewed/approved by owner, but formal spec completion criteria/open decisions not closed.
- **Gate T Acceptance Contract: DRAFT/PENDING**.
- **Gate R Research/Reuse + compatibility spikes: DRAFT/PENDING**.
- **Gate P Task DAG: DRAFT/PENDING**.
- **Architecture ADR: DRAFT — OWNER APPROVAL REQUIRED**.
- **Gate E production implementation: NOT AUTHORIZED**; **Gate V release: NOT APPROVED**.
- User authorized documentation/planning commits to this branch, NOT implementation or a merge/release.
- Existing physical E2E/latency test outcomes: **NOT RUN IN THIS AUDIT**.

## Read in order
1. [Gate T owner-approved v0.2 values and unresolved blockers](ACCEPTANCE-CONTRACT.DRAFT.md)
2. [Phase plan and task decomposition](PHASE-PLAN.md)
3. [Architecture ADR draft](ARCHITECTURE-ADR.DRAFT.md)
4. [SDLC and legacy docs policy](SDLC-AND-DOCS-POLICY.md)
5. [Branch gap register](BRANCH-GAPS.md)

## Historical references
`docs/documents/voice-speaking-coach-production-spec-v2.md`, `docs/documents/DECISIONS.md`, `docs/acceptance/VOICE-001.md`, `docs/research/VOICE-001.md`, `docs/tasks/VOICE-001.md` and the QA pack are **reference/evidence** only; reconcile them against newer owner Blueprint before declaring any normative requirement.

## Gate T decision review (2026-11-07)

[Gate T open decisions and candidate test thresholds](GATE-T-OPEN-DECISIONS.PROPOSED.md) are now drafted for owner review. **Owner approved the explicitly written v0.2 options** (50×4 test attempts, 2 network categories, threshold candidates, rubric vectors, defaults and deletion SLA). All expressly OPEN methodology/operational details remain blocking. Gate T stays DRAFT/PENDING; no physical tests were run. Consult the newest entries in `docs/documents/DECISIONS.md` and the owner-approved amendment in `ACCEPTANCE-CONTRACT.DRAFT.md`.

## Next authorized stage — 2026-11-07

Owner approved **continuation** of Gate T blocker resolution and preparatory Gate R research / isolated spikes. See [Gate T Closure & Gate R Readiness](GATE-T-CLOSURE-AND-GATE-R-READINESS.DRAFT.md). This does **not** close outstanding acceptance decisions, PASS Gate T/R, approve final Architecture or authorize production code. The latest Decision Log records the exact scope.

## Reuse prior minilab; proceed with architecture drafts

Owner confirmed the selected LiveKit + Ollama + Edge TTS stack was chosen **after an existing minilab**. See [Gate R Existing Minilab Evidence](GATE-R-EXISTING-MINILAB-EVIDENCE.md). Reuse that evidence rather than re-run engine/model selection. Advance architecture research/drafts on that fixed tech direction, keeping integration compatibility, security/privacy and real-device acceptance as OPEN where unverified. Gate T/R and final ADR do not automatically PASS.

## STT research disposition

[STT streaming, single-source turn authority, throughput and fault recovery ADR draft](STT-STREAMING-RESILIENCE-RESEARCH.ADR-DRAFT.md) documents researched options. **Server-streaming STT is recommended but not approved as a replacement for previously selected Chrome browser STT**; no STT provider has been selected. Source review is not a compatibility or performance PASS.

## Latest STT direction — browser-first, swappable

User prefers **Chrome Web Speech STT as initial provider** to avoid a local STT model on the ~4 GiB server and explicitly requires a provider interface for possible future model STT. See [ADR-STT-002 browser-first pluggable STT](STT-BROWSER-FIRST-PLUGGABLE-ADR.DRAFT.md). This supersedes the earlier immediate server-STT recommendation, not the research evidence. **Edge TTS output selection is unchanged**. No implementation, full architecture approval or acceptance PASS is implied.

## Architecture & implementation-readiness v2 review package

The user requested **four planning deliverables** for review, NOT permission to implement. Read in this order:

1. [Architecture v2 — component ownership, ports, trade-offs and blockers](ARCHITECTURE-V2.REVIEW.md)
2. [Sequence diagrams and session/turn state machine v2](FLOWS-STATE-V2.REVIEW.md)
3. [Reconciled Acceptance Contract v2 — AC-01..23, G50, L1-L4, blockers](ACCEPTANCE-V2.REVIEW.md)
4. [Implementation Task DAG v2 — E-00..E-10, test/rollback/gates](IMPLEMENTATION-DAG-V2.REVIEW.md)

All four are **REVIEW DRAFTS**. Existing older docs are retained as history; newer owner decisions control discrepancies. **No Gate T/R/P/Architecture PASS, no production implementation authorization, and no physical QA evidence** resulted from authoring these files.

## Gate T Decision Pack v0.3 — owner review requested

[Gate T Decision Pack v0.3 (7 OPEN blocker groups)](GATE-T-DECISION-PACK-V0.3.PROPOSED.md) contains A/B/C alternatives, trade-offs, engineering/QA recommendations, proposed PASS/FAIL oracles and unresolved research for GT-01..GT-07. **ALL v0.3 option values remain PROPOSED / UNAPPROVED.** Previously approved Gate T v0.2 values are unchanged; formal Gate T, R, P, Architecture and production Executor remain PENDING/NOT AUTHORIZED.

## Gate T v0.3 verification workpack (Q-01..Q-08)

After the owner selected Option B for GT-01..GT-07, the [Q-01..Q-08 verification protocol and evidence register](GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md) was drafted. It includes network path/calibration checks, complete attempted-turn/failure ledger and audio latency oracles, separate physical barge-in/echo cohorts, 5s reconnect and timer race tests, independent scoring calibration, consent/backup deletion, and external Blueprint traceability. This is a **research/test-method artifact only**; Q-01..Q-08 execution **NOT RUN**, independent QA pending, Gate T **PENDING**, Gate E **NOT AUTHORIZED**.

## Owner role split — minilab/spec planning + external implementation review (2026-11-08)

**Authoritative workflow update:** [Minilab → Spec → External Implementation → Review](MINILAB-TO-SPEC-REVIEW-HANDOFF.md). This workstream's remit is **reusing existing minilab evidence, planning/specification, acceptance definitions and independent review of externally delivered code/evidence**. A separate owner-assigned implementer writes/tests code and executes physical validation once independently authorized. This workstream **does not implement production changes, deploy, merge or self-PASS gates**. Existing minilab model choice need not be rerun. Gate T/R/P/Architecture/E/V status remains unchanged.

## ML-01 / ML-02 isolated minilab specs — review handoff

As part of the owner-directed minilab-to-spec planning/review-only workflow, two detailed **external-runner research specs** were authored:

- [ML-01 — Browser STT, LiveKit text turn ACK/dedup and barge-in](minilabs/ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md).
- [ML-02 — Edge TTS streaming decode/PCM/cancellation and 4 GiB capacity](minilabs/ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md).

Both are **SPEC DRAFT / NOT RUN**. The external implementation party performs isolated minilab execution, tests and product code when authorized; this workstream reviews PRs and evidence only. None of the Gate T/R/P/Architecture/E/V approvals or acceptance status changes through documentation commits.

## ML-03 / ML-04 minilab specification drafts (research review only)

- [ML-03 — Browser STT recovery, lifecycle races, true barge-in and echo](minilabs/ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md): 18 cases, provider errors, bounded restart candidates, negative echo and physical learner interruption observations.
- [ML-04 — ~4 GiB resource/load and admission/backpressure](minilabs/ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md): 18 cases, reuse historical Ollama/Qwen minilab, process/container memory attribution, controlled concurrency and overload evidence; no concurrency number preapproved.

These documents are `SPEC_DRAFT_FOR_EXTERNAL_RUNNER__NOT_RUN`, not owner approval or successful tests. External implementation/minilab runner owns execution; this workstream only plans/specifies and reviews. Gate T/R/P/Architecture/E/V statuses unchanged.

## ML-05 / ML-06 and six-minilab consistency index

- [ML-05 — network paths, calibration and first-audible latency](minilabs/ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md): 18 designed cases, GT-01=B/GT-02=B 25+25×4 real-attempt plan and failure p95 oracle. **SPEC DRAFT / NOT RUN**.
- [ML-06 — session auth, token ownership, 5s reconnect and timer races](minilabs/ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md): 22 designed cases, production-blocking dev-only unauthenticated token route documented for external remediation. **SPEC DRAFT / NOT RUN**.
- [ML-01…ML-06 review/consistency index](minilabs/REVIEW-INDEX-ML01-ML06.md): 102 planned scenario rows in six docs; ML-01/02 owner-reviewed; ML-03…06 awaiting owner review; **all executions NOT RUN**. Independent QA/owner gate approvals remain outstanding.

The planning/review workstream creates specs and audits external evidence only. External implementation team is separately responsible for experiments, code/tests and deployment when authorized. **Gate E NOT AUTHORIZED**.

## CURRENT OWNER AUTHORIZATION — Option A (2026-11-08)

**Latest owner decision supersedes stale status text in older historical sections above:** all **six** ML-01..ML-06 research specs are **owner-approved for handoff**. A separately assigned **external team is authorized to execute the six isolated nonproduction minilabs** subject to safe lab isolation, resource/privacy/vendor rules, complete attempted-case logs and independent evidence review. This ChatGPT workstream remains **planning/spec and review only**, not experiment or production-code executor.

- [External isolated ML-01..06 execution handoff v1](minilabs/EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md)
- [Coordinated Gate T/R/Architecture/P readiness review batch](GATE-TRAP-READINESS-REVIEW-BATCH.V1.md)
- [Six minilab specifications and review index](minilabs/REVIEW-INDEX-ML01-ML06.md)
- [Append-only owner Decision Log](../documents/DECISIONS.md)

The owner authorized **coordinated gate closure work**, **not automatic Gate T/R/ADR/P PASS**; independent research, method, privacy, security and QA blockers remain OPEN. **Gate E production implementation remains NOT AUTHORIZED** pending a separate owner Go/No-Go after review. No execution results have been reported here; physical Gate V remains NOT RUN.

## Start-ready agent runbook — ML-01 and ML-02

[START HERE — external agent one-shot execution runbook](minilabs/START-HERE-EXTERNAL-AGENT.RUNBOOK.md) is the owner-requested no-repeat-questions entrypoint. External agent can be instructed to `START ML-01` or `START ML-02` on an isolated research branch and produce L1/L2 evidence, with clear `BLOCKED` if permissions/tooling/hardware/legal constraints are genuinely missing. It does **not** automatically run anything when this file is created and does **not** authorize Gate E production code.

## ML-07 — terminal-driven hardware smoke

Owner requested a runnable **STT→LLM→TTS terminal diagnostic** to check real hardware performance before production implementation. [ML-07 specification and one-shot external agent kickoff](minilabs/ML-07-TERMINAL-STT-LLM-TTS-HARDWARE-SMOKE.SPEC.md) specify Chrome SpeechRecognition via a small localhost browser page, terminal Python bridge, fixed Ollama Qwen2.5 0.5B, gated Edge TTS decoding/output, CPU/RAM/latency evidence and 16 negative/positive test cases. This is **SPEC CREATED / SCRIPT NOT YET IMPLEMENTED / NOT RUN**. External coding agent implements the lab-only script; this workstream plans/reviews only. Edge online provider terms remain BLOCKED pending authorization; no production code or Gate E.

## ML-07 submitted run — independent review

An external execution report for the [ML-07 terminal hardware smoke](minilabs/ML-07-TERMINAL-STT-LLM-TTS-HARDWARE-SMOKE.SPEC.md) has been reviewed: [ML07 independent evidence review](minilabs/reviews/ML07-20261108-EXECUTION-REPORT-INDEPENDENT-REVIEW.md). **Reported**: 8 deterministic tests, 2 local Ollama cold/warm responses, one localhost Chrome-final→Qwen reply; 7/16 narrow-scope case PASS, 3 PARTIAL, 5 NOT_RUN, 1 Edge provider BLOCKED. Original research harness, raw logs, and metrics JSON **not submitted for independent reproduction**. This is not full speech-in/speech-out: Edge online TTS remained disabled, LiveKit excluded, no 4GiB constraint or observed first audible. All Gate T/R/Architecture/P/E/V statuses unchanged. The older “ML-07 NOT RUN” section above describes the earlier plan state and is superseded **only by the reported narrow external execution here**.

## Pocket 18M CPU TTS audition — Alba research preset

[Independent report review of the 2026-11-08 three-voice audition](minilabs/reviews/POCKET18-20261108-ALBA-AUDITION-INDEPENDENT-REVIEW.md) records the owner's **Alba** selection and closure of the **voice audition research task only**. Reported Pocket TTS 18M WSL/ffplay first chunk 55ms, stream-feed RTF 0.547 (including playback backpressure). Actual benchmark code implementing `--voice` / `--realtime-demo` and the WAV/JSON test outputs were not available for independent execution on the current branch; no physical audibility, pronunciation expert scoring, 4GiB Ollama co-location or barge-in p95 was proven. **Production Edge TTS direction remains unchanged; Gate R/T/P/Architecture and Gate E remain unapproved.**

## Current priority — feature behavior specification, not repeat pipeline smoke

**Latest owner clarification (2026-11-08):** the owner reports having **already exercised a complete STT→LLM→TTS voice pipeline**. The outstanding need is detailed **feature behavior and acceptance criteria**, not another generic pipeline/model audition. See [Feature-first Spec & Acceptance Plan](FEATURE-FIRST-SPEC-REVIEW-PLAN.md) for 11 feature packs and example positive/negative oracles, with FC-01..FC-06 prioritized (onboarding/session, authoritative turns, barge-in/echo, coaching, retry, pause/timer/reconnect).

This owner-reported smoke baseline **does not overwrite** the narrower externally reported ML-07 Edge-blocked test or establish independent physical Gate V. Reuse prior technical evidence where directly applicable; request targeted integration checks only when a feature contract is blocked. Current production target Edge TTS; research Pocket18 Alba selection does not imply provider swap. **Gate T/R/Architecture/P remain pending; Gate E not authorized.**

## Full Functional Specification v2.1 — final candidate for owner approval

The owner requested a complete feature-level spec and independent author self-reflection after clarifying that a basic full STT→LLM→TTS pipeline had already been tried. **The following review package was created; it is not yet owner-approved:**

1. [Full Functional Spec v2.1 — FINAL candidate](../documents/voice-speaking-coach-production-spec-v2.1-final-candidate.md): consolidated product rules, FC-01..FC-11 contracts, authoritative state/events, scoring/progress, Gate T targets, privacy, open technical risks and separate Gate E boundary.
2. [Feature acceptance cases v2.1](FEATURE-ACCEPTANCE-CASES-V2.1.FINAL-CANDIDATE.md): **73 feature scenarios + 6 cross-feature race scenarios**; every legacy AC-01..23 mapped. All are test definitions **NOT RUN**.
3. [Self-reflection and audit v2.1](SELF-REVIEW-V2.1.FINAL-CANDIDATE.md): explicit conflict resolution, anti-bypass review, remaining sign-off dependencies and owner approval scope.

**Authority:** prior [canonical spec v2.0.4](../documents/voice-speaking-coach-production-spec-v2.md) and append-only owner [Decision Log](../documents/DECISIONS.md) stay authoritative **until owner explicitly approves** promotion of this v2.1 candidate. Approval of functional content **does not** PASS T/R/Architecture/P or authorize Gate E; external implementation remains separately controlled.

## Owner-approved canonical v2.1 + Gate E readiness (2026-11-08)

**This is the current entrypoint, superseding older draft-status paragraphs above where they conflict.** The owner explicitly approved the Full Functional Specification **v2.1** and all **79 acceptance scenario definitions** as the official product baseline; this approval does **not** test those cases, PASS Gate T/R/Architecture/P or authorize production implementation.

- **Canonical current specification:** [Voice Coach Full Functional Spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md)
- **Canonical approved scenarios:** [FC-01..11, 73 feature + 6 cross-feature scenarios](FEATURE-ACCEPTANCE-CASES-V2.1.md) — **ALL NOT RUN**
- **Archived prior canonical:** [v2.0.4 historical version](../documents/voice-speaking-coach-production-spec-v2.0.4-archive.md)
- **Approval audit:** [owner Decision Log](../documents/DECISIONS.md); v2.1 pre-approval candidate and [author self-review](SELF-REVIEW-V2.1.FINAL-CANDIDATE.md) remain available
- **Independent Gate E readiness pack:** [Gate E Readiness Pack v1](GATE-E-READINESS-PACK.V1.md) — current disposition **NO-GO: T/R/Architecture/P missing independent review/sign-offs**
- **Implementation planning:** [E-00..E-10 DAG](IMPLEMENTATION-DAG-V2.REVIEW.md) remains draft and **blocked** until a separate owner Gate E Go/No-Go.

**Authorized work now:** documentation/spec and independent review in this workstream; external scoped isolated minilab experiments as previously approved Option A. **Not authorized:** production code execution, automatic Gate E PASS, merge/deploy, physical Gate V or release. The owner-reported complete voice pipeline is not a substitute for feature-level physical and human evaluation.

## 2026-11-09 — Gate T/R closure plan authorized; independent sign-off remains pending

The owner explicitly authorized completing **Gate T acceptance methods** and **Gate R targeted isolated minilabs**, evidence intake and independent QA/architecture/security/privacy review under already approved Functional Spec v2.1 and its 79 scenarios. No product stack re-selection or generic repeat of the owner-reported full STT→LLM→TTS smoke is required for planning.

**[Gate T/R Final Sign-off Pack v1 — evidence-intake review edition](GATE-TR-FINAL-SIGNOFF-PACK.V1.REVIEW.md)** is the one-stop source for T-01..08 method sign-off, R-01..08 research evidence review, blockers, versioned manifest and `START GATE-TR CLOSURE` external-agent kickoff. The final evidence-backed owner decision edition can only follow independent review of real artifacts; **this v1 is not a Gate T/R PASS**.

**Status:** `GATE_TR_CLOSURE_PLAN_OWNER_APPROVED` · `EXTERNAL_ISOLATED_RESEARCH_CONTINUATION_AUTHORIZED` · `GATE_T_PENDING` · `GATE_R_PENDING` · `ARCHITECTURE_PENDING` · `GATE_P_PENDING` · **`GATE_E_NOT_AUTHORIZED`**.
