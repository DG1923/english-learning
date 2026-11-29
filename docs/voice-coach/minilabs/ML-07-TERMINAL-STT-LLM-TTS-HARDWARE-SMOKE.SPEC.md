# ML-07 — Terminal-driven STT → Ollama LLM → Edge TTS hardware smoke test

**Date:** 2026-11-08
**Status:** `SPEC_READY_FOR_EXTERNAL_RUNNER__NOT_RUN`
**Owner request:** produce an isolated experiment *script* that the owner can start from a **terminal** to try the current STT→LLM→TTS experience and measure real CPU/RAM/latency before building production code.
**Authorization scope:** scoped isolated research only, consistent with already granted Option A; no product app code, production deployment or Gate E. This workstream produces the spec/runbook and independently reviews execution evidence; an **external coding agent implements and runs the research script**.
**Priority:** ML-07 is an incremental *diagnostic* to answer physical hardware feasibility quickly; **does not replace ML-01..ML-06** or pass Gate V.

## 1. Critical architecture constraint — true Chrome STT is not a pure terminal API

Owner-selected learner STT is **Chrome Web Speech SpeechRecognition**. It runs in a browser page (it may use browser-vendor online recognition); it cannot be called from Python CLI as though it were a local microphone-to-text library. Therefore the first implementation must provide:

- **Terminal host CLI** (Python 3.12+): starts local loopback HTTP + WebSocket bridge on `127.0.0.1` (bound local only), prints timestamped STT/LLM/TTS messages and hardware metrics; launches or tells user to open a **minimal Chrome localhost page**.
- **Tiny Chrome page**: opt-in microphone permission and start/stop SpeechRecognition, display interim/final, send only **final text** via local WebSocket to terminal host. Explicit banner: Chrome may forward learner audio to its recognition provider and may require internet; never claim wholly local/offline STT.
- **LLM**: local Ollama serving pinned **`qwen2.5:0.5b`**; use streaming `POST /api/chat` or `/api/generate` and measure TTFT, total response time and token counts. Fixed system prompt for *original safe English conversation practice*, short reply/token budget. Do not swap the model or add server-side STT.
- **TTS**: owner-selected **Edge TTS** online, only after service terms/privacy and permitted isolated usage are reviewed; send **tutor output text only**. Streaming encoded audio decoding and actual playback through available host speaker must be instrumented; fail visibly if codec/decoder unavailable. **Do not silently replace Edge with Pocket/system TTS.**
- **Audio output**: actual laptop speaker or wired headset; playback through the terminal host with a real supported audio library. If full streaming adapter is not yet available, explicitly label `TTS_FULL_BUFFER_BASELINE` as diagnostic and never claim streaming or <2s production readiness.
- **No LiveKit requirement for first hardware smoke**: this isolates basic Chrome STT, Ollama and Edge TTS on the actual machine. LiveKit round-trip adds overhead and is separately validated in ML-01/02 and future Gate V. Label output `NO_LIVEKIT_TERMINAL_DIAGNOSTIC`, not end-to-end production latency.

### Process data-flow

```mermaid
flowchart LR
    H[Human mic] --> C[Chrome SpeechRecognition localhost page]
    C -->|final text via localhost WS| P[Terminal Python diagnostic runner]
    P --> O[Ollama Qwen2.5 0.5B]
    O --> P
    P -->|tutor text only / provider approval| E[Edge TTS online]
    E --> D[Encoded stream → stateful decoder → PCM]
    D --> S[Speaker or headset]
    P --> M[CPU/RAM/timestamp metrics + CSV/JSON summary]
```

## 2. Pre-flight and safe defaults — no repeat owner questions

| Setting | Default / source |
|---|---|
| Repo/branch | `DG1923/english-learning`, base `feature/livekit-web-integration`, use **isolated worktree** `research/voice-coach-ml07-<run_id>` |
| Working tree | do not touch owner dirty files, no production paths changed; experiment files only `experiments/voice-coach/ml07/` on research branch |
| OS | Windows 11 x64 host preferred; measure **actual** build, CPU/RAM and whether Ollama is bare-metal/WSL/container |
| STT | `SpeechRecognition` in Chrome with `lang=en-US`, `continuous` and `interimResults` configurable, **only finals sent**; start with push-to-talk to avoid echo |
| LLM | `qwen2.5:0.5b`, local Ollama URL auto-discovered/verified from authorized local ports; no pull or model swap without deliberate owner approval |
| TTS | online Edge TTS (not Pocket), default available voice `en-US-AriaNeural` **subject to version compatibility, local voice listing and provider terms** |
| Transport | localhost HTTP/WebSocket only, no public binding, CORS/Origin validation, single ephemeral lab token or same-origin validation, max message size |
| Timings | monotonic in each process; browser→server clock-calibrate before comparing; transcript vs real speech-end timing **not equivalent** |
| Hardware | sample CPU%, system available RAM, per-process/related process RSS, Ollama RSS, TTS decoder buffers, peak/median, Ollama loaded model state |
| Privacy | no persisted raw mic audio, no voice file artifacts by default; no secret tokens in logs; optional transcript display in memory, persisted **redacted/metadata-only** metrics |
| Session | 5–10 short interactions, operator stops via `Ctrl+C` / `--max-turns`, no auto start recording before permission |
| Runtime safeguard | bounded response length / turn timeout / memory guard / stop on repeated errors; do not intentionally OOM shared machine |
| Accepted hardware test | 1 real user on the owner machine; this is a diagnostic, not physical Gate50 matrix acceptance |

**Provider-terms gate:** ML-02 evidence currently reports `BLOCKED_PROVIDER_TERMS` for Edge live calls. **Do not send any external Edge synthesis requests until a competent reviewer verifies lawful/authorized lab use and the tutor-text privacy disclosure.** This does not block local Chrome STT/Ollama benchmarking or offline TTS decoder fixtures. The agent must return `TTS_BLOCKED_PROVIDER_TERMS` when applicable, not ask to substitute another TTS or declare full pipeline PASS.

## 3. Concrete CLI product of the external minilab

The external runner must create **actual runnable** isolated files:

```text
experiments/voice-coach/ml07/
  README.md                   # owner installation, one-command run, Windows guidance
  requirements.txt            # pinned minimal dev-only requirements
  cli.py                      # --doctor --run --max-turns --report arguments
  localhost_bridge.py         # browser final only, safe same-origin/local WS
  stt_browser/index.html      # Chrome mic permission, Start/Stop, interim/final
  ollama_client.py            # stream + timestamps + fixed model
  edge_tts_adapter.py         # permission gate + real audio decode/playback
  hardware_probe.py           # OS/CPU/memory/Ollama process samples
  tests/                      # deterministic negative cases, no live external call
  manifest.example.yaml       # manifest schema, no secrets
  results/                    # ignored safe non-content run artifacts
```

**Expected terminal UX:**

```text
$ python cli.py --doctor
[OK] host ... / RAM ... / CPU ... / Ollama qwen2.5:0.5b available
[OK] Chrome found, mic permission pending operator click
[CHECK] Edge TTS authorized? <review_ref or BLOCKED_PROVIDER_TERMS>
[READY] LOCAL_STT_LLM_ONLY or FULL_PIPELINE_READY (if all genuinely verified)

$ python cli.py --run --max-turns 5
[LOCAL] Open http://127.0.0.1:<selected-port>/ in Chrome; click START MICROPHONE
[STT final] "Can we practice ordering food?"
[OLLAMA] TTFT=...ms, total=...ms, tokens=...
[TTS] first_encoded=...ms, first_pcm=...ms, audible=observer-measured or N/A; status=...
[HW] host MemAvailable_min=...MiB, Ollama RSS_peak=...MiB, total process RSS_peak=...MiB, CPU_peak=...%
[TURN] success/fail + error code
[REPORT] results/ML07-<run-id>-metrics.json
```

This is a **target terminal interface/specification**, not an existing executable command in this documentation-only turn. External runner must implement `cli.py`, install dependencies in isolated env and verify `--doctor`/test and `--run` before telling owner it works.

## 4. Measurements to report accurately

| Metric | Definition | Do not confuse with |
|---|---|---|
| `stt_final_available_ms` | browser event time final text available; measure from browser-captured test event or start/stop reference | physically observed speech-end→STT final (needs acoustic marker) |
| `llm_ttft_ms` | stream first generated token/first nonempty chunk − local request start | time until audible tutor answer |
| `llm_total_ms` | complete response − request start | full user E2E |
| `tts_first_encoded_ms` | actual first incoming encoded Edge bytes − TTS request start | first decoded PCM |
| `tts_first_pcm_ms` | first valid decoded playable PCM − TTS request start | first **physically audible** |
| `local_pipeline_ms` | receipt of **final STT text** at terminal bridge → ready/playback per documented observer | real speech-end→audible; no LiveKit |
| `physically_audible_ms` | independent human/hardware observer if available and timebase calibrated, else `N/A` | API/queue timestamp |
| `rss_peak_mib` / `available_min_mib` | actual process/system sampling, with topology and missing services noted | total hypothetical 4GiB consumption |
| `cpu_peak_pct`, `swap_peak_mib` | actual sampled host/cgroup CPU and swap | Ollama output speed |
| `turn_outcome` | every attempted turn success, timeout, unavailable or manual stop | dropped failures or retries |

Include **cold vs warm Ollama** flags; capture actual instance versions and model digest; distinguish 16GiB host from a measured 4GiB WSL or cgroup restriction. If limited to 16GiB native RAM, do not pretend this proves 4GiB viability. The historic minilab values remain reference only.

## 5. Required test cases (ML07-01…ML07-16)

| ID | Experiment | Expected result / evidence |
|---|---|---|
| ML07-01 | `--doctor` environment | prints Python/Chrome/Windows, Ollama connection/model, RAM/topology and missing components |
| ML07-02 | microphone permission denied | visible STT unavailable, zero turn, no infinite loop |
| ML07-03 | Chrome speech final one utterance | exactly one final delivered with request/turn ID, interim not committed |
| ML07-04 | duplicate or empty browser final | rejected or deduplicated; no extra LLM request |
| ML07-05 | Ollama unavailable or wrong model | typed error and visible block; no silent fallback |
| ML07-06 | cold Qwen and warm Qwen, one original prompt each | record TTFT, total, output tokens, Ollama model digest and loading state |
| ML07-07 | streamed Ollama response under max token/timeout | bounded latency metrics, no infinite output |
| ML07-08 | Edge provider terms not cleared | no live Edge call; TTS blocked, STT+LLM still measurable |
| ML07-09 | real Edge streaming if authorized | exact codec, first encoded bytes, decoded PCM, nonempty output and actual speaker playback |
| ML07-10 | cancellation while TTS active | stale PCM/audio discarded, no false claim about audible stop |
| ML07-11 | broken/truncated encoded audio | typed decoder error; never silently return empty success |
| ML07-12 | max-turn completion / Ctrl+C | graceful mic/WS/LLM/decoder close, terminal summary written |
| ML07-13 | 5–10 real user utterances | all attempts retained including timeouts/failures, no raw audio files |
| ML07-14 | 4GiB constrained system profile if available | RAM/CPU/swap, bounded load and safety; `NOT_RUN_4GIB` if not actually constrained |
| ML07-15 | localhost Origin/host/oversized message probe | no arbitrary remote access; protected ephemeral lab and bounded text input |
| ML07-16 | absence of LiveKit path | explicit `NO_LIVEKIT_DIAGNOSTIC` label; never pass Gate 50/Gate V based on this |

## 6. Runner deliverables and STOP conditions

1. Isolated research branch **committed or attached immutable** source files + tests + run logs + manifest. Link exact baseline and HEAD SHA; never leave all artifacts merely untracked like ML-02 R1.
2. Actual `--doctor`, deterministic test run, run CLI demonstration. If owner-owned mic not available to agent, provide a verified local command for owner; mark human test `USER_NOT_RUN`, not `PASS`.
3. `ML07-REPORT.md`: hardware (full host/WSL layout), LLM cold/warm timings, TTS status, CPU/RAM samples, 16-case ledger and failures/limitations. Summarize whether actual 4GiB viability is tested or unknown.
4. Privacy audit and provider-terms evidence. No audio or private transcript in repo. No fake first-audible/p95.
5. `BLOCKED` if cannot safely create isolated environment, if real Edge provider terms not cleared, if physical mic access unavailable for agent, or if unapproved online service use required. A partial STT+LLM diagnostic may proceed; report absence of TTS explicitly.
6. **Independent review here** will assess results; owner receives a short summary, reproducible commands and readiness gaps. No product-code implementation and no Gate E auto-PASS.

## 7. Executor kickoff instruction (copy/paste, no duplicate questions)

```text
START ML-07 — TERMINAL STT→LLM→TTS HARDWARE SMOKE.
Read docs/voice-coach/minilabs/ML-07-TERMINAL-STT-LLM-TTS-HARDWARE-SMOKE.SPEC.md plus AGENTS.md and the owner-approved isolated minilab handoff. Create a new isolated research worktree from feature/livekit-web-integration, implement the terminal CLI + localhost Chrome SpeechRecognition page, fixed Ollama qwen2.5:0.5b client, gated Edge TTS adapter, real CPU/RAM probe, deterministic tests and user README. Run all feasible tests; commit only research artifacts and return exact one-command Windows steps and evidence. Do NOT ask again about stack, branch or permission for isolated research. STOP online Edge calls if vendor privacy/terms authorization is unresolved and report this as BLOCKED_PROVIDER_TERMS; do not substitute providers. No production implementation, merges, deploys, or gate PASS.
```

## 8. Primary sources

- MDN Chrome Web Speech browser/remote processing: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- Ollama streaming API: https://docs.ollama.com/api
- Existing ML-02 provider limitation: [independent review](reviews/ML02-20261108-R1-INDEPENDENT-REVIEW.md)
- Approved external execution workflow: [handoff](EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md)
