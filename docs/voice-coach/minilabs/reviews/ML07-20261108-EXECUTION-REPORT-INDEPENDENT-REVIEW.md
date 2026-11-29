# ML-07 independent review — terminal STT → Ollama → gated Edge TTS hardware smoke

**Date:** 2026-11-08
**Review basis:** owner-pasted external ML-07 execution report; no attached harness/test logs or metrics JSON; test runs are **runner-reported, not independently reproduced**.
**Spec:** [ML-07](../ML-07-TERMINAL-STT-LLM-TTS-HARDWARE-SMOKE.SPEC.md).
**Claimed research branch:** `research/voice-coach-ml07-2026-11-08` from `e75a3ad464926510262eb37a8dc531e153564f6f`. Research branch commit/head SHA **not supplied**; report states files under `experiments/voice-coach/ml07/` but does not expose an immutable commit or uploaded source.
**Reported runtime:** Windows 11 Home `10.0.26300`, Intel i5-13500H, 16 logical CPUs, 16,109 MiB visible RAM, Python 3.14.4 native process; model `qwen2.5:0.5b` digest `a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67`. The requested ~4GiB limited host was **not** tested. `NO_LIVEKIT_TERMINAL_DIAGNOSTIC`.
**Disposition:** `REVIEW_ACCEPTED_FOR_NARROW_DIAGNOSTIC_REPORTING__BLOCKED_MISSING_ARTIFACTS_AND_FULL_PIPELINE`. Research report is coherent on scope; evidence has not been independently reproduced and **does not** prove full STT→LLM→TTS audible operation or Gate R.

## 1. What was reported as executed

- `uv venv .venv --python 3.14`; `uv pip install --python .venv\Scripts\python.exe -r requirements.txt`.
- `.venv\Scripts\python.exe -m unittest discover -s tests -v`: **8 deterministic tests reportedly passed**; fail-first import failure and subsequent GREEN, but raw command output/exit logs were not attached.
- `cli.py --doctor`, `ollama stop qwen2.5:0.5b`, `ollama ps`, `cli.py --benchmark`, `cli.py --run --max-turns 1`.
- `--benchmark` allegedly made **two actual local Ollama requests**, cold and warm. `--run` reportedly received one Chrome final over localhost and one Ollama response. No Chrome permission or human utterance observed independently. **No external Edge TTS requests**, no physical audio, no LiveKit path.

## 2. Measured values as reported by external runner (do not inflate)

| Path | TTFT | Total LLM response | Output tokens | Resource sample |
|---|---:|---:|---:|---|
| Cold Ollama | 1,229.6 ms | 1,397.5 ms | 17 | benchmark sample set: available RAM min 2,561.3 MiB |
| Warm Ollama | 81.5 ms | 201.7 ms | 11 | Python RSS max 59.1 MiB; Ollama family RSS max 570.9 MiB; CPU peak 16.6% |
| 1 Chrome final → local Ollama reply | 232.6 ms | 526.0 ms | 17 | 38 samples, available RAM min **1,703.2 MiB**; Python RSS max 66.1 MiB; Ollama family RSS max 571.3 MiB; host CPU peak 56.7% |

For the single browser-turn run, `local_final_receipt_to_response_ms=762.2` was reported. This is **not** actual human speech-end-to-first audible. Benchmark sampling had only 4 observations; short spikes may have been missed. Host swap used peak ~606 MiB. Native **16GiB** physical capacity and **low observed free RAM** are distinct from an isolated ~4GiB machine; neither is proof of 4GiB readiness. No CPU/GPU inference scaling or concurrent user capacity is supported.

## 3. Exact 16-case status from provided report

| Reported disposition | Cases | Count |
|---|---|---:|
| `PASS_FOR_TEST_SCOPE` | 01, 03, 04, 06, 07, 08, 16 | 7 |
| `PARTIAL` | 12, 13, 15 | 3 |
| `NOT_RUN` / `NOT_RUN_4GIB` | 02, 05, 10, 11, 14 | 5 |
| `BLOCKED_PROVIDER_TERMS` | 09 | 1 |
| **TOTAL** | | **16** |

A positive test for blocking Edge means **the safety gate worked according to report**; it is not Edge TTS integration success. A real model response via browser-final bridge is narrower than real microphone acoustic validation. Failed cases are not silently converted to passes.

## 4. Findings for external executor

1. **ML07-F01 / BLOCKER — incomplete full pipeline:** hard-coded Edge service authorization remains false with zero synthesis requests and no speaker playback, no measurable first audible. Respect legal/privacy terms review and consent; do not unblock by disabling guard or replacing Edge provider. Return `TTS_BLOCKED_PROVIDER_TERMS`.
2. **ML07-F02 / HIGH — reproducibility:** submit the isolated source commit `head_sha` or immutable artifacts, test log and red/green evidence, the two ignored metrics JSON files `ML07-20261108-165300-metrics` and `ML07-20261108-165352-metrics` (redacted), doctor output, environment/requirements pins, actual run output. The report alone cannot establish independent verification.
3. **ML07-F03 / HIGH — hardware viability overclaim risk:** 16GiB Windows host, 2,685MiB pre-run free, ~1,703MiB min available during one short run; **no enforced 4GiB** ceiling or true co-located system profile. Run ML-04 controlled ~4GiB research separately with WSL/cgroup placement including actual processes and safe stops. No inference on maximum concurrent users.
4. **ML07-F04 / MEDIUM — physical STT/voice coverage:** single final event, no permission-negative exercise, no 5–10 human turns or observed speech-end/acoustic timestamp. A consenting manual session and negative Chrome permission test remain open.
5. **ML07-F05 / MEDIUM — negative controls incomplete:** missing Ollama wrong-model/offline branch, injected response timeout/overflow, WebSocket oversized raw frame and bad Host, Ctrl+C shutdown. These can run locally without Edge permission; keep `PARTIAL`/`NOT_RUN` until covered.
6. **ML07-F06 / MEDIUM — latency interpretation:** TTFT 81.5ms warm and local final-to-response 762.2ms are useful **diagnostic measurements** but cannot be compared directly to <=2s physical speech-end→first audible p95; no playback, LiveKit, turn-dispatch or audio measurement was included.
7. **ML07-F07 / INFORMATIONAL — toolchain:** absent `pstack` on PATH was reported rather than fabricated; follow repo AGENTS.md fallback and preserve review artifacts. Python 3.14.4 worked according to report, but deployment baseline still requires independent version/compatibility checks.

## 5. Next research actions, in order

- **First, share immutable research artifacts**: isolated branch commit/PR or directly attached source/test/log/metadata JSON files so the reviewer can verify and reproduce the reported 8 tests and timings. Avoid raw transcript/audio or secrets. This is not a request to reopen selected stack decisions.
- **Second, close safe local tests**: deliberate permission-denied, unavailable/wrong-model, Ctrl+C, bad Host/frame-size, bounded timeouts, 5–10 consented learner turns and better clock/resource samples; run existing exact doctor/bench commands.
- **Third, keep Edge blocked pending provider terms/privacy**, while independently testing offline compressed-audio decoder and simulated cancellation.
- **Fourth, undertake scoped ~4GiB topology/load research** through ML-04 with safe memory limits and explicit processes, not native 16GiB extrapolation.
- **Fifth, only after Edge clearance**, run actual Edge→decoded PCM→speaker and then LiveKit integration separately; physical audible/stop tests remain Gate V prerequisites.

## 6. Review boundary and gate consequences

`ML07_REPORTED_NARROW_STT_TO_OLLAMA_SMOKE__EVIDENCE_NOT_INDEPENDENTLY_REPRODUCED__EDGE_TTS_BLOCKED__4GIB_NOT_RUN`. No production code was changed by this reviewer. This diagnostic does not close ML-02, ML-04, Gate T, Gate R, ADR, Gate P, Gate E or Gate V. **Gate E NOT AUTHORIZED** until separate owner readiness Go/No-Go.
