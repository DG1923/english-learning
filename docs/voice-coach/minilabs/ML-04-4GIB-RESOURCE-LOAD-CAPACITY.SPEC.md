# ML-04 — ~4 GiB server resource envelope, concurrency, queue/backpressure and load

**Date:** 2026-11-08  
**Status:** `SPEC_DRAFT_FOR_EXTERNAL_RUNNER__NOT_RUN`  
**Ownership:** this workstream is planner/spec author and evidence reviewer only. Separate owner-assigned runner executes isolated experiments and supplies logs/traces; it will own any implementation changes after separate authorization.
**Stack invariant:** LiveKit + **Ollama fixed Qwen2.5 0.5B** + **Edge TTS**; learner STT in **Chrome Web Speech** behind a pluggable provider port; **no extra local server-side STT model**.
**Sources:** [historical Qwen runtime minilab](../../research/qwen-runtime-minilab/report.md), [ML-01](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md), [ML-02](ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md), [ML-03](ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md), [Gate T Q-01..Q-08](../GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md), [review handoff](../MINILAB-TO-SPEC-REVIEW-HANDOFF.md).

## 1. Research goal and evidence boundary

**Question:** On the existing 3-vCPU / **3917 MiB RAM** (historical WSL) resource envelope, what is the **measured safe concurrent real-time voice capacity** for the selected agent/LLM/TTS path, accounting for worker process memory, server overhead, decoder queue, session churn, network service waits, timeouts, failures, and observed audible responsiveness?

**Do not assume the minilab still runs on the same hardware.** The external runner must capture actual host/WSL/cgroup/container limits, swap, kernel, configured LiveKit server location and where Ollama/Edge processes execute. Server 4 GiB means **memory budget across all co-located services**, not 4 GiB per session. Chrome STT uses browser/remote recognition and should not be counted as a locally hosted model, but network dependencies and Chrome remote processing may still influence voice availability.

**Historical evidence already accepted as model-selection input, NOT load PASS:** `docs/research/qwen-runtime-minilab/report.md` records same Qwen 2.5 0.5B Q4_K_M GGUF bytes on Ollama and llama.cpp, 30 warm + 3 cold per engine, WSL2 Debian ~3917 MiB / 3 vCPU; Ollama warm total median **0.392s**, p95 total **1.153s**, TTFT median **0.048s**. This compares text inference engines **only**. It cannot establish any multi-session capacity, STT reliability, Edge TTS decode/streaming, audible p95 speech-end latency, or cancellation. **No repeat Ollama-vs-llama.cpp choice experiment.**

## 2. Resource topology and non-negotiable observability

```mermaid
flowchart TD
    C[Chrome Browser: Web Speech STT, remote or browser] --> K[LiveKit WebRTC or managed SFU]
    C --> B[FastAPI Auth + Session State]
    K --> A[LiveKit Agent Worker / VAD / turn control]
    A --> O[Ollama Qwen 2.5 0.5B fixed]
    A --> E[Online Edge TTS external service]
    E --> D[Stateful encoded-stream decoder / PCM buffers]
    D --> A
    A --> K
    K --> C
    B --> A
    subgraph S["Possible 4 GiB host footprint — MUST MEASURE REAL DEPLOYMENT"]
        B
        A
        O
        D
    end
```

**Diagram is conditional, not proof of co-location.** If LiveKit SFU, Ollama, backend or worker is in a different host/container, measure and report its own memory and CPU. The external Edge service CPU is not local footprint, but decoder/buffer and network are.

**Required metrics:** host `MemAvailable`, `MemTotal`, swap used, per-process RSS/PSS where possible, container current/peak memory, CPU utilization + throttling, per-process/thread CPU, Ollama load/unload state and active model context, LiveKit worker job count/queue, active/pending connections, WebRTC reconnections, open sockets/fds, event-loop lag, TTS encoded/decoded buffers, largest response epoch queue, session cleanup latency, OOM/restart count, error taxonomy and success/failure denominator. Use timestamps with host/observer clock mapping; avoid raw audio/transcript telemetry.

## 3. Isolation controls and load definition

1. External runner freezes `run_id`, repo base/head SHA, actual WSL/container topology, CPU quota, cgroups, filesystem/swap, Chrome/LiveKit/Edge/Ollama versions, model digest and network provider access.
2. Begin with an **idle baseline** of all selected services running; account for all co-located processes. Background unrelated workload is either controlled or explicitly measured.
3. Define a **valid voice session**: authenticated LiveKit room + Chrome authoritative STT final + correct agent turn + Edge decoded output. A synthetic `lk.chat` request may serve L2 stress generation but **cannot** be counted as real L3 voice capacity.
4. Use reproducible **original tutor utterance fixtures** of short, median and long lengths plus overlap with TTS decoding and cancellation; keep distribution/seed, error and token-output lengths. Reuse historical tutor model config where applicable.
5. Increase **concurrent** active sessions in a controlled staircase; a proposed probe **1 → 2 → 3 → 4** is a **candidate study sequence**, not a selected supported capacity or acceptance threshold. Stop early on overload, OOM risk, memory underflow or service terms/resource boundary. Do not intentionally drive the shared host into destructive OOM.
6. Include cold model load / already-warm model / back-to-back sessions and burst arrivals; report both steady state and churn without silently treating failed connections as discarded trials.
7. Cross with baseline vs constrained network **only when GT-01 shaping path calibration is valid**. External Edge and Chrome recognition service rate limits may require limiting request volume.
8. Calculate steady-state resource upper bound, queue/admission behavior and conservative capacity recommendation. If memory evidence is incomplete, output `CAPACITY_UNDETERMINED`; do not claim “supports N simultaneous learners”.

### Candidate controls and load profiles (must be frozen by independent reviewer)

| Profile | Workload | Measurement purpose |
|---|---|---|
| R-00 Idle | all actually co-located runtime components ready, zero learners | idle baseline and fixed model footprint |
| R-01 Single turn | 1 learner: short/long replies, warm and cold conditions | correctness, first audible + decoding and RSS |
| R-02 Overlap | 2 learners interleaved speech/Edge decode/cancel | resource peaks, shared model queue fairness |
| R-03 Staircase | candidate 1→2→3→4 concurrent voice sessions with safe stop | saturation knee, failure onset; **no threshold preapproved** |
| R-04 Burst | brief admission burst + repeated connect/end | queue, cleanup, stale epochs, leaked room processes |
| R-05 Outage | Edge failure, Chrome STT unavailable, LiveKit reconnect | bounded recovery / queue growth under failures |
| R-06 Degraded network | validated GT-01 constrained path, if feasible | effect on latencies/failure and buffer growth |
| R-07 Abort/cancel | simultaneous tutor barge-in/cancel during multiple sessions | cancel propagation, stale TTS bytes, orphan tasks |
| R-08 Long-run | longer observation with steady active capacity candidate | RSS creep, fd leak and stability; exact duration OPEN |

**Never silently mix warm/cold data or success-only latency with failures.** p95 from the selected 200 real learner-turn matrix remains a **separate Gate V acceptance protocol**; resource minilab studies capacity mechanisms, not global G50 PASS.

## 4. Positive/negative test matrix

| ID | Stimulus | Required oracle | Evidence |
|---|---|---|---|
| ML04-01 | capture all-service idle baseline | per-process and host memory inventory, recorded limit/quota and model loaded state | isolation manifest |
| ML04-02 | single-session warm tutor reply | full logical turn correctness + Edge/LiveKit audio, no hidden server STT | L2 / L3 separately |
| ML04-03 | cold Qwen load with first learner session | cold-start delay + peak memory and failures reported | L2 |
| ML04-04 | two interleaved active learner turns | independent turn/response epochs, no cross-session leak or wrong recipient | L2 |
| ML04-05 | N=1→2→3→4 candidate load staircase | measured peak RSS/CPU, queue growth, exact over/under capacity behavior; no fabricated N PASS | isolated load |
| ML04-06 | long tutor responses with streaming PCM decoder | peak buffered encoded/PCM bytes and queue boundedness | L2 |
| ML04-07 | burst starts and disconnects | cleanup bounded, no orphan worker/session, no memory/fd monotonic leak | isolated load |
| ML04-08 | Edge TTS outage while multiple sessions active | bounded retry/admission, visible failure, no infinite response queue | L1+L2 |
| ML04-09 | Chrome SpeechRecognition unavailable while WebRTC healthy | no fabricated transcript, no backlog of ghost turns | L2+L3 if actual mic |
| ML04-10 | repeated interruption/cancellation under concurrency | old response epoch discarded; memory/CPU cleared, no stale PCM | L2+L3 if physical |
| ML04-11 | one session sends text with unbounded length or rapid duplicate turns | reject/limit queue, no out-of-memory or DOS amplification | L1+L2 |
| ML04-12 | CPU saturation and slow Ollama output | agent event loop responsive, queue bounded and overload surfaced | L2 |
| ML04-13 | memory pressure approaching safe reserved headroom | admission control/backpressure, no destructive host OOM; safe early stop | L1+isolated |
| ML04-14 | different LiveKit SFU location / container memory accounting | annotate which components included/excluded; no cross-host false attribution | audit |
| ML04-15 | network constrained profile + TTS slow response | separate network vs resource errors and failed attempt counts | isolated, GT-01 calibration dependent |
| ML04-16 | two sessions after one terminal disconnect | terminal session never resumes or receives stale reply | L1+L2 |
| ML04-17 | recovery from aborted/timeout synthesis | no orphan decoder task/retained output and proper capacity reclamation | L2 |
| ML04-18 | sustained run at candidate safe level | report memory drift, failure distribution and observed duration; label unknown if not run | isolated load |

## 5. Admission-control and backpressure design questions (NOT implementation mandates)

| Approach | Description | Advantages | Trade-offs / review risk |
|---|---|---|---|
| A — Unlimited agent jobs | accept all joins until OS/resources fail | low control complexity | unacceptable failure mode on ~4 GiB; do not recommend |
| **B — Bounded jobs + bounded PCM buffers + explicit BUSY** | cap active jobs based on measured RSS/CPU and model load, cap TTS text queue and PCM frames, stop stale epochs and reject/explain overload | graceful degradation and measurable failure distribution | candidate thresholds, UI messages and LiveKit admission APIs require concrete research |
| C — Request queue with wait screen | queue learners for a bounded time when capacity reached | may improve fairness | voice UX latency, queue timeouts, session TTL and new privacy/retention concerns |

**Recommendation for minilab comparison:** B, but **no owner approval or numeric concurrency bound** is inferred. The implementer must compare resource and session correctness first; don't select a 4GiB capacity limit without actual data.

### Proposed headroom rule (explicitly unapproved)

Measure `MemAvailable` and cgroup `memory.events` rather than RSS alone; QA should freeze a **minimum safety reserve**, time horizon, sustained CPU and queue-depth bounds after observing real baseline/peak. A hypothetical “reserve 20% RAM” is **not an approved target** and should never appear as a claimed PASS condition. Any OOM or uncontrolled swap thrash is a stop condition and an adverse result retained in the attempted ledger.

## 6. Minilab evidence schema and analysis output

```yaml
minilab: ML-04
run_id: "<runner-generated>"
status: NOT_RUN
execution_owner: EXTERNAL
base_sha: "<exact SHA>"
head_sha: "<isolated runner SHA>"
device_host: {os: "<actual>", wsl: "<actual>", vcpu: null, mem_total_mib: null, swap_total_mib: null}
containers: [{name: "<actual>", memory_limit_mib: null, cpu_limit: null}]
services: {livekit: "<exact host/version>", agent: "<exact>", ollama: "<exact>", edge_tts_client: "<exact>"}
model: {name: "qwen2.5:0.5b", digest: "<actual>"}
browser_stt: {provider: "Chrome Web Speech", authoritative: true, server_model: false}
sample: {sessions_attempted: null, sessions_connected: null, learner_turns_attempted: null, first_audible_successes: null, failures: null}
resource: {rss_peak_by_process_mib: null, mem_available_min_mib: null, cgroup_memory_current_peak_mib: null, cpu_peak_percent: null, swap_max_mib: null, event_loop_lag_p95_ms: null}
queue: {active_jobs_max: null, waiting_jobs_max: null, tts_buffer_bytes_max: null, pcm_frames_max: null, admission_rejections: null}
stability: {oom_events: null, crashes: null, leaks_detected: null, disconnect_cleanup_ms: null}
latency: {speech_end_to_first_audible_p50_ms: null, speech_end_to_first_audible_p95_ms: null, observer_clock_calibrated: false}
selected_capacity: null
limitations: ["must list missing evidence"]
```

**Required outputs:** `ML04-MANIFEST.yaml`, `ML04-CASES.csv` (all attempted cases, including failed), `ML04-RESOURCE-SERIES.csv` (time-sampled non-content host/process metrics), `ML04-ERROR-LEDGER.csv`, runner commands with exit codes, isolation topology and pinned versions, `ML04-CAPACITY-RECOMMENDATION.md` reporting confidence/limitations, proposed admission controls and rollback. Any physical acoustic statement needs separate L3 observer + G50 metadata.

**No persisted learner raw audio**; opt-in transcript/report constraints apply. Synthetic load labels stay synthetic; test environment must not send sensitive text to external Edge service. Explicitly log vendor service refusal/rate limits rather than retry-until-green.

## 7. Research outcome criteria and stopping rules

**Research accepted for reviewed scope if** exact hardware/service colocation and immutable manifest are supplied; R-00 baseline and the attempted safe staircase have non-content resource traces and complete failures; overload/cancel/recovery negative controls are covered; bounds for CPU/RSS/swap/queue are reported; capacity is stated **only within tested envelope**; no unsupported cross-session/voice PASS claims.

**Changes requested if** queues are unbounded, worker/decoder leaks across abort or end, error success masked, overload silently drops voice, agent event loop blocked, or resource tracking omits co-located Ollama or LiveKit worker.

**Blocked if** model/SDK hashes missing, memory/cgroup topology unclear, previous Chrome build unavailable for any claimed L3 test, provider service limits/terms unverified, tests cannot safely stress shared host or no independent QA for capacity threshold.

**Reject if** destructive overload on shared host was knowingly induced, raw learner audio retained, runtime quietly switched model/TTS/STT provider, 200 real attempts claimed from `lk.chat` fakes, or historical text-only Ollama median reused as voice pipeline latency.

**Pending owner/QA decisions:** min safety memory reserve, supported concurrent user cap, queue limit/timeouts, long-run duration, failure and admission product UX, baseline vs constrained network study specifics. These are research questions, not automatic implicit approvals. Future release must also satisfy already selected GT-01..GT-07 and independently verified Gate V.

## 8. Historical and primary references

- Existing fixed-Qwen minilab contract: [contract.md](../../research/qwen-runtime-minilab/contract.md)
- Existing minilab measured report: [report.md](../../research/qwen-runtime-minilab/report.md)
- Scope review: [Gate R minilab evidence ledger](../GATE-R-EXISTING-MINILAB-EVIDENCE.md)
- LiveKit Agents Python docs: https://docs.livekit.io/agents/
- Ollama API docs: https://docs.ollama.com/api
- [ML-02 Edge TTS stream/cancel/PCM](ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md)

**No new benchmark or load trial was performed by authoring this specification.**
