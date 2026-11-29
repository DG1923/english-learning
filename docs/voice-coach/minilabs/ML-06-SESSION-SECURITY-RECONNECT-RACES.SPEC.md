# ML-06 — Session authentication, LiveKit room ownership, 5s reconnect and terminal-event races

**Date:** 2026-11-08  
**Status:** `SPEC_DRAFT_FOR_OWNER_REVIEW__NOT_RUN`  
**Ownership:** planning/spec and independent review here; external owner-assigned runner performs isolated experiments and supplies evidence. This document **does not** authorize product code changes or enable Gate E.
**Selected product invariants:** single Chrome Web Speech STT authority, LiveKit transport/Agent, fixed Ollama Qwen2.5 0.5B, Edge TTS. Session choices 5/10/15 minutes; timer starts at first **physically audible** tutor speech; pause freezes timer + conversation; manual end or confirmed disconnect yields **NO report**; normal expiry finishes bounded safe active turn then visual-only report. Approved precedence: **manual end > confirmed disconnect > expiry > new turn**. GT-04=B selected **5-second reconnect grace**, GT-05=B server-authoritative reducer/deadline.
**Related:** [Acceptance v2](../ACCEPTANCE-V2.REVIEW.md), [Flows/state](../FLOWS-STATE-V2.REVIEW.md), [ML-01 turn ACK](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md), [ML-05 measurement](ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md), [review handoff](../MINILAB-TO-SPEC-REVIEW-HANDOFF.md).

## 1. Existing branch security finding — no claim of remediation

`apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py` is labeled **LK-1 dev-only**, with `POST /livekit/token` accepting caller-supplied `user_id` and `room` in `LiveKitTokenRequest` and explicitly **no authentication**. Token minter uses LiveKit `AccessToken`, grants room join, publish/subscribe/data and agent metadata derived from caller room/user; TTL constant currently **six hours**. This is a **production-blocking auth/session ownership issue**, not proof the user can access a different tenant in a deployed system. Security reviewer must ensure no shared deployment mistakenly exposes it. Current code observation does **not** approve production use of the endpoint.

No token secret, JWT or real user data must be committed to minilab output. Negative tests run only against an **isolated explicitly permitted development environment**, never a live user’s session or external account.

## 2. Questions and boundaries

1. Can the API derive a LiveKit room and participant identity **only from authenticated ownership**, rather than trusting caller `user_id/room`, and mint scoped, expiring, session-bound tokens? What authorized SDK interface is pinned?
2. Does a verified same-session reconnect inside **5 seconds** recover without duplicate room/agent/tutor response, while any **confirmed disconnect** permanently terminates old session and never produces an automatic report?
3. Can a server-authoritative session reducer handle exactly-once `END`, `PAUSE`, `RESUME`, `EXPIRE` and `TURN_ACK` despite network duplication, reorder and timer races?
4. Can timer count start only with a trusted **first-audible** observation, not on `roomConnected`, token minted, first model text or first TTS chunk?
5. Which test claims require L3 real audio versus deterministic L1/L2 fixtures, and which require independent security/privacy review?

**No production implementation** here. External spike may compare documented alternatives in an isolated branch, then submit a recommended design and test evidence for review.

## 3. Research-level session state machine / authority

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> READY: server authenticated and room scoped
    READY --> ACTIVE: observed first audible + trusted handshake
    ACTIVE --> PAUSED: pause accepted
    PAUSED --> ACTIVE: resume accepted
    ACTIVE --> RECONNECTING: transport disruption
    PAUSED --> RECONNECTING: transport disruption
    RECONNECTING --> ACTIVE: authenticated recovery before 5s, previously active
    RECONNECTING --> PAUSED: authenticated recovery before 5s, previously paused
    RECONNECTING --> TERMINATED: 5s grace elapsed and disconnect confirmed
    ACTIVE --> EXPIRED: deadline reached and bounded active turn complete
    PAUSED --> TERMINATED: explicit manual end
    ACTIVE --> TERMINATED: explicit manual end
    RECONNECTING --> TERMINATED: explicit manual end
    EXPIRED --> [*]
    TERMINATED --> [*]
```

**Diagram limitations:** whether elapsed pause/freezing applies during transient network loss is **OPEN**; initial ready→active first-audible proof is **OPEN**; exact 5s boundary/late events, terminal atomicity and expiry while reconnecting are **OPEN**. Do not silently choose semantics from diagram alone. Design must encode owner-approved event precedence and preserve unique session epoch.

### Proposed server authority and idempotency contract (sketch; not deployed)

```text
AuthContext = verified user identity from existing auth/middleware
CreateSession(AuthContext, preferredDuration=5|10|15, consent scope)
  -> opaque session_id, server-owned room name, lifecycle_epoch
MintJoinToken(AuthContext, session_id)
  -> check session owner/state, generate scoped TTL/join grants, no arbitrary room
AcceptTurn(AuthContext, session_id, turn_id, stt_epoch, source=browser-final)
  -> accepted | duplicate | rejected, no double coaching
ApplyEvent(AuthContext, session_id, event_id, observed_at, event_kind)
  -> atomic conditional state transition, idempotent event_id
ConfirmDisconnect(session_id, grace_deadline)
  -> terminal only if no verified authenticated recovery before deadline
```

`observed_at` from browser is telemetry to validate, not automatically authoritative for billing/timer. Token TTL limit, renewal/revocation, reconnect signed identity, exact DB transaction isolation and who can dispatch agent must be verified and reviewed, not invented.

### Race priority and session endings

- Manual End (authenticated and accepted) > confirmed disconnect > expiry > accepting **new** learner turn.
- On confirmed disconnect or manual end: no automatic report, no previously cached model/Edge chunks audible, no old state resurrection.
- On normal expiry: currently active bounded turn can finish safely; no new tutor question or retry cycle; visual-only report subject to ≥60s valid learner speech and evidence, otherwise N/A fields. Pending retry not started.
- Pausing stops accepting new turns and freezes countdown; exact behavior for already-playing audio and STT interim is a **review blocker**.
- Reconnecting within grace is a conditional same-session continuation, **not** a guarantee that browser Web Speech recognizer remains usable; STT recovery is ML-03.

## 4. Isolated candidate alternatives — for review, not owner decisions

| Approach | How | Advantage | Risk |
|---|---|---|---|
| A — API state only | token endpoint verifies auth and maps room through API database; LiveKit worker trusts service-supplied identity | smallest integration | agent events and API state can race without idempotent fencing |
| **B — API + fenced session epoch (recommended research candidate)** | authenticated API maps opaque session/room, token grants scoped; worker/turn gateway verifies `session_epoch` and state; atomic terminal state and event IDs prevent retry/resurrection | clear trust/ownership and race defenses | more coordination/DB correctness and callback complexity |
| C — LiveKit agent control as sole session source | put session lifecycle authority in LiveKit room/job and mirror browser/API | native state convenience | potential gap with app-controlled pause/expiry/report/privacy/auth and durable idempotency |

Do not mark B `APPROVED ARCHITECTURE` without ADR review and independent security tests. Choosing GT-04/05 **B** previously refers to product reconnection/timer semantics, not selecting this implementation alternative.

## 5. Test matrix / threat scenarios

| ID | Case | Required oracle / expected behavior | Layer |
|---|---|---|---|
| ML06-01 | unauthenticated call to current dev token route | should expose **known baseline vulnerability** in isolated test; product acceptance expects denial after external remediation | L2/security |
| ML06-02 | authenticated user requests another user's session/room | reject, no token/metadata leak, no room side channel | L1+L2 |
| ML06-03 | fabricated `user_id` and caller-provided arbitrary room | server derives scoped owner/room, never trusts client identity or room | L1+L2 |
| ML06-04 | expired token, wrong room, tampered JWT/signature | no join/privileged data access; correct scoped failure | L2 |
| ML06-05 | token TTL, renewal and repeated join | bounded expiry and lease/authorization policy; no accidental second agent | L2 |
| ML06-06 | duplicate `turnId`/ACK replay during reconnect | one committed learner turn and one correlated tutor response | L1+L2 |
| ML06-07 | network flap recovers clearly **before 5s** | may resume identical authenticated non-terminal session, no duplicate audio/room | L2 |
| ML06-08 | outage persists **past 5s** and confirmed | terminal, no report, old session never resurrected | L1+L2 |
| ML06-09 | recovered at **exact 5s boundary** | deterministic reviewer-approved tie-breaker, no dual ACTIVE session; exact choice still OPEN | L1 |
| ML06-10 | disconnect confirmation and expiry same logical time | confirmed disconnect wins, no report | L1+L2 |
| ML06-11 | manual end simultaneous with disconnect/expiry | manual end wins, no auto report | L1+L2 |
| ML06-12 | expiry while learner final/AI response active | only bounded current turn, no new prompts/retry; visual-only report | L1+L2 |
| ML06-13 | pause while AI output audible | timer freezes; no post-pause stale response; audio pause/resume semantics need design review | L2/L3 |
| ML06-14 | reconnect while paused | session remains paused if restored; countdown not silently restarted | L1+L2 |
| ML06-15 | duplicate session-end notifications or worker crash/restart | idempotent terminal transition and room cleanup, no ghost agent | L1+L2 |
| ML06-16 | forged first-audible signal before actual audio | cannot start authoritative timer from unauthenticated/untrusted browser input | L1+L2 |
| ML06-17 | real first-audible tutor event on Chrome | timer starts from calibrated actual audibility; room join or TTS bytes alone insufficient | **L3** |
| ML06-18 | background tab, WebRTC reconnect and delayed event ordering | deterministic epochs and server authority, no stale turns after expiry/end | L2/L3 |
| ML06-19 | permission revoked during session / mic unplug | STT unavailable handled separately, does not automatically forge a LiveKit confirmed disconnect | L2/L3 |
| ML06-20 | consent OFF then manual/end/expiry | no transcript/report persistence without consent; no raw audio saved | L2/security |
| ML06-21 | post-deletion stale backup restore | no resurrected app text/report after tombstone; backup propagation SLA remains OPEN | security |
| ML06-22 | burst of repeated joins/tokens/end events | auth-scoped rate/abuse control; no duplicate agent and bounded state | isolated load |

**Q-04/GT-04 specialized proposal:** ≥30 deterministic fault-injection cases to substantiate 100% no resurrection/duplicate; ML06-01..22 is a **scenario catalog**, not 30 distinct executed trials. Additional parameterized cases and reviewed sampling are required. The owner-selected 5s grace is accepted, but exact confirmation event, race threshold and cleanup SLA remain OPEN.

## 6. Evidence and anti-bypass rules

```yaml
minilab_id: ML-06
status: NOT_RUN
runner: EXTERNAL
base_sha: "<exact>"
head_sha: "<isolated-run-sha>"
livekit_sdk_versions: "<actual>"
api_auth_mechanism: "<existing verified implementation; never assume>"
session_repo_version: "<schema and transaction details>"
token: {ttl_seconds: OPEN_FOR_PRODUCTION, scope: "server-derived owner+room", forged_token_cases: NOT_RUN}
reconnect: {selected_grace_seconds: 5, confirmation_event: OPEN, boundary_policy: OPEN}
timer: {server_authoritative: true, first_audible_attestation: OPEN, pause_policy: OPEN}
privacy: {transcript_optin_default: false, calibration_optin_default: false, raw_audio_persist: false}
tests: {l1: NOT_RUN, l2: NOT_RUN, l3: NOT_RUN, independent_security_review: PENDING}
```

External runner delivers: `ML06-THREAT-MODEL.md`, SDK/identity trust-boundary diagram, token/room authorization matrix, exact diff SHA and command logs, invalid/expired token results, terminal event ledger with ids/epoch, 5s timebase calibration, deterministic race fixtures (minimum count per approved review), physical first-audible attestation if L3 tested, no raw audio, security reviewer findings and proposed ADR adjustments. Do not commit real JWTs or user account identifiers.

## 7. Reviewer verdict

- **REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE** only if tested trust boundaries and state-machine behavior are reproducible against exact build/SHA, audit logs prove negative access denial and idempotency, and all untested L3/timebase/terms findings remain honestly OPEN.
- **CHANGES_REQUESTED** if unauthorized room access remains, duplicate end/turn accepted, response resurrection, timer running during pause, or hidden lack of app-level turn ACK.
- **BLOCKED_MISSING_EVIDENCE** for unreviewed auth mechanism, absent expiry/token-negative tests, absent 5s grace observer, missing source SHA or unsolved state/expiry race design.
- **REJECTED** if the endpoint is labelled production-safe while unauthenticated, test attacks a real user session, secrets are logged, or fake first-audible measurements are called L3 evidence.

**Spec content is proposed for owner review, not executed or automatically approved.** Gate T/R/P/Architecture remain separately pending; Gate E is `NOT_AUTHORIZED`.

## 8. References

- [Acceptance v2 owner-selected GT-04/05 and security](../ACCEPTANCE-V2.REVIEW.md)
- [State machine diagrams](../FLOWS-STATE-V2.REVIEW.md)
- [ML-01 ACK and session attribution](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md)
- LiveKit token/server grants: https://docs.livekit.io/home/get-started/authentication/
- LiveKit agents: https://docs.livekit.io/agents/
