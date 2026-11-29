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
| Unpublished Gemma/Pocket lab readiness draft (local artifact, not in this repo; see §7) | Separate general-assistant lab evidence and its limits | Production stack or capacity claims; not copied or staged here |

Owner-approved values are copied, not re-decided. Anything OPEN or divergent is listed in §6.

## 2. Identity and ID algebra (independent of credential transport)

A verified principal is the *input*. Its transport (OIDC / signed gateway / app-managed credential) is an unresolved owner choice in `#72` §8; this contract does not wait for it and assumes neither bearer nor cookie.

| Field | Rule |
|---|---|
| `owner_id` | Server-internal, derived once from a verified `(iss, sub)` mapping. Never read from request text. Same internal owner is used by S01 sessions and S04 review. |
| `session_id` | Opaque, server-minted, bound to `owner_id` at creation. Client cannot choose it. Caller-supplied `user_id`/`owner`/`subject`/`account_id`/`room` are rejected `422` and never seed ownership. Two owners never share a session or room. |
| `session_epoch` | Starts at `1` for a given `session_id` and advances within that session. A new session after any terminal state gets a **new** `session_id` and may likewise start at `1`, but the pair `(session_id, session_epoch)` is **never reused**; an old epoch is never accepted on a new session. Stale-epoch events cannot mutate state. |
| `turn_id` | Unique within a session; proposed by the browser STT final, committed **at most once** by the server keyed by `(session_id, turn_id)`. A new learner utterance — including a FC-05 coaching retry — gets a new `turn_id`. |
| `stt_epoch` | Advances on recognizer restart/provider replacement; stale recognizer callbacks cannot commit a turn. |
| `response_epoch` | Per-session fencing counter initialized to **`0` = no current/active response** (nothing publishable). Each `ResponseControl` event carries `old_response_epoch` (previous counter) and `response_epoch = old + 1` (new counter): `start` 0→1 makes epoch 1 the first active response; `cancel`/`end` fence the active `old_response_epoch` and leave **no active response** at the new value. Monotonic, never decreases, gaps allowed. Resets to 0 only with a new `session_id`. |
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
2. On `TurnAccepted`, `ResponseControl.start` carries `old_response_epoch=0` and `response_epoch=1` for the first response (each later start uses `old + 1`); only chunks carrying the **current active** epoch may be published.
3. Genuine barge-in → `InterruptConfirmed` → `ResponseControl.cancel` (canonical `ResponseCancelRequested`) carries `old_response_epoch=e` (the active epoch being fenced) and `response_epoch=e+1` (fencing token; no active response remains). `OutputStopped` is an **observer** measurement of actual audible stop — never inferred from `tts.cancel()` or a queue flush.
4. `ResponseControl.end` uses the same `old`/new shape as cancel and also leaves no active response. Any token/PCM whose `response_epoch` is not the current active epoch, whose `session_epoch` is stale, or whose session is terminal produces `StaleAudioDropped` and is never published.
5. The next accepted turn starts at the next epoch. Terminal transitions (`manual_end`, `confirmed_disconnect`, `expiry`) fence all later callbacks: no resurrection; no report except normal expiry.
6. Owner-approved precedence: `manual_end > confirmed_disconnect > expiry > new_turn`.

## 4. Typed observer event vocabulary

Canonical-name envelope (the owner spec §5 identity envelope; values below are synthetic):

```json
{
  "schema_version": "s01-session-turn/V1",
  "event_id": "evt-s01-0007",
  "authenticated_session_id": "sess-s01-0001",
  "session_epoch": 1,
  "owner_id": "own-s01-a",
  "turn_id": "turn-s01-0002",
  "response_epoch": 3,
  "text_segment_id": null,
  "audio_chunk_seq": null,
  "type": "TurnAccepted",
  "category": "status",
  "producer": "api",
  "clock_domain": "server-mono",
  "timestamp_monotonic": 4210,
  "payload": {}
}
```

`event_id`, `owner_id`, `type`, `category`, `producer` and `payload` are observer/fixture-local fields layered on the canonical identity envelope, **not a wire or HTTP schema**. `turn_id`, `response_epoch`, `text_segment_id` and `audio_chunk_seq` are `null` when not applicable; `final_text` is transient and not persisted by default. No raw audio, transcripts or JWTs in debug events. Cross-host timestamps are never subtracted without calibration.

The JSON fixture uses short local aliases; the explicit mapping to canonical owner-spec names is:

| Fixture-local label | Canonical owner-spec field | Note |
|---|---|---|
| `contract_version` | `schema_version` | version tag |
| `session_id` | `authenticated_session_id` | server-owned, never client-supplied |
| `timestamp_monotonic_ms` | `timestamp_monotonic` (+ `clock_domain`) | millisecond value in the named clock domain |
| `ResponseControl.cancel` | `ResponseCancelRequested` | canonical response event; `start`/`end` are response events carrying `response_epoch`, `text_segment_id`, `audio_chunk_seq` |
| `pcm_epoch` (expect) | `response_epoch` on `audio_chunk_seq` | canonical response sequence fields |
| `fenced_epoch` | `old_response_epoch` of cancel/end | V1 proposal extension; canonical §5 names only `response_epoch` |

| `type` | category | producer | Meaning |
|---|---|---|---|
| `SessionCreated`, `SessionReady` | status | api | Server-owned session/room created for verified owner |
| `FirstAudibleObserved`, `TimerStarted` | status | observer / api | Timer anchored to first *physically audible* tutor speech |
| `SttInterim` | status | browser-stt | Transient caption, never committed |
| `SttFinalProposed`, `TurnAccepted`, `TurnDuplicate`, `TurnRejected`, `TurnConflictRejected` | status | browser-stt / api | One logical commit per `(session_id, turn_id)` |
| `ResponseControl` (`start`/`cancel`/`end`; cancel = canonical `ResponseCancelRequested`), `StaleAudioDropped`, `OutputStopped` | status | agent / tts / observer | Epoch fencing via `old_response_epoch`/`response_epoch`; `OutputStopped` is observer-measured |
| `SpeechCandidate`, `InterruptConfirmed` | status | browser-stt / api | Barge-in confirmation below terminal priority |
| `PauseAccepted`, `ResumeAccepted` | status | api | Countdown and dialogue freeze / restore |
| `ReconnectPending`, `ReconnectRecovered`, `ConfirmedLost`, `ExpiryReached`, `ManualEnd`, `SessionTerminated`, `ReportReady` | status | api / transport | Terminal and grace lifecycle; `ReportReady` only on normal expiry |
| `AuthDenied`, `TokenExpiredDenied`, `OwnerMismatchDenied`, `CallerIdentityRejected` | error | api | Fail-closed denials; no session, no join token |
| `StaleTurnRejected`, `ResponseEpochFenced` | error | api | Stale final / stale output rejected after fence |

## 5. Deterministic traces (synthetic; mirrored in [the fixture](fixtures/s01-voice-session-turn.fixture.json))

Common IDs: `owner_id=own-s01-a`, `session_id=sess-s01-0001`, `session_epoch=1`, `room=room-s01-0001`. A later session may also use `session_epoch=1`, but only with a different `session_id`; the pair `(session_id, session_epoch)` is never reused. Initial `response_epoch=0` means no active response.

**T1 — normal two-turn.** `SessionCreated` → `FirstAudibleObserved` → `TimerStarted` (not on token or first PCM) → `SttFinalProposed(turn-s01-0001, stt_epoch=1)` → `TurnAccepted` → `ResponseControl.start(old=0 → response_epoch=1)` → PCM `epoch=1`, `audio_chunk_seq=0` audible → `ResponseControl.end(old=1 → response_epoch=2)` → `SttFinalProposed(turn-s01-0002)` → `TurnAccepted` → `ResponseControl.start(old=2 → response_epoch=3)` → PCM `epoch=3` audible. **Epoch 3 remains active at the end of T1** (no `end`), which is the precondition used by T4.

**T2 — duplicate final.** First `SttFinalProposed(turn-s01-0001)` → `TurnAccepted` → `ResponseControl.start(old=0 → epoch=1)` (one response) → transport replays the **same** `turn_id` and text → `TurnDuplicate`, `response_epoch` unchanged at 1, no second response.

**T3 — interruption.** Turn 1 accepted via `ResponseControl.start(old=0 → epoch=1)`, PCM `epoch=1` playing → `SpeechCandidate` → `InterruptConfirmed` → `ResponseControl.cancel` (canonical `ResponseCancelRequested`) with `old_response_epoch=1 → response_epoch=2`, fencing epoch 1 and leaving no active response → a late PCM chunk tagged `epoch=1`, `audio_chunk_seq=1` yields `StaleAudioDropped` (not played) → `OutputStopped` from observer → `SttFinalProposed(turn-s01-0002)` → `TurnAccepted` → `ResponseControl.start(old=2 → epoch=3)` → new audible response. Cancel acknowledgement is not proof of physical stop.

**T4 — reconnect then expiry.** **Precondition: the T1 state continues — an active response already exists at `response_epoch=3` when expiry handling begins; no new turn is accepted.** Transport disruption → `ReconnectPending` (no epoch change) → authenticated recovery **within the 5 s grace**, with identity and room ownership re-verified → `ReconnectRecovered` on the same `session_id`/`session_epoch`, no duplicate agent or response → `ExpiryReached` → only that bounded active epoch-3 turn completes → `ResponseControl.end(old=3 → response_epoch=4)` fences output and leaves no active response → `ReportReady` (visual-only, evidence-gated) → `SessionTerminated(reason=expiry)`. Branches: no recovery before 5 s and confirmed → `ConfirmedLost` → `SessionTerminated` with **no report**; manual end at any nonterminal state → `SessionTerminated(reason=manual)` with **no report**. This demonstrates `manual_end > confirmed_disconnect > expiry > new_turn`.

**T5 — planned denial cases (NOT RUN).** Principal B presenting `sess-s01-0001`/`room-s01-0001` → `OwnerMismatchDenied` → owner-scoped `404`, no join, no metadata leak (`#61` §2.1, `#72` §4/§6). Expired token → `TokenExpiredDenied` → `401`, no session, no join token minted. Body carrying `user_id`/`owner`/`subject`/`account_id`/`room` → `CallerIdentityRejected` → `422`. Wrong `iss`/`aud` or reused single-use code/nonce → `AuthDenied` → `401`.

## 6. Proposals, divergences and OPEN items

- **This V1 is a proposal** for the internal envelope and event names. It does not approve the LiveKit text/ACK binding, token TTL, join route, reconnect confirmation event or any numeric threshold.
- **Credential transport** stays an owner choice (`#72` §8); the internal contract is deliberately written so it does not depend on that choice. **Production session route** and the dev-only unauthenticated token/session endpoints remain unresolved production blockers; this document changes neither. **Gate E** and **release** remain unauthorized; no staging behavior is implemented.
- **Record divergence:** the earlier Gate 13 decision log ([DECISIONS](../../docs/documents/DECISIONS.md), 2026-11-07) says "end session on disconnect / start a new session", while owner-approved canonical v2.1 (2026-11-08) §2/FC-06 records a 5 s authenticated recovery grace. This V1 follows the newer canonical spec for the internal contract and keeps the exact confirmation event, grace boundary and tie-breaker **OPEN** as FC-06 requires; it does not silently resolve the conflict.
- **Still OPEN from owner records:** first-audible trust/clock handshake, pause during in-flight audio, STT provider reboot budget, `lk.chat` app-level ACK, Edge streaming/cancellation/terms, token TTL and `5 s` boundary races, concurrency/admission limits, and independent QA/security sign-off. None are granted here.

## 7. Gemma/Pocket benchmark evidence note (correction to the prior S02 audit)

The prior S02 audit did not cite the actual Gemma/Pocket benchmark. The referenced artifact is an **unpublished, untracked local lab draft** dated 2026-11-28 (`GEMMA-VOICE-PRODUCTION-READINESS.DRAFT.md` in the outer local checkout). It is **not in this repository** and is deliberately **not copied, linked to an out-of-repo path, or staged here**; no new artifact is created from it. Its reported observations: a lab run at **10 / 25 / 50 / 100 synthetic sessions** — independent 10-turn synthetic speech sessions, staggered arrivals, one in-flight turn per session, 12 s client deadline for first PCM — on WSL Debian (3 vCPU, 3,917 MiB), warm-up not excluded and one run per level, with remote Gemma 4 E4B (llama.cpp build `b11146-7fe450e19`, 4 slots) and local Pocket TTS 18M. Reported end-of-speech→first-PCM estimates were **5.334 s / 12.613 s / 13.221 s / 13.216 s**; the estimate adds a 1.4 s endpointing delay and **excludes LiveKit media and browser playout**. No successful turn met the 2 s reference; success-only percentiles at 50/100 are too sparse for capacity claims, and the remote inference host was not instrumented.

This is research for a **separate general-assistant surface pending Blueprint reconciliation**. It is **not** real E2E or Gate V evidence, not a coaching-first product measurement, and not a change to the owner-selected Edge TTS production direction (Pocket 18M/Alba remains a research preset). **No Gemma STT source is assumed** by this V1: the coaching product's STT authority remains the owner-approved Chrome Web Speech final behind the pluggable `SttProvider` boundary, and the lab's synthetic-speech/keyword-oracle driver is not a product STT provider. This V1 runs **no benchmark and no server calls**.

## 8. Closeout

`#28` may build deterministic fixtures from §5 and the linked JSON. Real provider cancellation still waits on `#25/#26`; cross-account and stale-audio runtime proof stays `BLOCKED` until the `#72` verified-owner dependency actually exists and a separate Gate E Go/No-Go is given. No PR or merge until Codex reviews.

## References

- [Ticket `#23`](https://github.com/DG1923/english-learning/issues/23), [`#37`](https://github.com/DG1923/english-learning/issues/37), [`#28`](https://github.com/DG1923/english-learning/issues/28)
- [Shared identity prerequisite `#72`](s72-shared-identity-prerequisite.DRAFT.md) · [S04 review `#61`](s04-review.md)
- [Canonical spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md) · [Voice Coach README](../voice-coach/README.md)
- [Synthetic fixture](fixtures/s01-voice-session-turn.fixture.json)
