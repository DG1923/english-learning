# S02 `#50` — recovery test evidence and integration plan

**Issue:** `#50` "[Subtask S02] Test retry, overload, reconnect expiry and stale callbacks", parent `#29` (`S02/recovery-ui`).
**Branch / writer:** `voice-50`, sole writer of this slice. Starting SHA `1d339d1`; date 2026-11-29.
**Status:** `TIER_A_CONTRACT_VECTORS_EXECUTED__TIER_B_C_NOT_RUN__NO_RUNTIME_PASS_CLAIMED`

## 1. Scope discipline

Changed files in this slice are limited to:

- `apps/web/src/features/voice/recoveryVectors.test.ts` — test-only pure fixture harness and 21 deterministic assertions.
- `docs/contracts/s02-50-recovery-test-evidence.md` — this record.

**Not touched:** shared `VoicePage.tsx`, any provider/adapter, any demo/session file, S01-owned contract or fixture, Stitch/UI shell, backend code. Those remain with the separate `#87` worker and the S01 owner. No deploy, no PR, no merge, no funded-production load, no physical/observer run, no synthetic physical claim, no raw learner audio, no credentials.

## 2. What was executed (exact commands and observed results)

All commands ran from `E:\idea\english-learning\s02-recovery-verification` on branch `voice-50`.

### 2.1 Earlier Layer 2 (commit `1d339d1`)

| Command | Observed result |
|---|---|
| `corepack pnpm install --frozen-lockfile` | `Scope: all 3 workspace projects`; `Packages: +87` (87 reused, 0 downloaded); `Done in 4.2s`. |
| `corepack pnpm --filter web run test` (baseline) | 29 files / 144 tests passed. |
| `corepack pnpm --dir apps/web exec vitest run src/features/voice/recoveryVectors.test.ts` | RED 4 failed / 14 passed, then RED 2 failed / 16 passed, then GREEN 18/18 while developing the first harness. |
| `corepack pnpm --filter web run test` / `corepack pnpm --filter web run build` | 30 files / 162 tests passed; build OK in 1.39 s. |
| `make check` | Turbo 4/4; `uv lock --check` resolved 131 packages; backend `376 passed`; exit 0. |

**Acceptance was held** because that harness branched on fixture `expect` fields (e.g. `expect.text_differs_from_first`) to decide duplicate-vs-conflict outcomes, covered only one hesitation parameter and omitted `S02-HES-02`, and treated the exact-5 s tie-break and `OutputStopped` as if they were decided.

### 2.2 Rework (current HEAD candidate)

| # | Command | Observed result |
|---|---------|-----------------|
| 1 | `corepack pnpm --dir apps/web exec vitest run src/features/voice/recoveryVectors.test.ts` | GREEN: `Test Files 1 passed (1)`; `Tests 21 passed (21)`; exit 0. |
| 2 | Mutation check: flip `e.final_text === s.committed.get(turnId)` to `!==`, rerun the same focused command | RED: `Tests 2 failed | 19 passed (21)` — exactly the duplicate and conflict tests failed, proving the decision comes from independently supplied `final_text`, not from a fixture expectation. Change reverted. |
| 3 | Same focused command after revert | GREEN: `Tests 21 passed (21)`; exit 0. |
| 4 | `corepack pnpm --filter web run test` | `Test Files 30 passed (30)`; `Tests 165 passed (165)`; exit 0. |
| 5 | `corepack pnpm --filter web run build` | `tsc -b && vite build` OK; 1963 modules; `✓ built in 1.21s`; only advisory chunk-size warning. |
| 6 | `git diff --check; git diff --stat; git status --short` | No whitespace errors; one intended modified file (`recoveryVectors.test.ts`); no stray artifacts. |
| 7 | `make check` (full gate, after rework) | Turbo `4 successful, 4 total` (web:test 30 files / 165 tests, web:build OK, web:lint OK with pre-existing warnings only, shared-contracts:check OK); `uv lock --check` resolved 131 packages; backend `376 passed, 3 warnings in 42.67s`; exit 0. |

The turbo cache dir created by step 7 was removed; no generated artifact is staged.

## 3. Independence and evidence tier

**Tier A — synthetic fixture / L1-L2 only.** Both fixtures are parsed at test time from `docs/contracts/fixtures/` via Vite `?raw` string imports (`tsc -b` needs no `resolveJsonModule`; no fixture edited). The state machine **never reads an `expect` field** to decide an outcome: duplicate vs conflict is derived by comparing independently authored `final_text` values; stale finals from `stt_epoch`/`session_epoch` inputs; stale PCM from `response_epoch`; hesitation behavior from `text_segment_id`/`at_ms` inputs; precedence from event type; and owner denial from the `#37` synthetic ownership map. Fixture `expect` fields are used only as cross-check oracles or, for `OutputStopped`, as metadata classification. `git diff --check` is clean.

No browser, server, provider, LiveKit room, network, audio stream or physical device was started. These assertions prove **event ordering, epoch fencing, commit/cancel algebra and determined boundary classification** only.

Provenance is asserted: `#47` `contract_version = s02-voice-recovery-vectors/V1`, all vectors `NOT_RUN`, `runtime_pass_claimed = false`, four `OPEN_*` items still `PROPOSED__OWNER_DECISION_OPEN`; `#37` `contract_version = s01-session-turn/V1`, `initial_response_epoch = 0`, and `T5_PLANNED_DENIALS` supplies independent principal/session/room inputs. A fixture mutated to claim a runtime PASS fails the test.

### Coverage map (21 assertions passed)

| Requested behavior | Independent inputs | Assertions (tier A) |
|---|---|---|
| Hesitation (`S02-HES-01@500ms`, `@1100ms`, `S02-HES-02`) | gap values `[500, 1100]` from `parameters.hesitation_gap_ms`; authored `SttInterim(seg-a/seg-b, at_ms=gap)`, one authored final with `text_class=word_search_hesitation` | Both gap runs emit only interims (0 commits, 0 model calls, 0 responses) until one final commits once; word-search final is one turn, no coach-minted `turn_id`, no forced completion. |
| Retry / duplicate final (`S02-DUP-01/02/03`, `#37` §2) | authored finals with equal and different `final_text`, new `turn_id`, `stt_epoch` 2→1 | Same text → `TurnDuplicate` with no second response/model call; different text → `TurnConflictRejected`; coaching retry uses a new `turn_id` and advances the epoch by one; stale recognizer final rejected with one model call total; reconnect/new final after manual End cannot reactivate a terminal session. |
| Overload (protocol F-C2, no approved capacity) | explicit `admissionLimit=1`, arrival IDs, provider labels from supplied product inputs, explicit `swapAuthorized` flag | Over-capacity arrival → retryable `BUSY`, no session created, failure retained; retry after capacity frees; silent provider swap throws; fallback only with explicit authorization. |
| Determined boundaries (`S02-REC-01/02/04`) | fixture timeline `at_ms` 0 / 4999 / 5001 / four 5000-ms inputs; authored `end(3→4)`, `ReportReady`, late PCM | 4999 ms recovery keeps session and active epoch 3 with no new turn; 5001 ms + `ConfirmedLost` → terminal `confirmed_disconnect`, no report, late final/PCM fenced; approved precedence selects `manual` in three arrival orders; expiry-only completes bounded epoch-3 turn, `end(3→4)`, visual-only report, terminal expiry. |
| Stale callbacks / cancel / epoch (`S02-STALE-01`) | authored `cancel(1→2)`, `pcm(epoch=1)`, `final(session_epoch=0)`, observer event | Cancel fences epoch 1; late epoch-1 chunk dropped (`published=false`, reason `epoch_not_current`); new turn restarts at 3; `OutputStopped` is **observer metadata only** — cancel alone does not set the observer flag and the observer event changes no epoch/commit state; stale `session_epoch` callback rejected. |
| Owner/room non-transfer (`#37` `T5_PLANNED_DENIALS`) | `principal=own-s01-b`, `uses=[sess-s01-0001, room-s01-0001]`, `#37` `synthetic_ids` | Foreign principal denied with the contract's `404` and no join; the declared owner is allowed on the same session/room. |
| Unresolved boundary (`S02-REC-03`) | two competing candidates both stamped 5000 ms | **No replay and no selected winner asserted.** Only fixture metadata is checked: winner `OPEN__NOT_SELECTED_BY_THIS_FIXTURE`, selection `PROPOSED__OWNER_DECISION_OPEN`, `pass_claimed=false`, `dual_active_session=false`, `open_item_refs` contain `OPEN-RECONNECT-EXACT-BOUNDARY`. |

**Explicit non-claims:** `StaleAudioDropped` is **not** `OutputStopped`; a cancel call or queue flush is **not** physical audible stop; `OutputStopped` metadata is not a state transition or a proof; a typed `BUSY` from a pure oracle is **not** a measured admission result; `ReconnectRecovered` at 4999 ms in a replay is **not** a LiveKit reconnect proof; the exact-5 s outcome is **unresolved**, not a PASS. No mock PASS stands for runtime coverage.

## 4. Remaining runtime integration handles (NOT RUN)

1. **Retry / duplicate final (Tier B).** Prerequisite: `#23` authenticated session consuming `#77` identity with an owner-bound room; authorized default-off staging. Inject finals through the supported app path with synthetic accounts (no real learner audio); capture the typed ACK stream and assert one `TurnAccepted` before any LLM call, `TurnDuplicate` on replay, `TurnConflictRejected` on same-`turn_id` different text, zero model calls from a stale-`stt_epoch` final, and a new `turn_id` for a coaching retry. The `#29` UI assertion "reconnect after End does not reactivate the UI" belongs to the `#87` worker; consume its reducer by contract, do not edit it here. Existing Playwright stubs (`voice-lifecycle`, `voice-model`, `voice-transport-live`) are synthetic and must not be relabelled runtime proof.
2. **Overload (Tier B/ML-04).** Isolated staging, synthetic accounts, bounded queues, safe stop, memory/CPU headroom; inject throttle/timeout and arrivals; record `session_rejected_overload`, queue depth, event-loop lag, cleanup latency and OOM counts with the full attempted denominator. No approved supported-concurrency number, queue limit, failure ceiling or timeout budget exists; 10/25/50/100 × 10 turns is reporting scope only; otherwise report `CAPACITY_UNDETERMINED`.
3. **Reconnect / expiry (Tier B).** Requires owner resolution of `OPEN-RECONNECT-EXACT-BOUNDARY`, `OPEN-DISCONNECT-CONFIRMATION-EVENT` and `OPEN-ATOMIC-TERMINAL-TIEBREAK` in the canonical spec and `DECISIONS` before a branch can be claimed. Then inject LiveKit reconnect at 4999 / 5000 / 5001 ms with a calibrated server clock; assert exactly one outcome, no dual ACTIVE, monotonic fence, no report on confirmed disconnect, visual-only evidence-gated report on expiry only.
4. **Stale callbacks / cancel / epoch (Tier B→C).** Requires real cancellation from `#25`/`#26`; late PCM and finals injected after fence; `OutputStopped` measured by an independent observer. `tts.cancel()` or a queue flush is never stop proof.
5. **Owner/room non-transfer (Tier B).** Requires a live session/join route and verified identity (`#23`/`#77`); assert foreign principal gets an owner-scoped denial with no join token and no metadata leak. The contract vector above is not authorization or runtime evidence.
6. **Physical / load (Tier C).** Gate T/R/P, Architecture ADR approval, separate Gate E Go/No-Go, exact G50-W1..W4 builds, calibrated observer/network method and predeclared p95 estimator. Gate 50 remains **NOT RUN / NOT PASS**.

**Unresolved contracts preserved:** `OPEN-RECONNECT-EXACT-BOUNDARY`, `OPEN-DISCONNECT-CONFIRMATION-EVENT`, `OPEN-ATOMIC-TERMINAL-TIEBREAK`, `OPEN-PAUSE-INFLIGHT-AUDIO`; disconnect debounce/cleanup timing; admission limits and queue/timeout budgets; p95 estimator; first-audible clock handshake; and the partial-transcript policy after confirmed disconnect. Blocking gates: `Gate E NOT AUTHORIZED`, `Gate V NOT RUN`, `Gate T/R/P` pending, Architecture ADR awaiting owner approval; no PR or merge until Codex review. Product inputs used only as labels in this test are **Gemma 4 primary, Qwen 10 s timeout fallback, Pocket 7M**; no provider/stack decision or runtime call is made here.

## 5. Completion statement for `#50`

"Test retry, overload, reconnect expiry and stale callbacks" is satisfied at the **deterministic contract-vector level**: 21 executable assertions run under the repository's web test command and pass, with the full web suite at 165 tests, `make check` green and `git diff --check` clean. Decisions are derived from independent event inputs, both hesitation parameter runs and `S02-HES-02` are covered, `#37` T5 supplies the owner/room vector, the resolved boundaries are asserted, and the 5-s tie-break plus `OutputStopped` are correctly left unresolved/metadata-only. Runtime coverage is **not** claimed; it remains the dependency-gated Tier B/C effort above. Record this result and its remaining dependencies in `#29` when the parent worker integrates the UI slice — no gate status changes here.
