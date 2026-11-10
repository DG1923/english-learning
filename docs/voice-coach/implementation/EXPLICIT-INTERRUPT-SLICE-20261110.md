# Voice Coach v2.1 — FC-03 Explicit Interrupt Control Slice

**Date:** 2026-11-10  
**Branch:** `implementation/voice-coach-interrupt-control-v21-20261110`  
**Stacked on:** draft PR #17 → #16 → #15  
**Review state:** `DRAFT_IMPLEMENTATION__L1_MIRROR_ONLY__NO_MERGE_OR_DEPLOY`

## Scope and precise product claim

Adds a **learner-initiated button press** to stop the current tutor utterance, with immediate **local browser audio pause/mute**, owner-verified LiveKit interruption request and **separate agent processing ACK**. It is a safe, testable foundation for FC-03 cancellation control, **not hands-free automatic speech barge-in, physical stop measurement or Chrome microphone echo separation**. Owner-approved FC-03 requires genuine human speech interruption and safe behavior with both headset and laptop speaker/mic; those P0 requirements remain **OPEN/BLOCKED** until Gate R and physical QA.

## Source changes

| Area | Implemented behavior |
|---|---|
| `domain/voice/explicit_interrupt.py` | `voice.interrupt.v1` request is parsed strictly (session, bounded nonce, only `explicit_control`); sender identity **from LiveKit SDK** must match trusted owner. In-flight and replayed requests cannot cancel twice; unrecognized `human_intent_confirmed` / `physical_audio_stopped` claims rejected. |
| `backend/scripts/livekit_agent.py` | Agent receives only owner-authorized interrupt packets, uses pinned SDK API candidate `await session.interrupt(force=True)`, then publishes targeted `voice.interrupt.ack.v1` with `processed/no_active_speech/failed`. This ACK means **SDK cancellation processed** only. No fabricated "physically silent" event. |
| `domain/voice/livekit_turn_gate.py` | `cancel_current()` fences the previous response epoch and clears pending turn; stale `turn_complete` is not sent after a canceled reply. |
| `web/lib/speech/explicitInterrupt.ts` | Typed request and strict nonce/session/agent-origin ACK parser. |
| `web/features/voice/VoicePage.tsx` | A visible **Stop coach & speak** button while tutor is speaking. Browser audio element is muted and paused immediately; recognition is suspended until valid agent cancellation ACK. On confirmed SDK processing, old pending turn/timeouts are cleared and Chrome recognition resumes. Missing/failed ACK leaves audio muted and shows an explicit unconfirmed state. New accepted turn can reenable tutor audio, not old turn. Old captions are ignored while muted. |
| `backend/tests/test_explicit_interrupt.py`, `backend/tests/test_livekit_turn_gate.py`, `web/lib/speech/explicitInterrupt.test.ts`, `web/e2e/voice-livekit.e2e.ts` | L1 admission/negative tests and new **synthetic** Playwright scenario of local mute, forged ACK rejection and agent ACK recovery. |

## SDK research basis (not physical evidence)

LiveKit Python `AgentSession.interrupt(force=True)` returns an awaitable future that completes after the interruption has been processed. The SpeechHandle API exposes `done()`. Documentation:
- https://docs.livekit.io/reference/python/livekit/agents/voice/
- https://docs.livekit.io/agents/logic/turns/
- https://docs.livekit.io/reference/client-sdk-js/classes/RemoteParticipant.html

Actual exact pinned JS/Python integration, cancel queue behavior and browser acoustic stop latency **have not been run**. A successful SDK future is distinct from physically audible stop; no p95 ≤500ms or ≥95% claim is made.

## Verification ledger — executed versus unexecuted

**Executed on standalone mirrors manually reconstructed from committed logic in the available container (NOT installed repo):**

```text
python -m py_compile explicit_interrupt.py
python -m pytest -q test_explicit_interrupt.py
18 passed in 0.06s  # includes 12 parametric negative cases

tsc explicitInterrupt.ts --noEmit --strict --skipLibCheck --target es2023 --lib es2023,dom --module esnext --erasableSyntaxOnly true
node --experimental-transform-types --test explicitInterrupt.node.test.mjs
6 tests passed, 0 failed  # mirror test cases
```

**Not executed against actual GitHub branch:** FastAPI full backend tests, real repo Vitest/React build, updated Playwright test (mocked room even when executed), `make check`/CI, actual LiveKit ACK, real mic/speaker acoustic tests, vendor terms, 4GiB profile, 79 functional scenarios and Gate V.

**Evidence status:** `L1_STANDALONE_MIRROR_PASS`; `REPO_CI_NOT_RUN`; `LIVEKIT_L2_NOT_RUN`; `ACOUSTIC_L3_NOT_RUN`. Do not claim FC-03 PASS.

## Hard blockers, known risks and next checks

- **P0 real hands-free FC-03 gap:** Chrome STT currently drops finals while tutor speaks; this button is a manual fallback, not proof of human speech interruption or echo classification. Confirmed acoustic candidate policy and independent 160-trial GT-03 matrix remain required.
- **Old PCM vs new response:** client un-mutes on a new accepted turn. Actual LiveKit queue draining and whether old audio reappears must be tested, fenced with response epochs and corrected before production. Caption lineage is still not strongly bound to a response epoch.
- **Owner identity:** inherited `ctx.job.metadata` owner matching from PR #17 has NOT been validated under actual token dispatch and SDK versions. Production-authenticated token issuer/room ownership remains incomplete; the dev-only token route must stay fail-closed.
- **Session reducer integration:** backend explicit interruption currently fences per-agent-job pending text turn, not a persistent authenticated server session. Initial greeting handle and all queued audio paths need real SDK validation; pause/end/disconnect priority tests remain open.
- **Latency and safety:** immediate local DOM pause/mute was only implemented, not physically measured. `agent_state`, `SpeechHandle.done()`, old packet race, SDK cancel error and reconnect need independent negative E2E.
- **Stack stays fixed:** Chrome Web Speech, LiveKit, Ollama fixed Qwen 2.5 0.5B, Edge TTS production direction; existing worker still uses legacy Pocket/llama.cpp path, **not migrated** by this PR.

**Merge/authorization rule:** keep draft; run actual repository test suite and independent code/security review, complete Gate T/R/Architecture/P and an explicit owner Gate E decision before any production merge/deploy. No release approval inferred from a synthetic demo.

**Verdict:** `FC03_MANUAL_INTERRUPT_SAFETY_SLICE_IMPLEMENTED__HANDSFREE_ECHO_AND_PHYSICAL_PROOF_OPEN`.
