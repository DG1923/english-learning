# ML-05 — Network topology, calibrated impairment and real audible-latency measurement

**Date:** 2026-11-08  
**Status:** `SPEC_DRAFT_FOR_OWNER_REVIEW__NOT_RUN`  
**Authoring scope:** plan, acceptance design and independent review only. External runner owns instrumentation and experiment execution when authorized. No product implementation is authorized here.  
**Source of selected values:** [Acceptance v2, §7](../ACCEPTANCE-V2.REVIEW.md) and [Q-01/Q-02 verification protocol](../GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), GT-01=B and GT-02=B. Never substitute this minilab for Gate V physical G50 acceptance.  
**Stack:** Chrome Web Speech STT, LiveKit, Ollama fixed Qwen2.5 0.5B, Edge TTS, ~4 GiB server, no local server STT.

## 1. Research questions and current constraints

1. Which actual data paths are impaired by the proposed network emulator: Chrome SpeechRecognition's possibly remote recognition service; browser↔LiveKit WebRTC/signaling; browser↔FastAPI; backend↔Edge TTS; and other external paths? **Do not assume a devtools or backend-only throttle affects opaque Chrome STT.**
2. Can a trusted test observer measure **real learner speech end** and **first physically audible tutor output** using a calibrated timebase, independent of browser `onresult`, Ollama first token, TTS encoded-byte arrival, LiveKit publish and UI `isSpeaking`?
3. Can the evaluator retain the complete 200 real attempted-turn denominator while calculating p95 only from calibrated successful audibles, with explicit timeout/error/missing timestamp outcomes?
4. What exact tool, shaping topology, tolerances and p95 method should independent QA freeze before execution?

**Already owner-selected (do not ask to reselect):**

| Profile | Target and selected allocation |
|---|---|
| Baseline | Native measured, unshaped route, **25 attempts per G50-W1…W4** |
| Constrained | **150 ms RTT, 30 ms jitter, 1% random packet loss, 1 Mbps upstream, 3 Mbps downstream**, **25 attempts per W1…W4** |
| G50 matrix | Win11 25H2 x64, Chrome newest and immediately previous Stable, USB mic/headset vs laptop mic/speaker, **50 attempted turns per row** = 200 attempted |
| Latency | Speech-end→first **audible** tutor reply pooled successful-turn p95 **≤2 seconds**, p50/p95 reported by profile/device and pooled |
| Availability | **≤5%** unsuccessful of 200 (≤10 total); **≤10%** of each 50 row (≤5), **≥45/50 valid audible successes per row** |
| Timeout | **10 seconds** after learner speech end for classification of no-audio, **not** a permissible p95 target |

**Still OPEN and must not be invented:** whether 150ms RTT is *total* or *additional* latency, jitter distribution and direction, packet loss direction and seed, shaping tool/path and allowed deviation, percentile estimator/rounding, physical observer calibration error, stable Chrome version availability and incomplete samples. Owner-selected numerical criteria are not observed results.

## 2. Test topology / threat to validity

```mermaid
flowchart LR
  B[Chrome mic + Web Speech] -. opaque provider path .-> S[Browser recognition service]
  B --> LK[LiveKit SFU / signaling]
  B --> API[FastAPI auth/session]
  LK --> W[LiveKit agent worker]
  W --> O[Ollama Qwen2.5 0.5B]
  W --> T[Online Edge TTS]
  W --> LK
  LK --> B
  N{Proposed network shaper} -. prove coverage .-> B
  N -. prove coverage .-> S
  N -. prove coverage .-> LK
  N -. prove coverage .-> T
```

This topology is conceptual. Server/service placement, browser-provider egress, proxy routing and actual packet-level coverage must be **measured**. Never intercept private speech or provider tokens just to force proof; collect metadata only.

## 3. Execution design for external runner

1. **Freeze inventory**: `run_id`, repo SHA, exact Chrome and Windows build numbers, headset/microphone/speaker models, audio output volume, microphone permissions, network topology, LiveKit/agent/Ollama/Edge versions and actual resource hosting.
2. **Discover paths**: document which component emits and receives packets and whether its route passes the proposed shaping point. Explicitly mark browser STT recognition path `VERIFIED`, `NOT_VERIFIED`, or `OPAQUE`.
3. **Calibrate baseline**: capture real RTT/jitter/loss/throughput and observer clock error without capturing learner voice content.
4. **Calibrate constrained route**: configure selected GT-01 numerical profile; independently measure actual conditions and paths. Stop / mark protocol `BLOCKED` if a mandatory leg bypasses shaping and no reviewer-approved alternative exists.
5. **Calibrate audible observer**: separate speech-end sensor, first-audible hardware/loopback observation and server event timestamps. Log clock domains and drift; never subtract two uncalibrated timestamps.
6. **Small-sample negative-fixture rehearsal**: validate missing final, no audio, late stale reply, missing timestamp and shape-bypass detection. These rehearsals are `L1/L2`, **not** physical 200-attempt Gate V PASS.
7. **Independent QA freeze**: sign method, required paths, tolerances, marker definitions, estimators and invalid-protocol disposition **before** external Gate V runs.
8. **Future Gate V**: record all 200 physical attempts (25 baseline + 25 constrained per W1–W4), not retry-until-green. Count success only when correlated to current authenticated turn and physically audible.

## 4. Test cases — research and adversarial oracles

| ID | Stimulus | Oracle / disposition | Layer |
|---|---|---|---|
| ML05-01 | inspect Chrome-STT, LiveKit, backend and Edge egress | path coverage map with verified/opaque route labels; no assumed STT shaping | research |
| ML05-02 | baseline network probe | reproducible actual RTT/jitter/loss/bandwidth metadata, tool versions | isolated |
| ML05-03 | apply 150ms/30ms/1%/1Mbps/3Mbps target | independent measured conditions and tolerances, not 'configured = measured' | isolated |
| ML05-04 | emulate backend-only impairment while Chrome STT unaffected | mismatch detected; no 'full path covered' claim | negative |
| ML05-05 | Chrome browser STT network error with LiveKit still healthy | STT unavailable not mislabelled room disconnect | L2/L3 as applicable |
| ML05-06 | 200 planned trial IDs, 25/25 each of 4 rows | protocol counts exactly 200 and retains every failure | L1 |
| ML05-07 | 190 valid successes, 10 failures, p95 <=2s | numeric candidate passes only with all row/profile, timebase and source validity checks | L1 |
| ML05-08 | 189 successes, 11 failures, fast latency | FAIL global failure ceiling | L1 |
| ML05-09 | one row 44/50 successes, remaining rows high | FAIL row sufficiency despite global aggregate | L1 |
| ML05-10 | real 2.5s audible latency but Ollama TTFT 0.1s | latency uses actual audible; correct failure if p95 target missed | L2/L3 |
| ML05-11 | no actual audible after 10s | `timeout` and failure retained, no 0ms latency | L1 |
| ML05-12 | browser/server clocks offset or drift | BLOCKED metric integrity until observer clocks calibrated | L1 |
| ML05-13 | duplicate answer or wrong response epoch arrives first | not a successful correlated audible turn | L1+L2 |
| ML05-14 | Chrome previous Stable unavailable | matrix remains BLOCKED, no substituted stable channel | method |
| ML05-15 | network shaping drops LiveKit but Edge still reachable | per-leg and cause-specific failure classification | isolated |
| ML05-16 | audible onset detected without stored raw mic audio | reviewer-attested observer and privacy-safe trace | L3 planned |
| ML05-17 | percentile estimator near exact ≤2s boundary | predeclared method and rounding; no post-hoc threshold manipulation | L1 |
| ML05-18 | constrained profile produces STT service refusal/rate-limit | retain attempt/error; provider/terms visibility and bounded retry | isolated |

**Careful interpretation:** even 190/200 and computed p95≤2s do not PASS Gate V without **all** approved device/path/timebase criteria and independent observer attestations. No synthetic learner-turn event is eligible for the 200 physical denominator.

## 5. Proposed machine-readable artifacts

```yaml
minilab: ML-05
status: NOT_RUN
runner: EXTERNAL
base_sha: "<pinned>"
head_sha: "<isolated runner sha>"
network_profile_revision: "<qa signed>"
network: {baseline_measured: null, constrained_target: {rtt_ms: 150, jitter_ms: 30, loss_pct: 1, upstream_mbps: 1, downstream_mbps: 3}, constrained_measured: null}
route_coverage: {browser_stt: UNKNOWN, browser_livekit: UNKNOWN, backend_edge_tts: UNKNOWN}
observer: {speech_end_method: OPEN, audible_method: OPEN, clock_offset_error_ms: null, calibration_revision: OPEN}
g50: {W1: {baseline_attempts: 25, constrained_attempts: 25}, W2: {baseline_attempts: 25, constrained_attempts: 25}, W3: {baseline_attempts: 25, constrained_attempts: 25}, W4: {baseline_attempts: 25, constrained_attempts: 25}}
latency: {p95_target_ms: 2000, estimator: OPEN, measured_p95_ms: null}
availability: {overall_fail_max_pct: 5, each_row_fail_max_pct: 10, row_min_successes: 45, observation_timeout_ms: 10000}
evidence: {q01_method: PENDING, q02_method: PENDING, physical_g50: NOT_RUN}
```

Deliver to reviewer: `ML05-NETWORK-TOPOLOGY.md`, `ML05-PROFILE-CALIBRATION.yaml`, `ML05-CLOCK-OBSERVERS.md`, `ML05-TRIAL-LEDGER.csv`, `ML05-METRIC-FIXTURES.md`, `ML05-REVIEW.md`, exact commands/logs and SHA. Use packet metadata, timestamps, redacted IDs only; **do not persist raw learner audio**.

## 6. Review verdict and remaining blockers

- **REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE** only for independently supported route and observer calibration + valid deterministic metric oracles; makes no claim the 200 physical trials passed.
- **CHANGES_REQUESTED** if only backend network is shaped, failure denominators silently exclude timeouts, code uses first emitted chunk instead of actual audibility, or QA estimator not frozen.
- **BLOCKED_MISSING_EVIDENCE** if opaque Chrome STT route cannot be covered or properly caveated; no actual network calibration, missing previous Stable build, uncalibrated clocks, or provider terms prevent testing.
- **REJECTED** if fake mic/agent-only timestamps presented as physical learner/audio observations, threshold moved after seeing results, or raw audio persisted.

**All ML05-01..18 `NOT_RUN` as of authoring.** Gate T only freezes approved method; Gate V later checks real performance. Gate E remains separate and unauthorized.

## 7. Sources

- [Acceptance v2, owner-selected Gate T B](../ACCEPTANCE-V2.REVIEW.md)
- [Q-01/Q-02 verification protocol](../GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md)
- [ML-03 recognition recovery](ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md)
- MDN Web Speech: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- LiveKit docs: https://docs.livekit.io/agents/
