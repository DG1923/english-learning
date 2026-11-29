# Agent SDLC vNext — documentation and historical-source policy (DRAFT)

## Authority & lifecycle
Owner-approved external Blueprint -> repository product synchronization -> Gate T acceptance -> Gate R research/reuse -> Gate P task DAG -> separate architecture approval -> Gate E (only when authorized) -> Gate V physical QA -> separate release approval.

A prior source saying "Gate A complete" is a **historical status claim** and cannot silently override the latest Blueprint's still-open blocking details. Explicit approvals apply only to their exact named scope.

## Required change controls
- **WIP=1**. Planning docs can be committed now. No product code, merge, deploy, release or broad refactoring without a distinct approval.
- Any requirement adjustment must reference owner decision and include acceptance/test impact; append to Decision Log; never rewrite prior approvals.
- Every architecture technology claim is labeled `OWNER_SELECTED`, `SOURCE_OBSERVED`, `SPIKE_VERIFIED`, `PROPOSED`, `PENDING`, or `BLOCKED`.
- Gate T must specify independent oracle, denominator, execution layer, physical evidence and pass/fail. Mocks never count as real mic/audio.
- Gate R must document repo search, dependencies, official API docs and a reasoned reuse/rejection decision BEFORE custom voice code.
- No raw learner audio persisted in production or QA artifacts; use safe telemetry and observer-signed attestations.
- Each ticket requires requirements, AC, dependencies, expected failing test, verification and rollback. Production verification: `make check` + required physical/audio validation, on exact commit SHA.
- Release requires separate owner sign-off after full evidence; no automatic PASS of Gates T/R/P/architecture/E/V.

## Legacy-doc cleanup
Removed two **superseded design proposal** files from the working branch (recoverable from Git history):
- `docs/superpowers/specs/2026-10-17-voice-agent-mvp-architecture-design.md`: explicitly excluded LiveKit and encoded obsolete VPS/feature assumptions.
- `docs/superpowers/specs/2026-11-04-single-topic-web-voice-tutor-design.md`: superseded single-topic PocketTTS/browser-final-transcript design.

Other historical research, acceptance, QA datasets and decision logs are **retained** for audit and may be internally stale; do not remove them without verified replacement/coverage and dependency-link review. Legacy links to removed proposal files are historical pointers, not current design authorities. Before future cleanup, grep inbound links and migrate any still-used references.

## Implementation state
Changes under `docs/voice-coach` and root `AGENTS.md` are planning/process work only. No runtime tests executed by this documentation update. Repo code is not claimed to have been migrated to Ollama / Edge TTS.

## Workstream separation (owner direction 2026-11-08)

This ChatGPT branch workstream is **spec planner / minilab evidence reviewer / independent external implementation reviewer** only. External implementers own all product code, RED/GREEN runs, application integration and physical testing when separately authorized. Review artifacts here must include exact PR/head SHA, source/AC references, independently obtained logs and explicit `REVIEW_ACCEPTED_FOR_SCOPE|CHANGES_REQUESTED|BLOCKED_MISSING_EVIDENCE|REJECTED`. Reviewer does not merge/deploy/fix source code or assume gates are passed. [Handoff workflow](MINILAB-TO-SPEC-REVIEW-HANDOFF.md) is the detailed role contract.
