# Mandatory development rules for any coding AI / contributor working on the Voice Agent

> Copy/reference this from repository `AGENTS.md`, `.github/copilot-instructions.md` or equivalent. **Source hierarchy:** Product Spec v2 → this QA Test Plan → approved ADR → code. Reviewers enforce these rules; the text alone is not a technical security boundary.

## Core constraint

The goal is **physical-device, real-time English conversation**, not an apparently working web demo. No coding agent can claim a task is done merely because a function returns 200, tests use fake tracks, the UI animates, or an LLM prints an answer. If a required test cannot be run, state **BLOCKED / NOT VERIFIED**, the exact missing environment and evidence. Do not turn unknown into success.

## Before modifying code

1. Identify affected Product Spec IDs (e.g. `VOICE-002`, `COACH-001`) and exact QA cases (e.g. `AUD-02`, `INT-01`).
2. Identify whether change impacts G0–G5, API contract, response epoch, lifecycle or privacy.
3. Establish a baseline and one failing reproduction for any reported bug, including raw event trace if possible.
4. Document which tests are synthetic/unit, automated browser and supervised real device; these evidence tiers are not interchangeable.

## Must not do

- **DO NOT** inject user text in place of actual server-received mic audio to claim real-time input works.
- **DO NOT** silence the microphone while tutor speaks to avoid echo and call it full duplex.
- **DO NOT** implement barge-in using stop-button clicks or only a final-transcript event.
- **DO NOT** claim audio cancelled by seeing a server ACK; verify last audible browser output and late chunk suppression.
- **DO NOT** use hardcoded phrases, mocked LLM/STT/TTS, a pre-recorded coach answer or injected benchmark metrics in production acceptance.
- **DO NOT** edit/remove/skip test cases or soften expected outcomes just to get a green build.
- **DO NOT** assert phoneme-level mistakes based only on transcript/G2P.
- **DO NOT** label a UI model name as a real model switch without server inference evidence.
- **DO NOT** publish real learner audio/transcripts or secrets to git/public CI; collect consented private QA evidence with expiry.
- **DO NOT** claim a release gate passed without immutable catalog hash, matching source versions and independent evidence review.

## For every change provide

```text
Requirement IDs:
QA case IDs:
Files changed:
Architecture/config flags changed:
Risk: [audio, latency, turn-taking, coaching, security, privacy]
Unit/deterministic tests: [command, result, evidence]
Browser tests: [command, result, evidence]
Real mic + speaker E2E: [device/browser/network, run_id, audio and trace references]
Negative controls: [echo/backchannel/ghost turn, what was checked]
Measured p50/p95: [raw data link, N, model, cold or warm] or NOT MEASURED
Unverified conditions / open defects:
Rollback plan:
Release gate impacted: G0 | G1 | G2 | G3 | G4 | G5
Final status: PASS | FAIL | INCONCLUSIVE (with reason)
```

## Regression protocol

When fixing a failure: preserve failing run and defect ID; add a regression case if not covered; implement; run unit/synthetic; run affected real-device scenarios; run complete cumulative gate on frozen release commit. If physical device cannot be accessed, implementation may be code-complete but **acceptance remains blocked**.

## Approval and integrity

- Test oracle changes need reviewed ADR and QA signoff, not just coding-agent discretion.
- The AI may generate a manifest template but **must not fill PASS/approval/latency measurements** without actual execution evidence.
- A reviewer must independently inspect media traces or observe the device for every critical physical-voice case.
- CI release gate must be a protected check; source branch modifications cannot silently disable it.
- RAG, embeddings or unrelated UI redesign may not replace failed real-time audio acceptance cases.
