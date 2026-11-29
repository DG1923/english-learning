# S02 `#28`–`#31` — Recovery acceptance protocol / oracle (planning + verification design only)

**Status:** `PLANNING_VERIFICATION_DESIGN__ORACLE_DEFINED__ALL_NOT_RUN`
**Branch:** `voice-28` · **Authoring date:** 2026-11-29 · **One writer:** this workstream only.
**Integration base:** `8345ef45d6ef5e4e2ac63a219203b855e1bd6800` (the integration baseline named by the root `tasks/plan.md`, read-only; merged into this branch as a clean baseline sync, no reset/force). Pre-merge authoring head: `e48c3252b234ce83a10eb70a4459408d77d54b08` (`#47` vectors). Head after the integration-baseline merge, before this doc-only commit: `aba8b0286527cbe38e8ef4d6b81a5f196addc09d`.
**Scope:** S02 Recovery (`#19`) Dev Tasks `#28`–`#31`. Design of acceptance oracles, evidence tiers, instrumentation and reporting scope. **No Executor, production code authored here, deployment, real credentials, external provider calls, load on funded production, PR or publish.** The integration-baseline merge is a lineage sync only and grants no gate.
**Gate labels:** `GATE_T_PENDING` · `GATE_R_PENDING` · `GATE_P_PENDING` · `ARCHITECTURE_ADR_DRAFT__OWNER_APPROVAL_REQUIRED` · `GATE_E_NOT_AUTHORIZED` · `GATE_V_NOT_RUN`.

## 1. Authority, non-duplication and what this document is not

This is an **oracle projection** for the S02 recovery workstream. It consumes, and does not redefine, the following records:

| Source (read-only) | What it owns | What this document does **not** do |
|---|---|---|
| Root `tasks/plan.md` + `tasks/todo.md` (`8345ef4`) | S02 lane, S02-1/S02-2, DoD, 10/25/50/100 × 10-turn reporting requirement | Re-plan lanes, change base, grant execution |
| [`s01-voice-session-turn-contract.V1.md`](s01-voice-session-turn-contract.V1.md) + [`s01-voice-session-turn.fixture.json`](fixtures/s01-voice-session-turn.fixture.json) (`#37`/`#75`) | Session/turn ID algebra, epoch algebra, event vocabulary, deterministic traces T1–T5 | Redefine IDs, events, epoch rules or commit/cancel sequencing |
| [`s02-voice-recovery-vectors.fixture.json`](fixtures/s02-voice-recovery-vectors.fixture.json) (`#47`, commit `e48c325`) | Four recovery vector families, boundary policies, expected observable results | Add new vector families, claim any vector ran, resolve its OPEN items |
| [Canonical Functional Spec v2.1](../documents/voice-speaking-coach-production-spec-v2.md), [Feature scenarios v2.1](../voice-coach/FEATURE-ACCEPTANCE-CASES-V2.1.md), [Gate T contract](../voice-coach/ACCEPTANCE-CONTRACT.DRAFT.md), [GT decision pack](../voice-coach/GATE-T-OPEN-DECISIONS.PROPOSED.md), [DECISIONS](../documents/DECISIONS.md) | Owner-approved product behavior, scenario IDs, approved numeric acceptance values, open decisions | Approve new thresholds, close OPEN decisions, declare PASS |
| [`s72-shared-identity-prerequisite.DRAFT.md`](s72-shared-identity-prerequisite.DRAFT.md) (`#72`), [`s72-shared-identity-implementation.md`](s72-shared-identity-implementation.md) (`#77`, now on integration), [`s04-review.md`](s04-review.md) (`#61`) | `#72` planning options; `#77` landed OIDC auth on integration (default-off, S256 PKCE, opaque sessions, `(issuer, subject) → owner`) and defines a downstream contract for `#23`/`#35` | This document consumes that identity fact **by reference**; it does not reselect a credential, mint tokens, consume Voice identity, fix deployment policy, or assert cross-account runtime proof. Actual Voice integration (`#23`) and deployment policy are **pending** |
| [Q-01..Q-08 protocol](../voice-coach/GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), [ML-04](../voice-coach/minilabs/ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md), [ML-05](../voice-coach/minilabs/ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md), [ML-06](../voice-coach/minilabs/ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md) | Ledger schema, latency/barge-in methods, load/resource metrics, reconnect fault cases | Execute minilabs, treat designs as measured evidence |

**Explicit non-claims:** no acceptance/oracle case in this protocol has run (only the read-only fixture-integrity and QA-checker self-test described in §5.3); no physical audio was captured; no server, provider or LiveKit call was made; no real or synthetic learner audio file is created here; no gate is passed by authoring this document. Ticket-level attribution of the four scenario families to a specific issue number is taken from the assigned S02 brief and the S02 plan's `#28/#29/#30 → #31 integration` ordering; it is **not** an independently verified issue-tracker read (no external calls authorized).

### 1.1 Coverage map (the four assigned families)

| Family in this protocol | Reused `#47` vectors | Reused v2.1 / Gate T scenarios | S02 ticket coverage |
|---|---|---|---|
| F-A: brief pause and single turn (natural hesitation + manual pause) | `S02-HES-01`, `S02-HES-02` (+ `S02-DUP-01/02/03` for single-commit fence) | `F03-08`, `TURN-01/02/03`, `T1_NORMAL_TWO_TURN`, `F06-03/04`, `CF-02` | `#28` deterministic fixture; `#29` state contract (provisional attribution) |
| F-B: barge-in fences stale audio | `S02-STALE-01` | `F03-01..07`, `CF-01`, `T-04/T-05`, `Q-03` | `#28/#29`; physical proof waits on `#25/#26` |
| F-C: timeout / overload | — (no `#47` vector; defined from gate/ML docs) | `F08-04`, `F11-01/02`, `ML-04 R-00..R-06`, `Q-02` failure ledger | `#30` |
| F-D: reconnect, expiry and retained transcript | `S02-REC-01..04` | `T4_RECONNECT_THEN_EXPIRY`, `F06-05..09`, `F05-05`, `CF-03/04`, `Q-04`, `Q-05` | `#31` (integration only after a real S01 session exists) |

## 2. Evidence tiers — keep them strictly separate

| Tier | Name | What it may prove | What it must never be called | Current state |
|---|---|---|---|---|
| **A — synthetic fixture (L1/L2)** | Deterministic event timelines from `#37`/`#47` with synthetic IDs and no transport, no server call, no audio | Event ordering, epoch fencing, commit/cancel algebra, boundary policy, metric/oracle arithmetic | Real WebRTC behavior, audible stop, latency, capacity | **Defined; NOT_RUN** |
| **B — live WebRTC staging (L2)** | Authenticated synthetic accounts in an isolated staging room; real room join/jwt/reconnect fault injection; injected/replayed finals; no real learner audio, no funded production | Transport/app-ACK distinction, room ownership, reconnect lifecycle, error taxonomy, bounded admission | Physical barge-in, echo, speech-end→audible latency, supported capacity | **Not executed; no authorization** |
| **C — physical G50 (L3)** | Real human speech into a physical mic and physically audible playback on the declared audio route, with independent observer | Real acoustic barge-in/echo, first-audible timing, audible-stop timing | A tier-A/B result relabelled as physical; `lk.chat` fake; synthetic STT injection; HTTP 200 or "room connected" as voice proof | **NOT_RUN; Gate 50 NOT PASS** |
| **D — independent human/scoring review (L4/S)** | Blinded expert / security-privacy review of retained text evidence and consent | Coaching/scoring quality, privacy and auth boundary | Audio latency or transport security unless separately audited | **Not in S02 scope; pending** |

**Anti-bypass rules inherited from gate guidance:** a transport 200 is not `TurnAccepted`; a cancel call or queue flush is not `OutputStopped`; a timeout is a failure, never `latency = 0`; failed/timeouts are retained in the attempted denominator; no silent provider/model swap; no raw learner audio persisted; no cross-host timestamp subtraction without calibration.

## 3. Oracles

All oracles below use the `#37` event envelope and epoch algebra by reference: `response_epoch = 0` means no active response; `start(old → old+1)` makes that epoch active; `cancel/end(old → old+1)` fence `old` and leave no active response; `(session_id, session_epoch)` is never reused. Synthetic common state: `owner_id=own-s01-a`, `session_id=sess-s01-0001`, `room=room-s01-0001`, `session_epoch=1`, reconnect precondition = `#37` T1 continuation with active `response_epoch=3`.

### F-A — Brief pause and single turn

**A1. Natural hesitation must not commit a turn or force a correction** (reuse `S02-HES-01`, concrete `@1100ms` and `@500ms` runs).
- *Given* an active authenticated session and `FirstAudibleObserved`/`TimerStarted` already emitted; interim captions `seg-a`, `seg-b`.
- *When* a 500 ms or 1100 ms inter-phrase gap emits `SttInterim` only, then one `SttFinalProposed(turn-s01-0001, stt_epoch=1)`.
- *Then* `committed_turns=0`, `response_epoch=0`, `forced_correction=false` during the gap; one `TurnAccepted` **before** any LLM call; one `ResponseControl.start(old=0 → 1)`; exactly one active response. Interims are transient and never authoritative. No second commit keyed by a different text on the same `turn_id` (`S02-DUP-02`).
- *Negative control*: a duplicate same-text final → `TurnDuplicate`, no second response (`S02-DUP-01`); a stale-`stt_epoch` final after recognizer restart → `TurnRejected`, zero model calls (`S02-DUP-03`).
- *Tier*: A fixture; B may replay finals through the supported app path; C uses scripted human pauses. The QA pack's 1 s / 2 s pause scripts are separate existing definitions, not new thresholds invented here.
- *Open*: early-cutoff rate has no approved numeric PASS criterion; the scripted physical dataset and its evaluation rule remain to be signed off.

**A2. Manual Pause does not split or complete a turn** (reuse `F06-03/04`, `CF-02`).
- *Given* timer active and tutor or learner speaking, with a queued/in-flight response.
- *When* Pause is requested, then Resume.
- *Then* wall clock and conversation freeze; no new committed turn after the paused boundary; remaining duration resumes exactly once; no ghost TTS on resume. Timer start event remains `FirstAudibleObserved`, never token mint, first PCM or first LLM token.
- *Negative control*: duplicate Pause/Resume callbacks produce no double timer start and no negative countdown.
- *Open*: `OPEN-PAUSE-INFLIGHT-AUDIO` (`#47`) — cancel vs resume of audible/interim-pending audio is a review blocker, **not** decided by this protocol. Do not encode an invented chunk policy.

### F-B — Barge-in fences stale audio

Reuse `S02-STALE-01` verbatim as the deterministic spine:
1. `TurnAccepted(turn-s01-0001)` → `ResponseControl.start(old=0 → 1)`, PCM epoch 1 playing.
2. `SpeechCandidate` → `InterruptConfirmed` → `ResponseControl.cancel(old=1 → 2)` (canonical `ResponseCancelRequested`); epoch 1 fenced, no active response at 2.
3. Late PCM `epoch=1, audio_chunk_seq=1` → `StaleAudioDropped`, `published=false`, reason `epoch_not_current`.
4. `OutputStopped` from **observer** measuring physical audible stop; never inferred from `tts.cancel()` or a queue flush.
5. New `SttFinalProposed(turn-s01-0002)` → `TurnAccepted` → `start(old=2 → 3)` → new audible response.

- *Approved thresholds (NOT measured)*: intentional barge-in success **≥95%**; audible agent-stop **p95 ≤500 ms** from learner onset to physical silence; echo/noise negative control **≥95%** no false learner turns; intentional interruptions **≥95%** accepted. Cohort definition from `Q-03`: per audio route 40 intentional interruptions + 40 AI-only/noise controls, 160 specialized trials, quiet/moderate-noise split; browser-version allocation still OPEN.
- *Negative controls*: AI self-echo, filler, cough/background noise or a backchannel "mm-hmm" must not create a destructive learner turn. "Drop all finals while speaking" and "accept all echoes" both fail one side of the oracle.
- *Evidence separation*: tier A proves only epoch fencing; real cancel/audible-stop proof waits on S01 `#25`/`#26` and a tier-C cohort. `StaleAudioDropped` in a fixture is not `OutputStopped`.
- *Open*: onset/offset instrumentation and observer independence, scripted utterance lengths, ambient noise method, backchannel classification/adjudication, and the exact capture of `first_audible`/`audio_stop` clocks.

### F-C — Timeout / overload

**C1. Timeout.**
- *Given* a learner final accepted (`TurnAccepted` emitted before any model call).
- *When* no correlated audible response appears within the **10 s observation timeout**.
- *Then* the attempt is a **failure** with typed reason (`timeout`, `stt_error`, `no_audio`, `wrong_turn`, `stale_audio`, `invalid_protocol`, `overload`); it stays in the attempted denominator; no `latency = 0`, no retry-until-green, no infinite response, no zero-byte "success" from a malformed/empty Edge stream; a visible recoverable state is shown.
- The 10 s value is a **classification deadline**, not a latency target and not a maximum permitted p95.

**C2. Overload / admission.**
- *Given* increasing concurrent sessions and a bounded queue/admission policy.
- *When* capacity is reached or a provider times out/throttles.
- *Then* new sessions are rejected with an explicit retryable/BUSY state; no unbounded audio/PCM/text queue; no silent dropped final; no silent downgrade to text-only or unapproved provider; in-flight epochs are fenced and resources reclaimed; failures/timeouts remain counted.
- **There is no approved supported-concurrency number and no approved queue/timeout size.** `1 → 2 → 3 → 4` is a candidate research staircase from ML-04, not an acceptance threshold. The 10/25/50/100 probe (§5) is a reporting scope only; a pass/fail capacity claim at any level requires a separate owner decision.
- *Negative controls*: aborted/timeout synthesis leaves no orphan decoder task or retained output; event loop stays responsive; no destructive OOM on a shared host; no silent masking of failures.
- *Open*: admission limits, queue bounds, safety memory reserve, failure-rate ceiling under overload, provider rate limits, and product UX for an overloaded session.

### F-D — Reconnect, expiry and retained transcript

1. **Inside grace** (`S02-REC-01`, 4999 ms): `ReconnectPending` does not change epochs; authenticated recovery re-verifies identity **and room ownership**; `ReconnectRecovered` continues the **same** `session_id`/`session_epoch` (active epoch 3), with no new turn, no duplicate agent or response.
2. **Outside grace** (`S02-REC-02`, 5001 ms + confirmed loss): terminal `SessionTerminated(reason=confirmed_disconnect)`, no report, no bounded-turn completion, no resurrection; later finals → `TurnRejected(reason=terminal)`, later PCM at epoch 3 → `StaleAudioDropped(published=false)`.
3. **Exactly 5000 ms** (`S02-REC-03`): `ReconnectRecovered` and `ConfirmedLost` are competing input candidates; exactly one wins, no dual ACTIVE session. The winner is `OPEN__NOT_SELECTED_BY_THIS_FIXTURE`; do not record a PASS for either branch.
4. **Terminal collision** (`S02-REC-04`): owner-approved precedence `manual end > confirmed disconnect > expiry > new turn`; under the proposed application with all four events at the same timestamp the selected reason is `manual`, no report, no new turn, monotonic terminal fence. The *atomic same-timestamp tie-break and cleanup SLA* remain `PROPOSED__OWNER_DECISION_OPEN`. Expiry as sole boundary: bounded active epoch-3 turn completes, `ResponseControl.end(old=3 → 4)` fences output, visual-only `ReportReady` (evidence-gated), then `SessionTerminated(reason=expiry)`.
5. **Retained transcript oracle:** for (1), committed turns and their `turn_id`/text in the same session remain contiguous after recovery — no duplicate commit, no lost committed turn, no injected turn from a stale recognizer (`S02-DUP-03`); for (2)/(4), no transcript entry is accepted after the terminal fence; for expiry-only, any displayed report is visual-only and evidence-gated (≥60 s valid learner speech eligibility for scoring; missing evidence → `N/A`, never an invented score). Text persistence follows consent: both save-opt-ins default OFF; opt-in transcript/report retained ≤30 days; authenticated deletion completed within 7 calendar days in application-controlled stores/caches; no raw learner audio persisted. The exact policy for partial transcripts/progress after a confirmed disconnect is **OPEN** (`DECISIONS` Gate 13 "not yet approved" list; `#47` OPEN items) — this protocol does not choose it, and the recorded Gate 13 vs canonical-5 s-grace divergence stays as documented in [`#37` contract §6](s01-voice-session-turn-contract.V1.md).
- *Open items reused verbatim*: `OPEN-RECONNECT-EXACT-BOUNDARY`, `OPEN-DISCONNECT-CONFIRMATION-EVENT`, `OPEN-ATOMIC-TERMINAL-TIEBREAK`, `OPEN-PAUSE-INFLIGHT-AUDIO`; plus disconnect debounce/cleanup timing, delayed-event handling against server clock, and reconnect under the constrained network profile.

## 4. Physical configuration and browser versions (tier C)

Owner-approved **scope only** — not execution:

| ID | OS | Chrome Desktop | Input / output |
|---|---|---|---|
| G50-W1 | Windows 11 25H2 x64 | newest Stable | USB headset + mic |
| G50-W2 | Windows 11 25H2 x64 | newest Stable | laptop mic + speakers |
| G50-W3 | Windows 11 25H2 x64 | immediately previous Stable | USB headset + mic |
| G50-W4 | Windows 11 25H2 x64 | immediately previous Stable | laptop mic + speakers |

**Manifest captured on every run:** full OS build; Chrome full version/patch; hardware model and acoustic route; browser STT provider/mode/language; LiveKit client/agent versions; Ollama/Qwen 2.5 0.5B digest; Edge TTS version; network profile with measured RTT/jitter/loss; code SHA; observer clock IDs and measured synchronization tolerance; QA reviewer identity; all attempts including failures.
**Rules:** if the immediately previous Stable cannot be reproduced safely → mark **BLOCKED**; never substitute Canary/Beta or silently skip a row. Other browsers are outside the initial matrix. Network profiles: local baseline + constrained; the constrained target (RTT 150 ms, jitter 30 ms, loss 1%, up 1 Mbps, down 3 Mbps) is an acceptance **design target**, not a verified injected condition — shaping tool/topology and calibration remain OPEN (GT-01).

## 5. Instrumentation and reporting scope: 10 / 25 / 50 / 100 concurrent sessions × 10 turns each

**Nature of this scope:** the root S02 DoD asks for separate reporting of live-WebRTC physical results and of load at 10/25/50/100 sessions with 10 turns each. This is a **controlled staircase and reporting scope**, **not** an approved capacity, not a PASS threshold and not permission to load funded production. Run only in an isolated staging/lab envelope with synthetic accounts, bounded queues, safe stop and explicit memory/CPU headroom; stop early on overload or OOM risk. Report capacity only within the tested envelope; otherwise `CAPACITY_UNDETERMINED`.

**Denominator per level:** 10/25/50/100 sessions × 10 turns = **100 / 250 / 500 / 1000 attempted turns** respectively. Every scheduled attempt ID is retained; failures, timeouts, missing timestamps and censored observations are reported separately, never deleted or converted to zero.

**Per-attempt ledger fields (design schema, not a runtime schema):** `run_id`, `attempt_id`, `code_sha`, `session_id`, `session_epoch`, `turn_id`, `response_epoch`, `g50_config` (or `lab_config` for non-physical levels), `network_profile`, `chrome_full_version`, `os_full_build`, `audio_input_output`, `browser_stt_provider`, `speech_end_observer_ms`, `first_audible_observer_ms`, `observer_clock_id`, `provider_final_event_ms`, `status`, `failure_reason`, `shape_verified`, `observer_attestation_id`. Add load-level fields: `active_sessions`, `attempted_turns`, `successes`, `failures_by_reason`, `overload_rejections`, `queue_depth`, `event_loop_lag`, `cleanup_latency`, `OOM_restart_count`.

**Metric semantics:** `speech_end` = learner's actual speech end (not browser STT final time); `first_audible` = physical observer at playback (not Ollama first token, Edge first chunk or LiveKit publish event). `latency = first_audible - speech_end` is computed only for **successful, calibrated** attempts with both valid timestamps. Report **p50 and p95** pooled and per level, and, for tier C, per G50 row and network profile. The p95 estimator (nearest-rank vs interpolated), equality/rounding rule, independence of repeats and sample uncertainty must be **declared before measurement** — currently OPEN (Q-02). Cross-host timestamps are not subtracted without calibration. Timeouts remain failures (`timeout10s`), never `latency = 0`.

**Resource/instrumentation set (reuse ML-04 / STT resilience ADR):** `MemAvailable`, `MemTotal`, swap used, per-process RSS/PSS, container current/peak memory, CPU utilization and throttling, per-process CPU, Ollama load/unload state and model context, LiveKit worker job count/queue, active/pending connections, WebRTC reconnections, sockets/fds, event-loop lag, TTS encoded/decoded buffers, largest response-epoch queue, session cleanup latency, OOM/restart count, `session_rejected_overload`, `turn_duplicate_suppressed`, `stale_audio_dropped`, error taxonomy and the full success/failure denominator. No raw audio or learner text in telemetry.

### 5.1 Existing thresholds — reported, not invented

| Value | Source / status | Caveat still OPEN |
|---|---|---|
| p95 speech-end → first audible **≤ 2 s** | Gate 49 / T-03 / GT-02 — **owner-approved target, not observed** | timestamp handshake/calibration, estimator, censoring and failure ceiling |
| Barge-in success **≥ 95%**; audio-stop **p95 ≤ 500 ms** | T-04 / GT-03 — approved, **not measured** | onset/stop instrumentation, cohort details, browser allocation |
| Echo/noise negative **≥ 95%**; intentional interruption **≥ 95%** | T-05 — approved, **not measured** | denominator, quiet/noisy trial conditions |
| Unsuccessful **≤ 5% overall**, **≤ 10% per G50 row**, **≥ 45 valid/50 per row** | GT-02 — approved design values, **not measured** | censored/invalid attempt policy, composite metric implementation |
| **10 s** observation timeout | Q-02 / GT-02 — classification deadline | not a latency target; sentinel/composite treatment PENDING |
| **100%** deterministic no session resurrection / no duplicate response | T-06 — approved | debounce, disconnect confirmation timing |
| Precedence `manual end > confirmed disconnect > expiry > new turn` | T-07 — approved | atomic same-timestamp tie-break, cleanup SLA |
| **200** physical attempts, 50 per W1–W4, 25+25 baseline/constrained | T-01 / GT-01 — approved design | exact builds, shaping calibration and run evidence pending |
| Transcript/report **≤ 30 d**, deletion **≤ 7 calendar days**, both opt-ins OFF, no raw audio | T-09 — approved | UX/disclosure, backup propagation, provider terms |
| **≥ 60 s** valid learner speech for eligibility | Gate T / canonical spec — approved | validity filter computation |
| **5 s** reconnect grace | canonical v2.1 / GT-04 — approved design | exact boundary, confirmation event, cleanup timing |

**No threshold is defined here for:** supported concurrent-session capacity at 10/25/50/100, queue limits/timeouts, early-cutoff rate, overload failure ceiling, p95 estimator choice, or early-cutoff/backchannel tolerances. Any such number must come from an explicit owner decision.

### 5.2 Historical lab evidence — context only, not S02 proof

[`s01-voice-session-turn-contract.V1.md` §7](s01-voice-session-turn-contract.V1.md) records an unpublished local lab draft (not in this repo, not copied/staged) reporting 10/25/50/100 **independent synthetic 10-turn sessions**, staggered arrivals, one in-flight turn per session, 12 s first-PCM client deadline, WSL Debian 3 vCPU / 3,917 MiB, warm-up not excluded, one run per level, remote Gemma 4 E4B + local Pocket TTS 18M. Reported end-of-speech → first-PCM estimates: **5.334 / 12.613 / 13.221 / 13.216 s**; the estimate adds a 1.4 s endpointing delay and **excludes LiveKit media and browser playout**; no turn met the 2 s reference; success-only tails at 50/100 are too sparse for capacity claims; the remote inference host was not instrumented. It is **not** product E2E, not Gate V evidence, not coaching-first measurement and not a change to the owner-selected Edge TTS direction. It is cited only to explain why 10/25/50/100 reporting must use a fresh, instrumented, privacy-safe protocol rather than extrapolate prior numbers.

**Threshold separation (owner direction):** every number in §5.1 is an owner-selected Voice Coach **v2.1** acceptance target from the canonical spec and `DECISIONS` GT/T values. The Gemma/Pocket lab draft above carries its **own** draft targets (12 s first-PCM client deadline, 2 s reference, 5.334 / 12.613 / 13.221 / 13.216 s observations on a different host and surface) and is cited **only** as context. The root plan directs keeping the proposed Gemma/Pocket direction separate from the locked LiveKit / Ollama Qwen / Edge TTS Blueprint stack; this document neither merges the two number sets nor adopts a capacity figure from the lab. The 10/25/50/100 levels are a **reporting scope only** (100 / 250 / 500 / 1000 attempted turns), never a supported-concurrency claim, queue/timeout budget or PASS threshold.

### 5.3 Source/SHA comparison and safe fixture execution check

Provenance was compared against the original sources and git SHAs; no source file was edited to make numbers agree.

| Artifact read-only | Verified SHA / source | What was checked |
|---|---|---|
| Root integration baseline (external to this checkout) | `tasks/plan.md` names `8345ef45d6ef5e4e2ac63a219203b855e1bd6800`; its S02 DoD asks for separate physical-WebRTC and 10/25/50/100 × 10-turn reporting | Merge base `47f1fde545d56da38a6af06d32e322c5d5f2b2ad`; clean merge, no reset/force; no new threshold inferred |
| `#75` contract / fixture | commit `47f1fde545d56da38a6af06d32e322c5d5f2b2ad`; fixture blob `a878cf096200004dbf25d00e024f6f22d15db30e` | 5 s grace, precedence `manual end > confirmed disconnect > expiry > new turn`, Gate 13 divergence recorded OPEN |
| `#47` vectors | commit `e48c3252b234ce83a10eb70a4459408d77d54b08`; fixture blob `9ae3b505234fc585d3e3047b03d0b20955b024a6` (identical on integration via `cfc9b4a`, so no merge overlap) | four open-item IDs, `S02-REC-03` winner `OPEN__NOT_SELECTED_BY_THIS_FIXTURE`, `S02-REC-04` `runtime_assertion_made=false` |
| `#77` identity | commit `4da3dffa2183bfec9a307c3722ed96aea43d51ae`; report `docs/contracts/s72-shared-identity-implementation.md` | OIDC implementation landed on integration; default-off; Voice consumption (`#23`) and deployment policy still pending |
| This protocol draft | pre-edit blob `cc1c68f6516c3e86869c30b8e034daa4f43307fd` | edited here; the committed blob is reported as evidence, not self-certified |

**Safe fixture execution check (read-only, synthetic, no transport/server/audio):** both `s01-voice-session-turn.fixture.json` and `s02-voice-recovery-vectors.fixture.json` were parsed as JSON and structural invariants asserted — all four `open_items_proposed` IDs present, `case_result_policy.runtime_pass_claimed=false`, `S02-REC-03` winner still `OPEN__NOT_SELECTED_BY_THIS_FIXTURE`, `S02-REC-04` `runtime_assertion_made=false`, and every vector `status=NOT_RUN`. Result: **PASS**. The QA-pack checker self-test (`docs/scenarios-testing/voice-agent/voice-agent-qa-pack/test_gate_checker.py`) also ran: **16 tests OK, exit 0**; it validates anti-bypass evidence handling only and is **not** S02 recovery runtime proof. Neither check starts a server, provider call, real or synthetic audio stream, or funded load.

## 6. Decision-ready proposals for the four OPEN items (owner choice not made here)

Each proposal below is a **review package**, not a selection. It states the unresolved question, neutral candidate options, a deterministic oracle that can be replayed from the `#47` fixture, and the tradeoffs the owner must weigh. **No option is adopted, recommended as an owner decision, encoded as a PASS, or written into the fixture**; the four IDs stay `PROPOSED__OWNER_DECISION_OPEN` / `OPEN__NOT_SELECTED_BY_THIS_FIXTURE` until an owner records a choice in the canonical spec and `DECISIONS`. These are engineering choice shapes only; they do not reopen approved product behavior (Gate 13 "end on disconnect", the approved precedence order, the 5 s grace value, or the v2.1 thresholds).

### P1 — `OPEN-RECONNECT-EXACT-BOUNDARY` ("5 s equality"; `S02-REC-03`)

- **Question:** at exactly `t = 5000 ms` with both `ReconnectRecovered` and `ConfirmedLost` offered as input candidates, which single outcome is observed?
- **Candidate A — inclusive grace (`t ≤ 5000 ms` → recovery wins).** *Oracle:* replay `S02-REC-03` with both candidates stamped 5000; assert exactly one `ReconnectRecovered`, same `session_id`/`session_epoch`, no new turn, no dual ACTIVE; the `ConfirmedLost` candidate is ignored. *Tradeoff:* favors continuity and keeps the active epoch-3 turn; a recovery on the exact tick can mask a genuine disconnect, and the rule depends on calibrated server-clock comparison.
- **Candidate B — exclusive grace (`t < 5000 ms` → confirmed loss wins).** *Oracle:* same replay; assert `SessionTerminated(reason=confirmed_disconnect)`, monotonic terminal fence, no report, no resurrection; the `ReconnectRecovered` candidate is ignored. *Tradeoff:* deterministic clean termination; a recovery arriving on the tick loses the session; same clock-calibration dependency.
- **Candidate C — total-order key in one reducer** (e.g. `(grace_deadline_ms, event_seq, event_id)`), independent of inclusive/exclusive wording. *Oracle:* replay both candidates in both arrival orders at 5000; assert the same selected outcome and no dual ACTIVE in either order, then assert the invariants of the selected branch. *Tradeoff:* removes wall-clock equality sensitivity; requires a monotonic server event sequence and a reviewer-approved key; does not by itself choose recovery over termination.
- **Invariants common to all:** exactly one outcome, no dual ACTIVE session, monotonic epoch fence, no PASS claim. Evidence tier A only.

### P2 — `OPEN-DISCONNECT-CONFIRMATION-EVENT` (`S02-REC-02`, CF-05, GT-04)

- **Question:** after the 5 s grace, which observable event promotes `ReconnectPending` to `ConfirmedLost` / `SessionTerminated(reason=confirmed_disconnect)`?
- **Candidate A — transport disconnect signal plus 5 s debounce.** *Oracle:* inject a transport `Disconnected` at 5001 ms with no authenticated recovery; assert terminal reason `confirmed_disconnect`, no report, no resurrection. Negative control: Chrome STT `onend` / provider error while WebRTC stays connected must **not** terminate (CF-05). *Tradeoff:* uses a real transport signal; susceptible to flaky-signaling false positives and observer/clock attribution.
- **Candidate B — server-side reconnect deadline as sole confirmation.** *Oracle:* withhold recovery past 5000; assert terminal exactly at the deadline without an explicit transport event; negative control: authenticated recovery at 4999 → no terminal. *Tradeoff:* server-authoritative and simple; can terminate during a recoverable blip if the deadline clock is wrong.
- **Candidate C — explicit app `ConfirmedLost` only after transport loss and failed deadline re-verification.** *Oracle:* assert terminal only when both signals hold; negative control: transport loss with valid re-auth inside grace → no terminal. *Tradeoff:* most conservative; needs two correlated signals and a verified identity/room path (available conceptually from `#77`, but not consumed by Voice).
- **Invariants common to all:** no report on confirmed disconnect, no bounded-turn completion, no late final/PCM accepted after the fence; no choice about partial-transcript availability is made here.

### P3 — `OPEN-ATOMIC-TERMINAL-TIEBREAK` (`S02-REC-04`, T-07 / CF-03 / CF-04)

- **Question:** how is the owner-approved precedence `manual end > confirmed disconnect > expiry > new turn` applied **atomically** when all four arrive at one timestamp, and what is the cleanup SLA? The precedence order itself is **not** re-opened.
- **Candidate A — single reducer, batch and sort same-timestamp inputs by precedence + stable event id, emit one terminal transition.** *Oracle:* replay `S02-REC-04` under all input permutations; assert identical `SessionTerminated(reason=manual)`, one monotonic fence, no report, no new turn, one `TurnRejected`, no stale publish in every order. *Tradeoff:* strongest determinism; needs a stable event id and one authoritative reducer.
- **Candidate B — first-arrival wins, later same-timestamp inputs treated as already-fenced duplicates.** *Oracle:* replay adversarial orderings; the oracle **fails** if two orderings select different terminal reasons, so it proves only that arrival must be deterministic. *Tradeoff:* simplest; pushes determinism onto transport ordering, which is not guaranteed.
- **Candidate C — two-phase reserve-then-fence with an explicit cleanup SLA.** *Oracle:* assert no second terminal during cleanup, resources reclaimed within the SLA, all late callbacks fenced. *Tradeoff:* explicit cleanup accounting; added latency and complexity. The numeric SLA is **OPEN** and is not invented here.
- **Invariants common to all:** exactly one terminal reason, no dual ACTIVE, monotonic fence, report only on normal expiry, no late commit or publishable audio.

### P4 — `OPEN-PAUSE-INFLIGHT-AUDIO` (F06-03/04, CF-02, GT-05)

- **Question:** at Pause while a response is audible or an STT interim is pending, what happens to in-flight audio and the pending interim?
- **Candidate A — fence the active response epoch (cancel), drop pending audio and interim; Resume restarts only the preserved remaining duration.** *Oracle:* replay CF-02 with queued PCM + pending interim; assert no ghost TTS after Resume, wall clock and conversation frozen during Pause, exactly one remaining-duration resume, no new committed turn, late PCM → `StaleAudioDropped`. *Tradeoff:* simplest and leak-safe; the learner loses a partially heard sentence.
- **Candidate B — suspend playback at a chunk boundary and resume the same response epoch after Resume.** *Oracle:* assert playback resumes exactly once from the suspension point, no duplicate chunk, epoch unchanged, no ghost TTS; needs a pause-aware decoder/buffer (blocked on `#26`). *Tradeoff:* more natural continuity; higher leak/desync risk and adapter work.
- **Candidate C — fence, then replay from a fresh response epoch with a short continuation.** *Oracle:* assert a new `ResponseControl.start(old → old+1)`, old chunk dropped, one audible continuation, no new learner turn. *Tradeoff:* clear epoch lineage; extra synthesis and a product wording choice that remains an owner decision.
- **Invariants common to all:** timer/conversation freeze, no new committed turn after the paused boundary, no double timer start, no negative countdown, no ghost TTS. No chunk-level policy is encoded in the fixture.

**Selection gate:** an owner records one option per ID in the canonical spec and `DECISIONS`; only then may the corresponding fixture `OPEN` field be updated and a tier-A replay claimed. Until then every proposal is `NOT_RUN` and no gate advances.

## 7. Dependencies and shared ownership

| Dependency | What S02 needs from it | Status |
|---|---|---|
| S01 `#37` / `#75` contract + fixture | ID algebra, epoch algebra, event vocabulary, T1 state (active epoch 3) reused by `#47`/this protocol | Planning fixture defined; runtime waits on `#23` |
| S01 `#23` authenticated voice session contract | Server-minted session, owner-bound room, verified join; no caller-supplied identity | Not landed; runtime proofs BLOCKED |
| S01 `#25` (LLM adapter) / `#26` (PCM stream + cancel) | Real provider cancellation and physical audible-stop evidence for F-B | Not landed; tier-C stale-audio stop BLOCKED |
| `#72` shared verified identity (`#77` OIDC on integration) | One internal owner for session and room; fail-closed denials; no caller-supplied `user_id`/`owner`/`room` | OIDC implementation landed via `#77` (default-off, local synthetic issuer tests; see `s72-shared-identity-implementation.md`). Voice consumption (`#23`), live deployment policy and cross-account runtime proof are **BLOCKED/pending** in S02; no token minted here |
| `#61` S04 review contract | Same internal owner, owner-scoped `404`, idempotency scope; transcript/report retention/deletion behavior | Separate worktree; not edited here |
| Room ownership | `room = session_id` server-associated with the verified owner; reconnect must re-verify owner **and** room; no token mint for a foreign room | Contract defined; production route/TTL **OPEN** (6 h dev value is not approved) |

**Shared Voice state ownership / writer rule (from root `tasks/plan.md`):**
- **S01 owns** the session/turn contract, the room grant, and the common Voice component/session state reducer. S02 consumes these by reference and **does not edit** S01-owned contract or state files.
- **S02 owns** recovery logic, turn-interrupt verification, the `#47` vectors and this protocol/oracle. Recovery behavior changes belong to S02 Dev Tasks only.
- **UI worktree owns** `App.tsx`, nav and design tokens; do not edit them from `s02-recovery`.
- **One writer and one WIP per worktree.** If `#28/#29/#30` and an S01 ticket both need the same Voice module, the writer is assigned explicitly per file before either edit; no simultaneous writers. `#31` is integrated only after a real S01 session exists and the earlier gates are satisfied.
- Verification layer uses Agent Skills / an independent OpenCode session; implementation Executor is a separate, currently unauthorized phase.

## 8. Execution order and exact blocked conditions

1. **Tier A** — define/derive deterministic oracles from `#37` + `#47` (this document). Allowed now; all results `NOT_RUN`.
2. **Tier B** — live WebRTC staging, synthetic accounts, real join/reconnect fault injection. **BLOCKED** until `#23` lands and consumes the `#77` identity implementation, deployment policy is fixed and reconciled into the canonical spec/Decision Log, and a default-off staging slice is authorized. No funded production, no real credentials, no PR.
3. **Tier C** — physical G50 cohort and 10/25/50/100 load reporting. **BLOCKED** until Gate T/R/P and Architecture approvals, a separate Gate E Go/No-Go, `#25/#26` real cancellation, exact OS/Chrome/device builds, calibrated observer and network method, and a predeclared p95 estimator. Never extrapolate capacity from a different host or from `lk.chat` fakes.

**Exact open / blocking conditions (must not be silently resolved here):** decision-ready review packages with testable oracles and tradeoffs are in §6 (P1–P4); none selects an owner choice.
- `OPEN-RECONNECT-EXACT-BOUNDARY` — outcome at exactly t=5000 ms; deterministic reviewer-approved tie-breaker required; no dual ACTIVE session; winner not selected.
- `OPEN-DISCONNECT-CONFIRMATION-EVENT` — which event constitutes confirmed disconnect and the exact boundary/cleanup policy.
- `OPEN-ATOMIC-TERMINAL-TIEBREAK` — atomic same-timestamp application of the approved precedence and cleanup SLA.
- `OPEN-PAUSE-INFLIGHT-AUDIO` — cancel/resume policy for audible or interim-pending audio at Pause.
- GT-01 constrained-network profile calibration; GT-02 percentile estimator, censoring/failure computation and composite metric; GT-03 onset/offset instrumentation, cohort and browser allocation; GT-04 disconnect debounce, delayed-event handling and cleanup; GT-05 exact race semantics and the active-turn bound.
- No owner-approved supported-concurrency cap, queue/timeout budget, early-cutoff threshold or overload failure ceiling; 10/25/50/100 is reporting scope only.
- Exact transcript/progress availability after confirmed disconnect is OPEN; consent UX, backup propagation and third-party terms remain OPEN.
- Gate T is not formally approved; Gate R/P and Architecture ADR are not approved; **Gate E is NOT AUTHORIZED**; Gate 50 physical evidence is **NOT RUN / NOT PASS**. No PR or merge until Codex reviews.

## 9. Closeout

This file defines oracles, evidence tiers, browser/config capture, ledger/instrumentation fields, decision-ready OPEN-item review packages and reporting scope for S02 `#28`–`#31`; it executes none of them and changes no gate status. All cases remain `NOT_RUN`. No production code authored here, deployment, real credentials, external provider calls, funded-production load, PR or publish occurred; the integration baseline `8345ef4` was merged into this branch once as a clean lineage sync (no reset/force), which grants no gate. Next step is independent review of this oracle design and explicit owner resolution of the OPEN list in §8 — not Executor dispatch.

### References
- [Root plan (read-only)](../../../tasks/plan.md) · [Root todo](../../../tasks/todo.md)
- [`#47` recovery vectors](fixtures/s02-voice-recovery-vectors.fixture.json) · [`#37` contract](s01-voice-session-turn-contract.V1.md) · [`#37` fixture](fixtures/s01-voice-session-turn.fixture.json)
- [`#72` shared identity](s72-shared-identity-prerequisite.DRAFT.md) · [`#61` review](s04-review.md)
- [Gate T contract](../voice-coach/ACCEPTANCE-CONTRACT.DRAFT.md) · [GT decision pack](../voice-coach/GATE-T-OPEN-DECISIONS.PROPOSED.md) · [Q-01..Q-08 protocol](../voice-coach/GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md)
- [Feature scenarios v2.1](../voice-coach/FEATURE-ACCEPTANCE-CASES-V2.1.md) · [Decision log](../documents/DECISIONS.md) · [Voice Coach README](../voice-coach/README.md)
