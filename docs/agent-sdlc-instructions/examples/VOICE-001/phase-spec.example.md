# Example phase spec: 01 — Real barge-in (FOR ADAPTATION, NOT APPROVED)

Status: DRAFT (owner must review)
Depends on: none
Surface: `web/src/voice/**`, `backend/voice/**`, `tests/voice/**` (replace with real repo paths)
Review: full (real-time media + privacy surface)
Complexity: hard

## Product outcome
During TTS playback user can interrupt by speaking, resulting in a new learner turn with no ghost turns from speaker echo.

## Baseline
Design notes: browser recognizer transcript suppressed when `agentSpeaking`; actual current code and browser path MUST be re-verified during preflight.

## Requirements and acceptance
- FR-01: allow real user interruption during tutor speech.
- AC-01 (FR-01; SC-01): active tutor audio stops on learner speech and learner transcript reaches same live conversation and receives a reply; only real supported mic/speaker E2E counts.
- FR-02: guard against echo false positives.
- AC-02 (FR-02; SC-02): no ghost learner turn under declared speaker/headphone setup and scenario duration; if unsupported, owner must approve support limitation explicitly.
- FR-03: session state remains valid after interrupt.
- AC-03 (FR-03; SC-03): next tutor turn concludes and browser resumes listening; five turns can complete.
- NFR-01: collect at least 20 warm E2E turns/model for speech-end->first-audio on declared target; proposed target p50<=1.0s/p95<=1.5s awaiting owner approval.

## Open decisions
- [OPEN: Decide accepted real barge-in stop latency threshold and timestamp instrumentation.]
- [OPEN: Headphones-only vs loudspeaker with echo cancellation as supported setup.]
- [OPEN-SPIKE: Verify whether existing LiveKit text-input path can support reliable barge-in under browser STT conditions.]

## Out of scope
RAG, multi-topic generation, user profile, phoneme-level diagnosis, wholesale backend rewrite.

## Source docs
Acceptance example: `examples/VOICE-001/acceptance.example.md`; reuse: `examples/VOICE-001/reuse-decision.example.md`; tasks: `examples/VOICE-001/tickets.example.md`.
