# 07 · Few-shot prompts and examples for sub-agents

> Copy examples into prompts only after replacing placeholders. Each pair teaches **what not to do** and **what proof is required**. Do not treat sample outputs as empirical proof.

## FS-01 — Spec agent

**USER**: “Voice tutor trò chuyện chủ đề London, tôi có thể ngắt lời khi tutor nói.”

**BAD OUTPUT**: “Make conversation feel natural. Done when frontend builds.”

**GOOD OUTPUT**:

```md
FR-01: learner can interrupt tutor audio with a new spoken utterance.
FR-02: prevent speaker echo from becoming user speech.
AC-01: on real supported browser/mic/speaker, speech during tutor audio
       stops active audio and becomes next user turn.
AC-02: with tutor audio playback but no learner speech, zero false user turns
       in the declared negative test protocol.
OPEN: exact maximum audio-stop delay requires product owner approval.
Out of scope: multi-topic dynamic lessons, RAG, phoneme-level scoring.
```

**LESSON**: measurable user behavior, boundaries and `[OPEN]` are visible.

## FS-02 — QA / acceptance agent

**BAD**: one mocked unit test that `interrupt()` called suffices for full-duplex acceptance.

**GOOD**:

```md
SC-01 [physical E2E / blocking]: learner interrupts tutor, plays audio stops,
  new transcript reaches correct session and next reply follows.
SC-02 [negative physical E2E / blocking]: agent audio only, no learner speech,
  does not generate user turn.
SC-03 [browser + physical E2E]: clean restart, 5 consecutive turns, no stale session.
SC-04 [performance / blocking if approved]: >=20 warm turns/model,
  speech-end -> first audible audio; report raw series and p50/p95.
```

**LESSON**: negative tests and real-world test layer are explicit.

## FS-03 — Reuse/research agent

**BAD**: “Custom code is most flexible. Build own VAD.”

**GOOD**:

```md
First inspect `VoicePage.tsx`, current lockfile, installed LiveKit SDK source,
then official LiveKit docs for text/audio interruption. Compare:
A existing text path with controlled interruption and echo guard;
B supported server-audio VAD/turn detection;
C custom VAD as last resort.
Each candidate: API compatibility, complexity, latency, privacy, license.
Decision PENDING_SPIKE until real mic test shows whether A can work.
```

**LESSON**: no coding from assumptions; primary source + reuse matrix.

## FS-04 — Planner agent

**BAD**: “Task: finish everything, priority high; success when green.”

**GOOD**:

```text
T-01 Reproduce SC-01 as RED (baseline)
T-02 Compare candidate A/B via thin spike (depends T-01; research artifact)
T-03 Implement selected option behind tests (depends T-02)
T-04 Echo safety + session recovery regression (depends T-03)
T-05 Real mic/browser/Tailscale + metric evidence (depends T-04)
No parallel T-03/T-04 if same client files.
```

**LESSON**: DAG and verification per ticket; spikes resolved before commitment.

## FS-05 — Builder agent (Superpowers)

**BAD**: “Deleted failing SC-01 to stabilize tests; renamed expectation; all green.”

**GOOD**:

```md
READ: approved spec + SC-01 + reuse decision.
RED: `SC-01` fails because transcript is dropped while tutor speaks; captured log.
GREEN: minimal implementation for chosen solution, no contract edits.
GATE: lint/type/unit/integration/browser, collect command exits.
REVIEW: send git diff + proof to fresh-context pstack reviewer.
STATUS: VERIFYING until physical acceptance is observed.
```

**LESSON**: code is intermediate output, not final acceptance.

## FS-06 — Independent reviewer

**BAD**: “The code looks reasonable; pass.”

**GOOD**:

```md
AC-01 must-fix: interrupted learner utterance absent from server event log.
AC-02 risk: echo can create ghost turn under loudspeaker.
Code quality: acceptable; product verdict FAIL.
Required repair: bind real learner turn to interruption; re-run SC-01/SC-02.
No change to approved acceptance expectation without owner signoff.
```

**LESSON**: product verdict overrides superficial CI success.

## FS-07 — PR evidence agent

**BAD**: “All scenarios passed” with no SHA, environment, results.

**GOOD**:

```md
Feature: VOICE-001
SHA: <actual SHA from git>
AC/SC matrix: SC-01 NOT RUN (mic unavailable) -> BLOCKED
Unit/integration: PASS (exact commands and output links)
Physical E2E: NOT RUN
Independent review: pending
Decision: PR_NOT_READY; owner must arrange target hardware run
```

**LESSON**: fail closed and report blockers precisely.

## FS-08 — Negative example for skill conflict

**BAD**: pstack `/ps-dormammu` spawns phase builder and that builder triggers independent Superpowers `subagent-driven-development` over all pstack phases: duplicate scheduling and concurrent writes.

**GOOD**: pstack owns DAG; builder can use Superpowers `test-driven-development`, `systematic-debugging`, `verification-before-completion` and read-only research specialist. Any delegated task limited to assigned `Surface`; conductor is single owner.

## FS-09 — Research skill is not runtime solution

**BAD**: “We installed find-skills; now our app has a speech interrupt component.”

**GOOD**: “find-skills equips our coding agent to locate expertise. Need **separate** source/API evaluation for LiveKit and installed dependencies to choose code-level reuse.”
