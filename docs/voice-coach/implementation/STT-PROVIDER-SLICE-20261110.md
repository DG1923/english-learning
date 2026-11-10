# Voice Coach v2.1 — FC-02 Chrome STT provider implementation slice

**Date:** 2026-11-10  
**Branch:** `implementation/voice-coach-stt-provider-v21-20261110`  
**Stacked on:** `implementation/voice-coach-foundation-v21-20261110` (draft PR #15)  
**Review state:** `DRAFT_IMPLEMENTATION__NO_MERGE__NO_DEPLOY__NO_GATE_PASS`.

## Implemented

- `apps/web/src/lib/speech/sttProvider.ts`: `SttProvider` contract + Chrome `SpeechRecognition` adapter. Emits typed interim/final/error/end events with a monotonically increasing recognizer epoch, one `turnId` per final result index and current epoch, and exactly-once delivery within each epoch.
- Aborted recognizer callbacks and old `onend`/`onerror` are ignored after a restart. Callback-triggered abort in the middle of an event fences subsequent results. Unsupported/start-failed paths do **not** return a false success.
- `apps/web/src/features/voice/VoicePage.tsx`: routes browser recognition through one persistent provider instance across restarts, displays ephemeral interim captions (not persisted or committed) and reveals provider start/errors truthfully. Legacy browser final → LiveKit text path otherwise unchanged.
- `apps/web/src/lib/speech/sttProvider.test.ts`: 10 Vitest cases for runtime state, final dedup, stale callbacks, error/status, stop and reentrant abort.

## Verification performed — precise scope

A separate **locally reconstructed TypeScript mirror** of the provider was checked on this environment (repository clone unavailable due to GitHub DNS):

```sh
tsc sttProvider.ts --noEmit --strict --skipLibCheck --target es2023 --lib es2023,dom --module esnext --erasableSyntaxOnly true
node --experimental-transform-types --test sttProvider.node.test.mjs
# typecheck passed
# 10/10 node:test passed
```


**Additional static check:** initial mirror review uncovered a class constructor parameter property incompatible with the repo's `erasableSyntaxOnly` compiler setting; the branch source was corrected and the mirror rechecked with `--erasableSyntaxOnly true`. The mirror typecheck and all 10 Node tests passed after that fix. This does **not** constitute a repo-wide TypeScript build.

This is a **module-logic L1 mirror check**. The actual repo Vitest file, React `VoicePage` compilation, full `pnpm` check, `make check`, CI, real Chrome microphone and LiveKit/Edge end-to-end paths remain **NOT RUN**. Do not report this as `GATE_T_PASS`, `GATE_R_PASS` or physical audio evidence.

## Explicit gaps and must-fix before production readiness

1. **App-level TurnAccepted ACK:** LiveKit `sendText` resolves at transport level only. No authenticated server ACK/idempotent handler was added in this slice; provider `turnId` must be correlated to a separately authorized server session and not accepted as a trustworthy owner claim.
2. **Barge-in/echo:** existing `VoicePage` still suppresses overlapping finals under the legacy agent-speaking grace heuristic. This is intentionally NOT claimed as full duplex; actual echo-vs-human-intent and cancellation require pinned SDK research and independent physical QA.
3. **Backend:** actual session reducer from draft PR #15 is not yet wired to a secured FastAPI/LiveKit session service; legacy token dev route remains disabled by default from #15.
4. **Runtime:** selected Ollama Qwen2.5 0.5B and Edge TTS production path, streaming decode, terms, 4GiB limits, 5s disconnect physical method and scoring are still separately pending.
5. **Approval:** this is a draft implementation artifact, *not* permission to merge/deploy. Gate T/R/ADR/P and separate production Gate E approval remain pending in the formal Decision Log.

**Exit for independent review:** run project `pnpm --dir apps/web test` / `pnpm --dir apps/web build` and full `make check` against the actual head SHA; inspect event lifecycle with Chrome real STT, record all failures. PR must stay draft until accepted by reviewer and authorized workflow.
