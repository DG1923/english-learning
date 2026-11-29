# S02 `#50` — recovery test evidence and integration plan

**Issue:** `#50` "[Subtask S02] Test retry, overload, reconnect expiry and stale callbacks", parent `#29` (`S02/recovery-ui`).
**Branch / writer:** `voice-50`, sole writer of this slice. Date: 2026-11-29.
**Status:** `TIER_A_CONTRACT_VECTORS_EXECUTED__TIER_B_C_NOT_RUN__NO_RUNTIME_PASS_CLAIMED`

## 1. Scope discipline

Changed files are limited to the `#50` test and this acceptance artifact:

- `apps/web/src/features/voice/recoveryVectors.test.ts` — test-only pure fixture harness and 18 deterministic assertions.
- `docs/contracts/s02-50-recovery-test-evidence.md` — this record.

**Not touched:** shared `VoicePage.tsx`, any provider/adapter, any demo/session file, S01-owned contract or fixture, Stitch/UI shell, backend code. Those remain with the separate `#87` worker and the S01 owner. No deploy, no PR, no merge, no funded-production load, no physical/observer run, no synthetic physical claim, no raw learner audio, no credentials.

## 2. What was executed (exact commands and observed results)

All commands ran from `E:\idea\english-learning\s02-recovery-verification` on branch `voice-50`.

| # | Command | Observed result |
|---|---------|-----------------|
| 1 | `corepack pnpm install --frozen-lockfile` | `Scope: all 3 workspace projects`; lockfile up to date; `Packages: +87` (87 reused, 0 downloaded); `Done in 4.2s`. |
| 2 | `corepack pnpm --filter web run test` (baseline, before new file) | `Test Files 29 passed (29)`; `Tests 144 passed (144)`; exit 0. |
| 3 | `corepack pnpm --dir apps/web exec vitest run src/features/voice/recoveryVectors.test.ts` (first run) | RED: `18 tests / 4 failed / 14 passed`. Exposed three harness defects (double-counted explicit output events, missing `TurnAccepted` seed, terminal not fencing the active epoch). |
| 4 | Same focused command (second run) | RED: `18 tests / 2 failed / 16 passed`. Exposed recognizer-restart epoch advance and same-timestamp terminal-before-final batching. |
| 5 | Same focused command (final run) | GREEN: `Test Files 1 passed (1)`; `Tests 18 passed (18)`; exit 0. |
| 6 | `corepack pnpm --filter web run test` | `Test Files 30 passed (30)`; `Tests 162 passed (162)`; exit 0. |
| 7 | `corepack pnpm --filter web run build` | `tsc -b && vite build` succeeded; `1963 modules transformed`; `✓ built in 1.39s`. Only advisory: `livekit-client.esm` chunk >500 kB. Exit 0. |
| 8 | `corepack pnpm --filter web run test` (repeat after final type fix) | `Test Files 30 passed (30)`; `Tests 162 passed (162)`; exit 0. |
| 9 | `make check` (full repository gate) | Turbo: `4 successful, 4 total` (web:test 30 files / 162 tests, web:build OK, web:lint OK with pre-existing warnings only, shared-contracts:check OK); `uv lock --check` resolved 131 packages; backend `376 passed, 4 warnings in 77.90s`; exit 0. |

`git status --short` after verification shows exactly one untracked path: `apps/web/src/features/voice/recoveryVectors.test.ts` (plus this artifact once created). Installed `node_modules` and generated `dist/` are gitignored.

## 3. Evidence tier of the executed assertions

**Tier A — synthetic fixture / L1-L2 only.** The harness parses `docs/contracts/fixtures/s02-voice-recovery-vectors.fixture.json` at test time via a Vite `?raw` string import, so the test is driven by the actual `#47` vector text rather than a copied constant, and `tsc -b` needs no `resolveJsonModule`. It replays the fixture timeline with a pure, synchronous reducer implementing the `#37` epoch/commit rules. No browser, server, provider, LiveKit room, network, audio stream or physical device was started. These assertions prove **event ordering, epoch fencing, commit/cancel algebra and boundary invariants** only.

Fixture provenance is itself asserted: `contract_version = s02-voice-recovery-vectors/V1`, every vector still `NOT_RUN`, `case_result_policy.runtime_pass_claimed = false`, all four `OPEN_*` items still `PROPOSED__OWNER_DECISION_OPEN`, `S02-REC-03` winner still `OPEN__NOT_SELECTED_BY_THIS_FIXTURE` with `pass_claimed = false`, and `S02-REC-04` `runtime_assertion_made = false`. A fixture mutated to claim a runtime PASS therefore fails the test.

### Coverage map (all 18 assertions passed)

| Requested behavior | Contract vector / source | Assertions (tier A) |
|---|---|---|
| Retry / duplicate final | `S02-HES-01`, `S02-DUP-01/02/03`, `#37` §2 retry table | Interims never commit; `TurnAccepted` before the first `ResponseControl.start`; same-turn replay → `TurnDuplicate` with no second response/model call; same `turn_id` + different text → `TurnConflictRejected`; coaching retry uses a **new** `turn_id` and advances one epoch; stale-`stt_epoch` final → `TurnRejected`, zero model calls. |
| Overload | Protocol F-C2 (no approved capacity number) | Synthetic admission gate with a **fixture-local** capacity (not an acceptance threshold): over-capacity session → retryable `BUSY`, no session created, no response, failure retained in the denominator; retry after capacity frees uses a fresh session; silent provider swap throws; timeout/overload never becomes success. |
| Reconnect expiry boundary | `S02-REC-01/02/03/04` | 4999 ms recovery keeps the same session/active epoch 3 with no new turn; 5001 ms + `ConfirmedLost` → terminal `confirmed_disconnect`, no report, late final/PCM fenced; **exactly 5000 ms selects no winner** — harness emits `BoundaryOPEN:no_selector`, no dual ACTIVE, no PASS; same-timestamp collision resolves to `manual` under the approved precedence in three arrival orders; expiry-only completes the bounded epoch-3 turn, `end(3→4)`, visual-only report, terminal `expiry`. |
| Stale callbacks / cancel / epoch | `S02-STALE-01`, `#37` §3 | `cancel(1→2)` fences epoch 1; late epoch-1 PCM → `StaleAudioDropped`, `published=false`; new turn restarts at epoch 3; `OutputStopped` is observer-measured, not inferred from `tts.cancel()`; stale `session_epoch` callback rejected; reconnect after terminal End cannot reactivate the session. |

**Explicit non-claims:** `StaleAudioDropped` in a fixture is **not** `OutputStopped`; a cancel call or queue flush is **not** physical audible stop; a typed `BUSY` from a pure gate is **not** a measured admission result; `ReconnectRecovered` at 4999 ms in a replay is **not** a LiveKit reconnect proof. No mock PASS stands for runtime coverage.

## 4. Runtime integration test plan (NOT RUN — prerequisites below)

Each case below is a separate gate; none is authorized or executed by this slice.

1. **Retry / duplicate final (Tier B).** Prerequisite: `#23` authenticated session lands and consumes `#77` identity with an owner-bound room; default-off staging slice authorized. Inject finals through the supported app path with synthetic accounts (no real learner audio). Capture the typed ACK stream and assert exactly one `TurnAccepted` before any LLM call, `TurnDuplicate` on replay, `TurnConflictRejected` on same-`turn_id` different text, zero model calls from a stale-`stt_epoch` final, and a new `turn_id` for a coaching retry. The `#29` UI assertion "reconnect after End does not reactivate the UI" belongs to the `#87` worker; consume its reducer via the agreed contract, do not edit it here. Existing Playwright stubs (`voice-lifecycle`, `voice-model`, `voice-transport-live`) are synthetic and must **not** be relabelled as runtime proof.
2. **Overload (Tier B/ML-04).** Isolated staging only, synthetic accounts, bounded queues, safe stop and memory/CPU headroom. Inject provider throttle/timeout and session arrivals; record `session_rejected_overload`, queue depth, event-loop lag, cleanup latency and OOM count with the full attempted denominator. **No approved supported-concurrency number, queue size or failure ceiling exists** (protocol §5.1); the 10/25/50/100 × 10-turn staircase is reporting scope only. Report `CAPACITY_UNDETERMINED` unless a level is actually measured inside the envelope.
3. **Reconnect / expiry boundary (Tier B).** Requires owner resolution of `OPEN-RECONNECT-EXACT-BOUNDARY`, `OPEN-DISCONNECT-CONFIRMATION-EVENT` and `OPEN-ATOMIC-TERMINAL-TIEBREAK` in the canonical spec and `DECISIONS` before any branch can be claimed. Then inject LiveKit reconnect at 4999 / 5000 / 5001 ms with a calibrated server clock; assert exactly one outcome, no dual ACTIVE, monotonic terminal fence, no report on confirmed disconnect, and (expiry only) visual-only evidence-gated report. Physical G50 timing is a separate Tier C cohort, not inferable from these events.
4. **Stale callbacks / cancel / epoch (Tier B→C).** Requires real cancellation from `#25`/`#26`; late PCM and late finals injected after fence; `OutputStopped` measured by an independent observer. `tts.cancel()` or a queue flush is never accepted as stop proof.
5. **Physical / load (Tier C).** Gate T/R/P, Architecture ADR approval, separate Gate E Go/No-Go, exact G50-W1..W4 builds, calibrated observer and network method, and a predeclared p95 estimator. Gate 50 remains **NOT RUN / NOT PASS**.

**Blocking conditions preserved:** `Gate E NOT AUTHORIZED`; `Gate V NOT RUN`; `Gate T/R/P` pending; Architecture ADR draft awaiting owner approval; `#23`/`#25`/`#26` runtime not landed; the four `OPEN_*` items undecided; no PR or merge until Codex review. A decision log alone does not pass a gate or authorize implementation.

## 5. Completion statement for `#50`

The deliverable "Test retry, overload, reconnect expiry and stale callbacks" is satisfied at the **deterministic contract-vector level**: 18 executable assertions run under the repository's own web test command and pass, with the full web suite (162 tests) and build green. Runtime coverage for the same behaviors is **not** claimed; it remains a planned, dependency-gated Tier B/C effort recorded above. Record this result and its remaining dependencies in `#29` when the parent worker integrates the UI slice — no gate status changes here.
