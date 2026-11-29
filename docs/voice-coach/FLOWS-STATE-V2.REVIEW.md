# Voice Coach — Sequence diagrams, state machine and event ownership v2 (REVIEW DRAFT)

**Status:** Proposed design, NOT frozen, NOT run. Companion to [Architecture v2](ARCHITECTURE-V2.REVIEW.md), [Acceptance v2](ACCEPTANCE-V2.REVIEW.md), [Implementation DAG v2](IMPLEMENTATION-DAG-V2.REVIEW.md).
**Assumption:** Browser Web Speech remains single STT authority; LiveKit media still publishes mic for normal WebRTC, but server STT must NOT create duplicate authoritative learner turns. LiveKit `lk.chat` behavior/ACK must be verified against pinned SDK.
**Legend:** `[OWNER]` approved behavior; `[DESIGN]` proposed; `[OPEN]` undecided.

## Flow 1 — Start, browser transcript, coaching, audible answer

```mermaid
sequenceDiagram
    autonumber
    actor U as Learner
    participant W as Chrome UI + BrowserSttProvider
    participant API as FastAPI Session/Auth
    participant LK as LiveKit Room / Agent
    participant TC as TurnCoordinator
    participant C as Coaching Policy + Ollama
    participant T as Edge TTS adapter
    U->>W: Select topic, A1-B2, 5/10/15 min; press Start
    W->>API: Authenticated create session (consent defaults OFF)
    API-->>W: sessionId + scoped LiveKit token
    W->>LK: Connect / publish mic
    W->>W: Start BrowserSpeechRecognitionProvider
    LK->>C: Create initial teaching prompt
    C->>T: response text chunks
    T->>LK: decoded playable audio frames
    LK-->>W: audio playout
    W->>API: first audible speech event [OPEN trust/clock]
    API-->>W: timer started at agreed boundary
    U->>W: Speak; Web Speech interim/final
    W-->>U: Interim caption (not committed)
    W->>TC: Final(sessionId, turnId, sttEpoch, providerId)
    TC->>TC: Check active session, epoch, dedupe
    TC->>LK: Canonical learner final via verified text input
    Note over TC,LK: [OPEN] authoritative application-level acceptance ACK/ownership
    LK->>C: Accepted learner turn
    C->>C: Deterministic correction/retry policy + context
    C->>T: Fixed Ollama reply -> Edge TTS
    T->>LK: PCM frames (nonblocking)
    LK-->>W: Audible tutor response
```

**Invariants:** partial never invokes LLM; only one final per logical turn; `sendText` acknowledgement is NOT necessarily application commit; session identity is authenticated server-side. Initial voice/TTFA and later turn latency are different samples. No raw audio persistence.

## Flow 2 — Intentional barge-in vs echo negative control

```mermaid
sequenceDiagram
    autonumber
    actor U as Learner
    participant M as Chrome mic / Browser STT
    participant G as Turn + Echo Guard
    participant LK as LiveKit Agent
    participant L as Ollama response
    participant T as Edge TTS
    LK-->>U: Tutor audio playing
    U->>M: Speaks during tutor audio
    M->>G: Speech candidate (interim/final)
    alt Intentional learner speech [design + G50 proof required]
        G->>LK: interrupt active response epoch
        LK->>L: cancel generation
        LK->>T: cancel synthesis/playout
        LK-->>U: Old audio stops (p95 <=500ms target)
        M->>G: Final learner turn
        G->>LK: Commit exactly one fresh turn
        LK->>L: New coaching response
    else AI echo / low-confidence backchannel
        G-->>M: Do not commit destructive final
        Note over G,LK: Must not simply drop ALL finals while AI speaking
    end
```

**Critical uncertainty:** Web Speech does not supply a trusted acoustic separation signal for tutor echo vs real learner in every environment. Proposed guard may depend on browser AEC, device, timing, participant audio state, confirmation or a fallback interaction mode. **Do not claim this design solves barge-in before independent physical G50 trials**. The existing `shouldDropFinalTranscript(agentSpeaking)` prevents positive interrupt by construction; blindly deleting it may create echo false-turns.

## Flow 3 — Recognition failure and bounded recovery

```mermaid
sequenceDiagram
    autonumber
    participant S as SttCoordinator
    participant B as BrowserSpeechRecognitionProvider
    participant UI as Chrome UI
    participant LK as Agent/Session
    B-->>S: error(network/service-not-allowed/audio-capture)
    S->>S: classify recoverable, invalidate old callbacks/epoch
    S-->>UI: RECOVERING or UNAVAILABLE, visible reason
    alt Recoverable and active + unmuted + policy allows
        S->>B: bounded restart with backoff [OPEN budget]
        B-->>S: status listening + new epoch
    else Permanent/unavailable or retry exhausted
        S-->>UI: STT_UNAVAILABLE + explicit Retry / End
        S->>LK: stop accepting new voice turns
    end
    Note over S,LK: No automatic server model STT fallback; no fabricated final
```

## Flow 4 — End-of-session, privacy and report

```mermaid
sequenceDiagram
    autonumber
    actor U as Learner
    participant UI as Chrome
    participant API as Authenticated Session API
    participant LK as LiveKit Agent
    participant R as Scoring / Report
    alt Manual End [OWNER]
        U->>UI: End now
        UI->>API: terminate(sessionId, reason=manual)
        API->>LK: cancel response, close session
        API-->>UI: ENDED (NO automatic report)
    else Confirmed disconnect [OWNER]
        LK->>API: transport/session disconnect observed
        API->>API: apply debounce [OPEN timing] and terminate
        API-->>UI: old session cannot be revived
    else Normal expiry [OWNER]
        API->>API: expiry boundary; stop new coaching turns
        LK->>LK: finish safe current active turn [OPEN exact races]
        API->>R: build evidence-gated report; no raw audio
        R-->>UI: visual-only report (N/A for missing dimensions)
    end
```

## Session state model (hierarchical rather than one flattened enum)

**Design choice:** lifecycle state, audio/turn phase and timer status are orthogonal; a single enum `SPEAKING/PAUSED/DISCONNECTED` loses simultaneous facts.

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> CONNECTING: start/auth/room
    CONNECTING --> ACTIVE: mic + LiveKit + STT ready
    CONNECTING --> FAILED: permission/config error
    ACTIVE --> PAUSED: learner pause
    PAUSED --> ACTIVE: resume
    ACTIVE --> RECONNECTING: transient transport interruption
    PAUSED --> RECONNECTING: transport interruption
    RECONNECTING --> ACTIVE: recovered before confirmed disconnect [OPEN window]
    RECONNECTING --> ENDED: disconnect confirmed
    ACTIVE --> EXPIRING: normal timer expiry
    PAUSED --> ENDED: manual end
    ACTIVE --> ENDED: manual end
    EXPIRING --> ENDED: safe current turn completes + report handoff
    FAILED --> ENDED: cleanup
    ENDED --> [*]
```

Within `ACTIVE`: `LISTENING → PROCESSING → SPEAKING → LISTENING`; `SPEAKING --intentional interrupt--> INTERRUPTING → LISTENING/PROCESSING`. `PAUSED` freezes accepted voice turns and countdown; exact handling of already-playing TTS remains OPEN. `ENDED` is terminal. The implementation must not accept stale turn, final, token or audio after terminal transition.

## Transition decision table

| Current | Event | Allowed next / effect | Priority | Oracle |
|---|---|---|---|---|
| ACTIVE | user pause | PAUSED; freeze countdown and turn intake | below manual end/disconnect | TIME/LIFE L1-L2 |
| PAUSED | resume | ACTIVE with same remaining duration | normal | TIME L1 |
| ACTIVE:SPEAKING | genuine user speech | INTERRUPTING; cancel old response epoch; accept new final once | below terminal | INT L3 |
| ACTIVE | timer expiry | EXPIRING; no new coaching cycle; finish safe active turn | below manual end/disconnect | TIME L1+L3 |
| any nonterminal | manual end | ENDED; stop audio; **no auto report** | 1 | LIFE L1+L2 |
| any nonterminal | confirmed disconnect | ENDED; no resurrection/report | 2 | LIFE L1+L3 |
| ACTIVE/EXPIRING | normal expiry boundary | EXPIRING / visual report only | 3 | TIME L2+L3 |
| ACTIVE | new learner turn | ACCEPT only if no higher-priority terminal/expiry event | 4 | TURN L1+L2 |
| ENDED | any old callback/audio | no effect; discarded with metric | terminal | FAULT L1 |

**OWNER-APPROVED precedence:** manual end > confirmed disconnect > expiry > new turn. **OPEN:** exact simultaneous timestamp and ordering tie-breaker, cancellation acknowledgement, pause during playback, retry expiry, grace/debounce and timer start identity.

## State / event invariants

1. **One active STT provider per session**; never let browser & future server model both commit final events.
2. `sttEpoch` advances on recognizer replacement; callbacks with stale epochs cannot mutate active turn state.
3. `turnId` is unique and final accepted at most once logically; network ACK must be explicit and correlated.
4. `responseEpoch` increments on interrupt/new response/session end; stale Ollama tokens/Edge audio are dropped at playout boundary.
5. `END` terminal; auto report only normal expiry, only if evidence supports displayed scores.
6. Browser errors not swallowed, no unbounded restart; server overload doesn't build unlimited queue.
7. Do not persist raw learner audio in logs, QA or data store; transcript/report opt-in only.

## Measurements and evidence sources

| Milestone | Event source | Clock concern |
|---|---|---|
| learner speech end | test observer/audio segmentation, agreed methodology | trusted physical timestamp, not invented from STT end |
| browser STT final | browser performance/monotonic clock | browser clock |
| turn accepted | server trace | server clock |
| Ollama first token | server trace | server clock |
| Edge first decoded PCM | agent trace | server clock |
| browser first audible | actual browser/device playout instrument/observer | device/observer clock |
| old tutor audio stops | independent audible-stop observer | must compare to learner onset in calibrated timeline |

**Do not add timestamps from different uncalibrated clocks.** Required for Gate T: 50 attempted L3 turns per G50-W1..W4 (200 total), p95 speech-end→audible <=2s, barge-in >=95% and stop p95 <=500ms, false echo protection >=95%; exact denominator exceptions and network profiles still OPEN.

## Design blockers for architecture sign-off

- Browser-final authoritative ACK path into LiveKit Agents `lk.chat`: verify exact SDK text handling and either implement documented transport protocol or explicit authenticated control channel in future execution.
- Echo discrimination under speaker mode cannot be guaranteed by browser recognition results; design graceful bounded mitigation based on G50 evidence.
- Timer event clock/source, recoverable vs confirmed disconnect debounce, TTS interrupt actual audible observation and expiry during retry.
- Edge online text stream chunking vs decoded PCM, cancellation; legal/privacy; auth/security and scoring validation.
- These diagrams are **expected contracts, not observed runtime traces**.
