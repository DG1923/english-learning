# S01 `#23`–`#27` — Gemma/Pocket reconciliation and execution readiness (DRAFT, planning only)

**Status:** `PLANNING_ONLY__RECONCILIATION_FOR_OWNER_REVIEW` · branch `voice-23` · 2026-11-29.
**Type:** reviewable decision + verification-design note for story `#21` Dev Tasks `#23`–`#27`. **Not** an owner decision, a spec amendment, a Gate PASS, a staging/Executor authorization, or a release approval.
**Gate labels (unchanged):** `GATE_T_PENDING` · `GATE_R_PENDING` · `GATE_P_PENDING` · `ARCHITECTURE_ADR_DRAFT__OWNER_APPROVAL_REQUIRED` · `GATE_E_NOT_AUTHORIZED` · `GATE_V_NOT_RUN`.
**Base / writer:** features based on integration `8345ef4` (`Connect vocabulary review to signed-in accounts (#79)`). The reusable `#72` and `#37` documents are byte-identical at `8345ef4` and this checkout (`git diff 8345ef4 HEAD -- docs/contracts/...` is empty). One writer, WIP=1, docs only. No production code, credentials, deployment, merge, publish or gate-status change.

---

## 1. Decision under review — Gemma/Pocket proposal vs Blueprint authority

| Source | Authority | Disposition |
|---|---|---|
| Owner-approved Voice Coach Blueprint v2.1 + append-only Decision Log (`AGENTS.md`, `docs/voice-coach/README.md`, `docs/documents/DECISIONS.md`) | **Product/decision authority.** LiveKit transport; Ollama fixed **Qwen 2.5 0.5B** tutor; **Edge TTS** output; Chrome Web Speech final behind a pluggable `SttProvider`; LangChain + LangGraph for provider calls/turn tracing. | Keep as the production target for `#23`–`#27`. |
| Root draft `GEMMA-VOICE-OWNER-REVIEW.DRAFT.md` + `GEMMA-VOICE-GATE-PACKET.DRAFT.md` (2026-11-28, D1–D5, D4 = B) | Unapproved proposal for a **separate general-assistant MVP**: Gemma 4 E4B via LangChain agent, Pocket TTS 18M, "How can I help you today?" open greeting, 10/25/50/100-session load ladder. No owner decision entry approves D1–D5; `DECISIONS.md` records Pocket 18M/Alba as **research preset only** and Edge TTS as the selected production direction. | Treat as research input, not production authority. |
| Its own lab evidence (`GEMMA-VOICE-PRODUCTION-READINESS.DRAFT.md`, summarized in `#37` §7) | 10/25/50/100 synthetic sessions; end-of-speech→first-PCM estimates **5.334 s / 12.613 s / 13.221 s / 13.216 s**; 1.4 s endpointing added, LiveKit media and browser playout excluded; no turn met the 2 s reference; remote inference host uninstrumented. | Research only; not real E2E, not coaching acceptance, not Gate V evidence. |
| Integration `8345ef4` / `feature/livekit-web-integration` | Actual integrated web uses Ollama `qwen2.5:0.5b` + `edge-tts` (Slice 3 of `docs/tickets/lk-web-integration-plan.md`). | Consistent with Blueprint; no Gemma/Pocket production migration exists. |

**Proposed decision (for owner review, not effective until accepted and logged):**

- **R1.** `#23`–`#27` proceed on the Blueprint stack — **LiveKit + Ollama fixed Qwen 2.5 0.5B + Edge TTS + Chrome Web Speech (pluggable)**. Do not adopt Gemma 4 E4B or Pocket TTS 18M as the production tutor/TTS.
- **R2.** Gemma/Pocket remains a **separate, flag-gated general-assistant research surface**. Its turn/capacity findings may inform Gate R discussion but supply no product requirement, no Gate V measurement and no production claim.
- **R3.** Map the packet's `GV-01..GV-06` behaviors onto Blueprint acceptance *where they align* (owner-scoped grant, two real turns typed + mic, replay/end, interruption, error/lifecycle, privacy) but keep **Blueprint thresholds**: G50 matrix, 200 physical attempts, p95 ≤2 s, ≥95% intentional barge-in / echo protection, audible-stop p95 ≤500 ms, 5 s reconnect grace, `manual_end > confirmed_disconnect > expiry > new_turn`. Reject the packet's "publish 10 sessions if it clears" release ladder as a release decision.
- **R4.** If the owner instead wants Gemma/Pocket to **replace** the Voice Coach stack, that requires an explicit D1–D5 decision appended to the Decision Log and a coordinated amendment of spec, ADR, acceptance, research and planner artifacts before any Executor. This note does not grant it.
- **R5.** `D4 = B` (early staging code on a private branch) is **not approved here**. Current policy stays `A`: each gate closes in order, with its own evidence. No staging slice, real account, real audio or provider call follows from this note.

## 2. Reusable inputs (do not re-derive)

- **`#72` shared identity** (`s72-shared-identity-prerequisite.DRAFT.md`): one server-internal owner derived from a verified `(iss, sub)`; caller-supplied `user_id`/`owner`/`subject`/`account_id`/`room` rejected `422`; fail-closed `401`; no anonymous `"default"`; owner-scoped non-disclosing `404`; single-use code/nonce only (valid sessions/bearers are reusable until expiry/revocation). Reuse §3–§5 invariants and §6 matrix. Credential option A/B/C, issuer allowlist, TTL, revocation and sender-constraining remain OPEN in `#72` §8 — planning does not wait on them.
- **`#37` session/turn contract V1** (`s01-voice-session-turn-contract.V1.md`) + its synthetic fixture: identity envelope, `owner_id`/`session_id`/`session_epoch`/`turn_id`/`stt_epoch`/`response_epoch`/`event_id`, retry semantics, epoch fencing, typed event vocabulary, traces T1–T5. It already classifies Gemma/Pocket as research-only (§7). No second source of truth is created here.
- **`#47` S02 vectors** extend `#37` **by reference** (`fixtures/s02-voice-recovery-vectors.fixture.json`, on the integration line): hesitation, duplicate/conflicting finals, stale audio, reconnect races. Share the base contract, not a copy.
- **Integration `8345ef4`**: signed-in vocabulary review baseline; no production voice change is authorized by this note.

## 3. Exact outstanding owner decisions and per-gate criteria

| Gate | Current status | Exact owner decisions still outstanding | Criteria to move toward READY (not PASS) | No-production evidence preparable now |
|---|---|---|---|---|
| **A — Scope** | Functional Spec v2.1 + 79 scenarios approved; formal closure pending reconciled open decisions. | R1–R5 above; whether Gemma/Pocket is a separate surface or a stack replacement; D1 scope, D2 stack, D3 release level, D4 process, D5 executor; consent/privacy disclosure boundary. | Written reconciliation accepted; Decision Log entry; no `BLOCKED` silently overwritten. | This note; source/precedence table. |
| **T — Acceptance** | DRAFT/PENDING; v0.2 values approved, v0.3 options proposed, Q-01..Q-08 protocol drafted, tests **NOT RUN**. | First-audible trust/clock handshake; confirmed-disconnect event; exact 5 s boundary tie; pause during in-flight audio; STT reboot budget; `lk.chat` app ACK; Edge online terms; admission/concurrency limits; independent QA sign-off. | For each oracle: observable result, denominator, execution layer, pass/fail, evidence type. Black-box auth/expiry/isolation test defined (§6); two real typed+mic turns + replay/end defined (§7). | Test definitions, synthetic fixtures, black-box protocol. **Nothing RUN.** |
| **R — Research/reuse** | DRAFT/PENDING; existing minilab evidence reusable; no STT provider re-selection. | LiveKit SDK version and native turn/interrupt features; STT provenance/ordering; LangChain→Ollama Qwen compatibility spike; Edge TTS terms/streaming/cancel/flush; reuse-vs-custom decision; token TTL + room-mapping authority (6 h dev value unapproved). | Primary-source links, frozen versions, spike logs, explicit reuse/rejection decisions; Gemma lab evidence tagged research only. | Source review, isolated non-production spike specs. No live Edge call before terms/privacy sign-off. |
| **P — Planner** | DRAFT/PENDING; DAG draft blocked. | Owner gate Go/No-Go; single-writer slice assignment; exact SHA, SDK versions, commands, rollback per task. | Acyclic DAG with requirement→AC→test→expected RED→scope→command→rollback; one slice at a time; no Executor dispatch. | Slice ordering and dependency list (§4). |
| **Architecture ADR** | DRAFT — owner approval required. | Qwen/Edge/LiveKit binding, STT topology, token/security, privacy boundaries. | Explicit owner decision after T/R evidence; never inferred from planning approval. | Gap register (`BRANCH-GAPS.md`) and reuse matrix. |

`GATE_E_NOT_AUTHORIZED` · `GATE_V_NOT_RUN`. Gate 50 scope (Windows 11 25H2 x64; Chrome current + previous Stable; G50-W1..W4) is approved as scope only; builds, physical evidence and PASS remain pending.

## 4. Execution readiness by Dev Task

| Task | Depends on | Ready now (docs / test definitions only) | Blocked until | Owner of surface |
|---|---|---|---|---|
| `#23` session + LiveKit room grant | `#72`, `#37`, Gate T/R/P, ADR, Go/No-Go | Grant lifecycle spec (§6), black-box protocol, synthetic denial cases, event envelope | Verified-owner dependency exists; credential/TTL decision; gates close | S01 (this branch) |
| `#24` Voice UI | UI shell baseline + consent scope | Only the **state/action contract**: Start/Pause/Resume/Mute/End, retry/replay, captions, visible mic/connection/timer state, keyboard/screen reader, 390 px | UI worker fixes shell/screens and token baseline | **UI worker owns shell and screen design**; S01 supplies contract only |
| `#25` audio adapter | Gate R3 spike, `#37` ACK contract | Provider-boundary + per-turn audio + cancel/fault interface definition; **Qwen via LangChain/LangGraph**, not Gemma | Compatibility spike + T oracle + Go/No-Go | S01 |
| `#26` TTS stream/cancel | Edge terms/privacy, ML-02 spike | PCM/response-epoch cancellation contract; **Edge TTS**, not Pocket; privacy boundary | Terms/privacy sign-off + spike + Go/No-Go | S01 |
| `#27` session flow | `#23`, `#25`, `#26`, FC lifecycle decisions | Event/state diagram from `#37` FC-02/03/06/09/10; S02 holds recovery vectors | Real provider + grant + reconnect tie decisions + gates | S01; S02 consumes contract |

## 5. State contracts to share with S02 (via coordinator)

S01 owns the session/turn contract; S02 owns recovery logic and barge-in verification. Hand off these **single-source** items, not a duplicate schema:

- **Envelope:** `schema_version`, `authenticated_session_id`, `session_epoch`, `event_id`, `owner_id`, `producer`, `timestamp_monotonic` + `clock_domain`; turn/response events add `turn_id`, `stt_epoch`, `response_epoch`, `text_segment_id`, `audio_chunk_seq`. Fixture-local aliases map to canonical names per `#37` §4 (e.g. `fenced_epoch` → `old_response_epoch`, `cancel` → `ResponseCancelRequested`).
- **ID algebra:** `(session_id, session_epoch)` never reused; `response_epoch` starts `0` = no active response; `start` = `old→old+1` and activates; `cancel`/`end` fence `old` and leave none; one commit per `(session_id, turn_id)`; duplicate → `TurnDuplicate`, same id different text → `TurnConflictRejected`, new utterance/retry → new `turn_id`.
- **Fencing/terminal:** stale-epoch or terminal-session chunks → `StaleAudioDropped`, never published; precedence `manual_end > confirmed_disconnect > expiry > new_turn`; no resurrection after terminal; `ReportReady` only on normal expiry.
- **Denial taxonomy:** `AuthDenied`, `TokenExpiredDenied`, `OwnerMismatchDenied` (owner-scoped `404`), `CallerIdentityRejected` (`422`), `StaleTurnRejected`, `ResponseEpochFenced`.
- **Joint OPEN items to resolve together with owner:** reconnect outcome at exactly t=5000 ms; which event is a *confirmed* disconnect; atomic tie-break when terminal events collide; pause during in-flight audio. `#72` credential choice also governs identity re-verification on reconnect.
- `#47` extends `#37` by reference; do not fork the epoch rules.

## 6. Safe LiveKit room grant lifecycle + black-box test (design, **NOT RUN**)

**Lifecycle:** (1) verified principal → one server-owned internal owner (`#72`); (2) server creates opaque `session_id` and a room **associated with that owner** — client never supplies room/owner/identity; (3) join token minted only after owner verification and room association, scoped to that single room, short TTL (**owner decision — the 6 h dev value is not approved**), no token/content in logs; (4) on join, reconnect re-verifies identity and room ownership inside the 5 s grace, same `session_id`/`session_epoch`, no duplicate agent/response; (5) cancel/end fence `response_epoch`, stale chunks dropped; (6) manual end / confirmed disconnect / expiry close media and clear in-memory audio; foreign access returns owner-scoped `404`; late events cannot resurrect a terminal session. Dev-only unauthenticated token/session routes stay non-production.

**Black-box acceptance protocol (independent QA, real API + room, no mocks for the auth proof):**

| Case | Expected observable |
|---|---|
| A and B verified; B presents A's `session_id`/`room`, or an arbitrary room | Denied; owner-scoped `404`; no join; no metadata leak |
| Expired join token | `401`; no session; no token minted |
| Body carries `user_id`/`owner`/`subject`/`account_id`/`room` | `422`; no owner derived from body |
| Wrong `iss`/`aud`, or reused single-use code/nonce | `401` |
| Reconnect just inside / just outside 5 s; then a late event after terminal | Inside: same session, no duplicate; outside/terminal: `ConfirmedLost`/`SessionTerminated`, no resurrection |

Evidence = HTTP/room traces plus observer timing and error-type logs, with **no raw audio, transcript or JWT**. Status `NOT_RUN`; cross-account runtime proof stays `BLOCKED` until the `#72` verified-owner dependency actually exists and a separate Gate E go/no-go is given.

## 7. Two real typed + mic turns, replay/end (design, **NOT RUN**)

Prerequisites: real Chrome desktop + LiveKit + real mic/speakers + real provider, default-off flag, synthetic/test account, consent, no raw audio persisted.

Sequence: authenticated owner starts → greeting audible → **mic turn** with a 1.1 s mid-sentence pause → exactly one committed turn (application `TurnAccepted`, not a transport 200) → audible, topical reply → **typed turn** → audible reply → **replay** the last response → **end** → terminal state, no late-event resurrection.

Oracles: one commit per `(session_id, turn_id)`; transcript matches only accepted turns of this session; replay is the same audible response; end closes media and clears memory; typed path needs no extra mic permission; keyboard/screen reader operable and no horizontal overflow at 390 px. Evidence = real-device action log, observer-signed first-audible timestamps, denial/error ledger, G50 matrix, p50/p95 per Blueprint thresholds. **NOT RUN now** — synthetic fixtures do not count as real-device voice proof.

## 8. Evidence scope and data privacy

- **Now:** only this note, synthetic fixtures, black-box/test definitions and source review. No server calls, real credentials, deployment, real learner audio, benchmark claimed as acceptance, or gate status change.
- **Always:** no raw learner audio, transcript or JWT in logs/artifacts; telemetry records timing, IDs and error type only; opt-ins OFF by default; retention/deletion per Blueprint; Edge online calls blocked until terms/privacy sign-off; Pocket/general-assistant lab numbers never copied into the production acceptance contract.

## 9. What can proceed now (one slice at a time)

1. **This reconciliation slice** — complete on commit of this note.
2. Black-box auth/expiry/isolation protocol and synthetic negative cases (definitions only).
3. Two-turn typed+mic / replay / end acceptance definitions and evidence template.
4. State-contract handoff to S02 and state/action-contract handoff to the UI worker (shell and screens stay with UI).
5. Isolated, non-production Gate R spike *specs* for LiveKit turn features, Qwen adapter and Edge TTS terms/stream/cancel.

**Cannot proceed:** production Executor or staging code, real accounts/audio/credentials, Edge live calls, exposing the dev token route, load numbers as release evidence, gate PASS claims, merge/publish.

## 10. Closeout

- **Verification performed:** `git diff 8345ef4 HEAD -- docs/contracts/s72-... docs/contracts/s01-... fixtures` → empty (reusable contracts identical at integration base); `git status` checked so unrelated dirty/untracked files are not staged; branch `voice-23` confirmed.
- **Blocker(s):** `#72` credential/issuer/TTL choice OPEN; Gemma D1–D5 unapproved; Gate T/R/P + Architecture + Gate E outstanding; Edge TTS terms/privacy sign-off missing; no real-device voice evidence. None are resolved by this note.

**References (read-only root references by path, not copied):** `../../../docs/voice-coach/GEMMA-VOICE-OWNER-REVIEW.DRAFT.md`, `GEMMA-VOICE-GATE-PACKET.DRAFT.md`, `GEMMA-VOICE-PRODUCTION-READINESS.DRAFT.md`, `tasks/plan.md`, `tasks/todo.md`.
**Local:** [`#72`](s72-shared-identity-prerequisite.DRAFT.md) · [`#37`](s01-voice-session-turn-contract.V1.md) · [fixture](fixtures/s01-voice-session-turn.fixture.json) · [Voice Coach README](../voice-coach/README.md) · [Branch gaps](../voice-coach/BRANCH-GAPS.md) · [integration plan](../tickets/lk-web-integration-plan.md).
