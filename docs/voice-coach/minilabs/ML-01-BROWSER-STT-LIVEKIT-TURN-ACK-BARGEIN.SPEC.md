# ML-01 — Browser STT → LiveKit text turn → ACK, deduplication and barge-in

**Date:** 2026-11-08  
**Status:** `SPEC_DRAFT_FOR_EXTERNAL_RUNNER__NOT_RUN`  
**Ownership:** This planning/review workstream designs/reviews spec and evidence only; external implementation/minilab runner owns isolated spike code, execution, logs and fixes.  
**Execution boundary:** isolated non-production environment/branch, existing already authorized Gate R research scope only. **No production implementation, no Gate T/R/E PASS.**  
**Dependencies:** [minilab/review handoff](../MINILAB-TO-SPEC-REVIEW-HANDOFF.md), [architecture](../ARCHITECTURE-V2.REVIEW.md), [flows](../FLOWS-STATE-V2.REVIEW.md), [acceptance](../ACCEPTANCE-V2.REVIEW.md), [Q-01..08 methodology](../GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md).  
**Selected runtime:** Chrome Web Speech STT (single transcript authority; swappable interface), LiveKit, Ollama fixed Qwen2.5 0.5B, Edge TTS. Do not add a server STT model (machine ~4 GiB).

## 1. Question and scope

**Research question:** Can a learner's Chrome SpeechRecognition `final` be delivered through a LiveKit-supported text route and correlate to **one** validated, authenticated, idempotently processed coaching turn while preserving real learner barge-in and refusing echo?

**This minilab must distinguish:**
1. Transport write success / `sendText()` completion.
2. Agent receiving message.
3. Server validating authenticated session/participant and accepting logical `turnId`.
4. Tutor response started.
5. Actual speech stops and new audible reply (only physical tests can establish 5).

The default LiveKit `lk.chat` text input interrupts agent speech and generates a response **according to official documentation**. It does **not** automatically provide application-level `TurnAck`, idempotency, authorization or an auditable `turnId` envelope. Check SDK-version exact behavior and choose the least-invasive **documented** extension point or separate authenticated channel; no bespoke media routing.

### Explicit non-goals

- No server-side STT model or dual-final STT sources.
- No unconditional removal of echo guard called a barge-in fix.
- No full production auth/room migration (spec a negative-control stub and security findings; production fix E-01 external).
- No global numeric latency/echo PASS from mock/synthetic tests.
- No unchecked future STT provider runtime activation or model selection.

## 2. Repo baseline to reproduce on external spike branch

| Location | Source-observed behavior / risk |
|---|---|
| `apps/web/src/features/voice/VoicePage.tsx` | `shouldDropFinalTranscript(agentSpeaking,...)` and 300ms grace suppress finals while AI speaks. `turnPendingRef` blocks additional finals, recognition suspends during response. `sendText(transcript,{topic:"lk.chat"})` is sent without application ACK envelope. |
| `apps/web/src/lib/speech/webSpeech.ts` | Chrome SpeechRecognition requested `continuous=true`, `interimResults=true`; `onresult` emits mutable interim / final and supports filtering; `recognition.start()` errors can be swallowed. |
| `apps/backend/scripts/livekit_agent.py` | `AgentSession(stt=build_stt(),vad=silero.VAD.load(),allow_interruptions=True)` with `audio_input=True`; if STT URL absent, VAD-only server audio. Two concurrent activity paths can cause ambiguous interruption/double-trigger; not proof of full duplex. |
| `apps/backend/.../livekit_router.py` | Dev token endpoint accepts body user/room without authentication; DO NOT use to claim production authorization. |

Verify exact branch SHA and line positions again at execution. The code paths listed are observed, not instructions to change product code.

## 3. Candidate integration architecture — validate, do not assume

```mermaid
sequenceDiagram
    actor U as Learner
    participant B as Chrome WebSpeechProvider
    participant G as Client STT Coordinator
    participant L as LiveKit text transport
    participant V as Authenticated Turn Gateway
    participant A as LiveKit Agent + Tutor
    U->>B: Real speech (interim → final)
    B->>G: final(text)
    G->>G: sessionId/turnId/providerId/sttEpoch/dedupe
    G->>L: text input with proven correlation strategy
    L->>V: incoming message
    V->>V: verify session, participant, one final authority, dedup
    V-->>G: TurnAck(accepted|duplicate|rejected)
    V->>A: one logical learner turn
    A-->>U: Tutor response (audio measured separately)
    Note over L,V: Default lk.chat routing and custom ACK compatibility are research, not confirmed implementation
```

**Possible approaches for runner to compare (no forced winner):**
- **A. Default `lk.chat` unchanged + separate authenticated control ACK** bound by `turnId`/session. Danger: ACK may arrive after default auto-response; no guaranteed gate against duplicate text.
- **B. Documented LiveKit custom text input handling** with validation/dedup before calling supported `AgentSession.generate_reply`; explicit ACK on reliable data/control channel. Danger: integration/API-version complexity and LiveKit default auto-handler interactions.
- **C. Server-authenticated HTTP/WebSocket turn API for canonical commit, followed by supported agent text input** only after commit. Danger: extra hop/latency and cross-transport ordering.

Compare A/B/C on **actual pinned SDK** and authority boundaries; do not implement three alternatives in production. If SDK does not permit safe pre-response dedup, report `BLOCKED_API_CONTRACT` and propose ADR adjustment, not speculative success.

### Candidate event envelope (spec only)

```ts
type SttProviderId = "chrome-web-speech";
type LearnerTurn = {
  schemaVersion: 1;
  sessionId: string;
  turnId: string;
  providerId: SttProviderId;
  sttEpoch: number;
  revision: number;
  text: string;
};
type TurnAck = {
  sessionId: string; turnId: string;
  status: "accepted" | "duplicate" | "rejected";
  reasonCode?: string;
};
type ResponseEpoch = {
  sessionId: string; turnId: string;
  responseEpoch: number;
  status: "started" | "cancelled" | "ended";
};
```

**Security:** all client IDs are claims to validate against server-authenticated session and participant binding; never trust arbitrary room/name provided by browser. Optional control ACK cannot make untrusted `lk.chat` safe by itself.

## 4. Independent acceptance experiment / ordered test cases

| ID | Input/action | Expected oracle | Layer |
|---|---|---|---|
| ML01-01 | Chrome sends one final during tutor silence | exactly one accepted logical `turnId`, one tutor response; interim never triggers reply | L1+L2 |
| ML01-02 | two identical finals / replay same `turnId` | one accepted + duplicate ACK; one response | L1+L2 |
| ML01-03 | out-of-order/revised interim before final | final one commit; interim not persisted as authoritative | L1+L2 |
| ML01-04 | stale `sttEpoch` after stop/restart/session replacement | rejected/ignored with explicit reason; zero stale response | L1+L2 |
| ML01-05 | sendText transport returned success but agent rejects/ignores | UI never claims turn accepted without app ACK | L2 |
| ML01-06 | lost/delayed/duplicate ACK, retry with same `turnId` | retries do not create repeated logical tutor turns; bounded retry and truthful unknown status | L1+L2 |
| ML01-07 | forged participant, arbitrary room/session/token (dev route) | document production auth failure, never claim auth PASS; negative control should expose risk | L2/security |
| ML01-08 | Chrome recognition network/no-speech/permission error | finite recovery or visible unavailable; no synthetic final; no hidden STT fallback | L1+L2 |
| ML01-09 | learner genuinely interrupts **while tutor audio is audible** | old playout halts, one new turn accepted; independent audible stop measure, not fake browser final | **L3 real device** |
| ML01-10 | AI audio speaker echo and no learner utterance | no false learner turn, no destructive tutor interruption; check speaker+headset | **L3 real device** |
| ML01-11 | backchannel/hesitation, deliberate double-talk | label intended vs not, avoid naïve drop-all-finals or accept-all-finals | L3+human observer |
| ML01-12 | pause/end/disconnect during in-flight final + response | deterministic terminal priority, no resurrected old response | L1+L2 |
| ML01-13 | initial learner speech delivered when LiveKit audio input VAD active but server STT absent | text path only is authoritative; no phantom server audio turn or independently generated reply | L2 |
| ML01-14 | 4 GiB RAM pressure during active LiveKit/Ollama | bounded queue/rejection, exact RSS/CPU logged; no fabricated capacity claim | isolated perf |

**Owner-selected Gate V thresholds:** intentional barge-in ≥95%; audible stop p95 ≤500 ms; echo-negative ≥95%, against dedicated **40 positive + 40 negative per audio route** (160 trials total, exact sub-stratification/observer rules pending Q-03 review). These criteria must not be claimed PASS from this isolated minilab unless the **approved L3 protocol was actually run**.

## 5. Reproducible execution contract (runner fills concrete commands)

```yaml
minilab_id: ML-01
run_owner: EXTERNAL
status: NOT_RUN
branch: "isolated nonproduction branch"
base_sha: "<must fill>"
chrome_build: "<newest/previous stable, exact>"
os_build: "<Windows 11 25H2 x64 exact>"
livekit_sdk_python: "<installed version>"
livekit_sdk_js: "<installed version>"
room_backend: "<local/self-hosted or other>"
network_profile: "<baseline or selected GT-01 profile, only if calibrated>"
stt_provider: "browser-web-speech"
server_stt_enabled: false
llm_model: "qwen2.5:0.5b"
tts: "edge-tts (owner-selected target)"
commands: ["<runner verifies environment and exact scoped commands>"]
results: {l1: NOT_RUN, l2: NOT_RUN, l3: NOT_RUN}
```

External runner records executable steps for: browser real mic + LiveKit room; simulated deterministic duplicate/epoch fault harness; authoritative server ACK instrumentation; media/turn traces; 4 GiB memory profile; two acoustic routes if L3 authorized and suitable devices present. No production token or private learner transcript should be checked into Git.

### Privacy-safe event ledger (schema fields)

`run_id, attempt_id, session_id_hmac, turn_id, provider_id, stt_epoch, response_epoch, browser_stt_event_type, transport_send_status, agent_receive_status, ack_status, cancel_requested_at, audio_stop_observer_at, terminal_reason, device_route, chrome_build, server_rss_peak_mb, failure_code, code_sha, timebase_id`.

Use a non-content session pseudonym if logging, separate consent for any retained text; never persist raw learner audio. For cross-machine latency convert clocks only after measured calibration.

## 6. External runner deliverables and reviewer verdict

1. Pinned SDK/OS/Chrome manifest and exact branch+diff SHA.
2. API compatibility matrix proving whether default `lk.chat`, custom handler or separate control can guarantee **pre-response** one-commit behavior; compare approaches with call traces.
3. L1 unit and L2 integration logs, including all negative failures and replay/ACK scenarios; expected RED→GREEN for chosen candidate on an **isolated spike**, if owner authorized.
4. If physical run authorized: G50 device metadata, true audible-onset/stop observer and trial-level outcomes (not synthetic mic).
5. Non-content event ledger, CPU/RSS peaks and error taxonomy; no “0 failures” unless all attempted cases retained.
6. Review-ready ADR recommendation: approach, provider source, changed scope, code pointer, API restrictions, regressions, fail/rollback conditions.

**Reviewer decision states:** `REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE`, `CHANGES_REQUESTED`, `BLOCKED_MISSING_EVIDENCE`, `REJECTED`. None implies `GATE_R_PASS`, `GATE_T_APPROVED`, `GATE_E_AUTHORIZED`, or release PASS. All cases `NOT_RUN` as of this spec authoring.

## 7. Source references

- LiveKit text channel and interrupt semantics: https://docs.livekit.io/agents/multimodality/text/
- MDN Web Speech recognition: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- MDN mutable interim / stable final: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognitionEvent/results
- Current source paths above, pinned to run SHA at execution.
