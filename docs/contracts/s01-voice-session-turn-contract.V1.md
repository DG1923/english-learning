# S01 `#37` — Voice session/turn contract V1 (planning only)

**Status:** `PLANNING_ONLY__CONTRACT_PROPOSAL_V1` · branch `voice-23` · 2026-11-29.
**Scope:** Story S01 "Authenticated voice session contract" (`#23`); subtask `#37` "Freeze session/turn IDs and status/error schema". Consumer: S02 `#28` deterministic turn/epoch fixtures.
**Not:** an owner decision, a spec amendment, a product/stack/scope change, an implementation or staging authorization, a Gate PASS, or a release. **No PR or merge until Codex reviews.**
**Gate labels:** `GATE_T_PENDING` · `GATE_R_PENDING` · `GATE_P_PENDING` · `ARCHITECTURE_ADR_DRAFT__OWNER_APPROVAL_REQUIRED` · `GATE_E_NOT_AUTHORIZED` · `GATE_V_NOT_RUN`.
**Boundary:** docs plus one synthetic fixture. No code, no server calls, no benchmark, no credentials/secrets, no runtime or staging behavior.

## 1. Authority and non-duplication

This V1 is a **projection**, not a second source of truth. It freezes only the internal envelope, ID algebra, event vocabulary and deterministic trace order that `#23/#37` must hand to `#28`.

| Existing record | What it owns (authoritative) | What this V1 does **not** redefine |
|---|---|---|
| [Canonical Functional Spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md) §3–5 (FC-02/03/06/09/10) | Owner-approved behavior, identity envelope, event classes, trace fields, invariants | Product behavior, timer/precedence rules, scopes |
| [Flows/state v2](../voice-coach/FLOWS-STATE-V2.REVIEW.md) | Session state model, orthogonal dimensions, transition decision table | State machine or terminal ordering |
| [Architecture v2](../voice-coach/ARCHITECTURE-V2.REVIEW.md) §3 | `CanonicalTurn`, `TurnAck`, `ResponseControl`, STT event types, port semantics | SDK binding, transport choice, port design |
| [S01 `#72` shared identity](s72-shared-identity-prerequisite.DRAFT.md) | Verified-principal prerequisite, fail-closed rules, credential options A/B/C | Credential transport or issuer choice (OPEN there, §8) |
| [S04 `#61` review contract](s04-review.md) §1–2 | `(verified_owner, idempotency_key)` scope, non-disclosing owner-scoped `404` | Idempotency retention or review-domain rules |
| [Gemma/Pocket readiness draft](../../../docs/voice-coach/GEMMA-VOICE-PRODUCTION-READINESS.DRAFT.md) (root worktree) | Separate general-assistant lab evidence and its limits | Production stack or capacity claims (see §7) |

Owner-approved values are copied, not re-decided. Anything OPEN or divergent is listed in §6.

## 2. Identity and ID algebra (independent of credential transport)

A verified principal is the *input*. Its transport (OIDC / signed gateway / app-managed credential) is an unresolved owner choice in `#72` §8; this contract does not wait for it and assumes neither bearer nor cookie.

| Field | Rule |
|---|---|
| `owner_id` | Server-internal, derived once from a verified `(iss, sub)` mapping. Never read from request text. Same internal owner is used by S01 sessions and S04 review. |
| `session_id` | Opaque, server-minted, bound to `owner_id` at creation. Client cannot choose it. Caller-supplied `user_id`/`owner`/`subject`/`account_id`/`room` are rejected `422` and never seed ownership. Two owners never share a session or room. |
| `session_epoch` | Monotonic per session, starts at `1`. A new session after any terminal state gets a **new** `session_id`; epochs are not reused across sessions. Stale-epoch events cannot mutate state. |
| `turn_id` | Unique within a session; proposed by the browser STT final, committed **at most once** by the server keyed by `(session_id, turn_id)`. A new learner utterance — including a FC-05 coaching retry — gets a new `turn_id`. |
| `stt_epoch` | Advances on recognizer restart/provider replacement; stale recognizer callbacks cannot commit a turn. |
| `response_epoch` | Monotonic per session, starts at `1`; advances by `1` on every `ResponseControl` event (`start` \| `cancel` \| `end`). Gaps are allowed; monotonicity is not continuity. Non-current epochs are fenced. |
| `event_id` | Unique idempotency key per event. Replaying the same `event_id` is a no-op returning the original result. |

**Retry semantics.** "Retry" has two distinct meanings and must not be conflated:

| Situation | `turn_id` | Expected result |
|---|---|---|
| Transport replay of the same final (same `turn_id`, same text) | same | `TurnDuplicate`; no second response, original result replayed |
| Same `turn_id`, different text | same | `TurnConflictRejected` — no commit (review-analogous `409`) |
| New utterance, or learner coaching retry | **new** | `TurnAccepted` → new `response_epoch` |
| Interim caption | any | No commit; transient caption only |
| Stale / wrong-owner / paused / expired / terminal final | any | `TurnRejected` or denial; no response |

## 3. Commit / cancel / stale-audio sequencing

1. `SttFinalProposed` → server checks owner, state and epochs → `TurnAccepted | TurnDuplicate | TurnRejected` is emitted **before** any LLM call. A transport send or HTTP 200 is **not** an application ACK.
2. On `TurnAccepted`, `ResponseControl.start` advances `response_epoch`; only chunks carrying the current epoch may be published.
3. Genuine barge-in → `InterruptConfirmed` → `ResponseControl.cancel` fences the current epoch `e`. `OutputStopped` is an **observer** measurement of actual audible stop — never inferred from `tts.cancel()` or a queue flush.
4. Any token/PCM whose `response_epoch` or `session_epoch` is not current, or whose session is terminal, produces `StaleAudioDropped` and is never published.
5. The next accepted turn starts at the next epoch. Terminal transitions (`manual_end`, `confirmed_disconnect`, `expiry`) fence all later callbacks: no resurrection; no report except normal expiry.
6. Owner-approved precedence: `manual_end > confirmed_disconnect > expiry > new_turn`.

## 4. Typed observer event vocabulary

Envelope (reuses the canonical spec §5 identity envelope; all fields synthetic in fixtures):

```json
{
  "contract_version": "s01-session-turn/V1",
  "event_id": "evt-s01-0007",
  "session_id": "sess-s01-0001",
  "session_epoch": 1,
  "owner_id": "own-s01-a",
  "turn_id": "turn-s01-0002",
  "response_epoch": 3,
  "type": "TurnAccepted",
  "category": "status",
  "producer": "api",
  "clock_domain": "server-mono",
  "timestamp_monotonic_ms": 4210,
  "payload": {}
}
```

`turn_id` / `response_epoch` are `null` when not applicable. `final_text` is transient and not persisted by default. No raw audio, transcripts or JWTs in debug events. Cross-host timestamps are never subtracted without calibration.

| `type` | category | producer | Meaning |
|---|---|---|---|
| `SessionCreated`, `SessionReady` | status | api | Server-owned session/room created for verified owner |
| `FirstAudibleObserved`, `TimerStarted` | status | observer / api | Timer anchored to first *physically audible* tutor speech |
| `SttInterim` | status | browser-stt | Transient caption, never committed |
| `SttFinalProposed`, `TurnAccepted`, `TurnDuplicate`, `TurnRejected`, `TurnConflictRejected` | status | browser-stt / api | One logical commit per `(session_id, turn_id)` |
| `ResponseControl` (`start`/`cancel`/`end`), `StaleAudioDropped`, `OutputStopped` | status | agent / tts / observer | Epoch fencing; `OutputStopped` is observer-measured |
| `SpeechCandidate`, `InterruptConfirmed` | status | browser-stt / api | Barge-in confirmation below terminal priority |
| `PauseAccepted`, `ResumeAccepted` | status | api | Countdown and dialogue freeze / restore |
| `ReconnectPending`, `ReconnectRecovered`, `ConfirmedLost`, `ExpiryReached`, `ManualEnd`, `SessionTerminated`, `ReportReady` | status | api / transport | Terminal and grace lifecycle; `ReportReady` only on normal expiry |
| `AuthDenied`, `TokenExpiredDenied`, `OwnerMismatchDenied`, `CallerIdentityRejected` | error | api | Fail-closed denials; no session, no join token |
| `StaleTurnRejected`, `ResponseEpochFenced` | error | api | Stale final / stale output rejected after fence |

## 5. Deterministic traces (synthetic; mirrored in [the fixture](fixtures/s01-voice-session-turn.fixture.json))

Common IDs: `owner_id=own-s01-a`, `session_id=sess-s01-0001`, `session_epoch=1`, `room=room-s01-0001`.

**T1 — normal two-turn.** `SessionCreated` → `FirstAudibleObserved` → `TimerStarted` (not on token or first PCM) → `SttFinalProposed(turn-s01-0001, stt_epoch=1)` → `TurnAccepted` → `ResponseControl.start` (`response_epoch=1`) → PCM `epoch=1` audible → `ResponseControl.end` (`epoch=2`) → `SttFinalProposed(turn-s01-0002)` → `TurnAccepted` → `ResponseControl.start` (`epoch=3`) → PCM `epoch=3` audible.

**T2 — duplicate final.** First `SttFinalProposed(turn-s01-0001)` → `TurnAccepted` → `ResponseControl.start(epoch=1)` (one response) → transport replays the **same** `turn_id` and text → `TurnDuplicate`, `response_epoch` unchanged, no second response.

**T3 — interruption.** Turn 1 accepted and PCM `epoch=1` playing → `SpeechCandidate` → `InterruptConfirmed` → `ResponseControl.cancel(epoch=1)` advances to `epoch=2` → a late PCM chunk tagged `epoch=1` yields `StaleAudioDropped` (not played) → `OutputStopped` from observer → `SttFinalProposed(turn-s01-0002)` → `TurnAccepted` → `ResponseControl.start(epoch=3)` → new audible response. Cancel acknowledgement is not proof of physical stop.

**T4 — reconnect then expiry.** Transport disruption → `ReconnectPending` (no epoch change) → authenticated recovery **within the 5 s grace**, with identity and room ownership re-verified → `ReconnectRecovered` on the same `session_id`/`session_epoch`, no duplicate agent or response → `ExpiryReached` → only the bounded active turn completes → `ResponseControl.end` fences output → `ReportReady` (visual-only, evidence-gated) → `SessionTerminated(reason=expiry)`. Branches: no recovery before 5 s and confirmed → `ConfirmedLost` → `SessionTerminated` with **no report**; manual end at any nonterminal state → `SessionTerminated(reason=manual)` with **no report**. This demonstrates `manual_end > confirmed_disconnect > expiry > new_turn`.

**T5 — planned denial cases (NOT RUN).** Principal B presenting `sess-s01-0001`/`room-s01-0001` → `OwnerMismatchDenied` → owner-scoped `404`, no join, no metadata leak (`#61` §2.1, `#72` §4/§6). Expired token → `TokenExpiredDenied` → `401`, no session, no join token minted. Body carrying `user_id`/`owner`/`subject`/`account_id`/`room` → `CallerIdentityRejected` → `422`. Wrong `iss`/`aud` or reused single-use code/nonce → `AuthDenied` → `401`.

## 6. Proposals, divergences and OPEN items

- **This V1 is a proposal** for the internal envelope and event names. It does not approve the LiveKit text/ACK binding, token TTL, join route, reconnect confirmation event or any numeric threshold.
- **Credential transport** stays an owner choice (`#72` §8); the internal contract is deliberately written so it does not depend on that choice. **Production session route** and the dev-only unauthenticated token/session endpoints remain unresolved production blockers; this document changes neither. **Gate E** and **release** remain unauthorized; no staging behavior is implemented.
- **Record divergence:** the earlier Gate 13 decision log ([DECISIONS](../../docs/documents/DECISIONS.md), 2026-11-07) says "end session on disconnect / start a new session", while owner-approved canonical v2.1 (2026-11-08) §2/FC-06 records a 5 s authenticated recovery grace. This V1 follows the newer canonical spec for the internal contract and keeps the exact confirmation event, grace boundary and tie-breaker **OPEN** as FC-06 requires; it does not silently resolve the conflict.
- **Still OPEN from owner records:** first-audible trust/clock handshake, pause during in-flight audio, STT provider reboot budget, `lk.chat` app-level ACK, Edge streaming/cancellation/terms, token TTL and `5 s` boundary races, concurrency/admission limits, and independent QA/security sign-off. None are granted here.

## 7. Gemma/Pocket benchmark evidence note (correction to the prior S02 audit)

The prior S02 audit did not cite the actual Gemma/Pocket benchmark. The correct artifact is the [Gemma/Pocket production-readiness draft](../../../docs/voice-coach/GEMMA-VOICE-PRODUCTION-READINESS.DRAFT.md) (2026-11-28, **root worktree**, outside `s01-voice`). It reports a lab run at **10 / 25 / 50 / 100 synthetic sessions** — independent 10-turn synthetic speech sessions, staggered arrivals, one in-flight turn per session, 12 s client deadline for first PCM — on WSL Debian with remote Gemma 4 E4B (llama.cpp, 4 slots) and local Pocket TTS 18M. Reported end-of-speech→first-PCM estimates were **5.334 s / 12.613 s / 13.221 s / 13.216 s**; the estimate adds a 1.4 s endpointing delay and **excludes LiveKit media and browser playout**. No successful turn met the 2 s reference; success-only percentiles at 50/100 are too sparse for capacity claims.

This is research for a **separate general-assistant surface pending Blueprint reconciliation**. It is **not** real E2E or Gate V evidence, not a coaching-first product measurement, and not a change to the owner-selected Edge TTS production direction (Pocket 18M/Alba remains a research preset). This V1 runs **no benchmark and no server calls**.

## 8. Closeout

`#28` may build deterministic fixtures from §5 and the linked JSON. Real provider cancellation still waits on `#25/#26`; cross-account and stale-audio runtime proof stays `BLOCKED` until the `#72` verified-owner dependency actually exists and a separate Gate E Go/No-Go is given. No PR or merge until Codex reviews.

## References

- [Ticket `#23`](https://github.com/DG1923/english-learning/issues/23), [`#37`](https://github.com/DG1923/english-learning/issues/37), [`#28`](https://github.com/DG1923/english-learning/issues/28)
- [Shared identity prerequisite `#72`](s72-shared-identity-prerequisite.DRAFT.md) · [S04 review `#61`](s04-review.md)
- [Canonical spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md) · [Voice Coach README](../voice-coach/README.md)
- [Synthetic fixture](fixtures/s01-voice-session-turn.fixture.json)
