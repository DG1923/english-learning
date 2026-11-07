# Qwen 2.5 0.5B runtime minilab — Ollama vs llama.cpp (same exact GGUF)

Report-only benchmark. No application production wiring/runtime/default changed.
No services killed or modified. No commit staged.

## Contract (frozen before runs)
Full contract: `contract.md` (rev `qwen-minilab-v1`).
- Same exact bytes both engines: Ollama blob
  `sha256-c5396e06af294bd101b30dce59131a76d2b773e76950acc870eda801d3ab0515`
  (397807936 bytes, `Q4_K_M`), copied via `docker cp` to
  `/home/giap/qwen-runtime-minilab/qwen2.5-0.5b-ollama-exact.gguf`
  (sha256 `c5396e06…ab0515`). Quantization match: PASS, no incompatibility stop.
  The HF cache file (491400032 bytes) was NOT used — different size, rejected.
- Cases: 6 tutor cases (hotel/food/grammar/work/meaning/travel) with the exact
  system prompt from `scripts/benchmark-voice-models.py`; `num_ctx=2048`,
  `num_predict/max_tokens=80`, `temperature=0`, `seed=42`.
- Plan: 3 cold-starts + 30 warm requests per engine (6 cases x 5 repeats),
  shuffled case order (seed 1234), interleaved engine order per pair
  (seed 999). All attempts kept; infra failures classified separately;
  no retry-until-green.
- Decision rule: report-only; speed-only unless manual spot checks pass;
  string checks are not quality scores.

## Environment / versions
- Debian WSL2, kernel 6.6.87.2, 3 vCPU, 3917 MiB RAM, swap 2048 MiB (0 used).
- Engine A: Docker `english-learning-ollama-1` (`ollama/ollama:latest`),
  Ollama 0.40.13, endpoint `http://127.0.0.1:11435/api`, model `qwen2.5:0.5b`.
- Engine B: isolated `llama-server` 0.8.0-dev (build 12019, commit `1052f7e1d`)
  from `llama-b12019-bin-ubuntu-x64.tar.gz`, flags
  `-m <exact gguf> -c 2048 -t 3 --port 18082 --n-gpu-layers 0 -n 80`,
  per-request `temperature 0, seed 42, max_tokens 80`. Port 18082 (distinct;
  Ollama 11435 and LiveKit 7880/7881/3478 untouched).
- LiveKit container kept running; backend/web containers were already stopped
  and left stopped.

## Harness validation (passed before measuring)
- known-pass (Ollama valid case): PASS — non-empty reply, TTFT>0.
- known-fail (unknown model): PASS — HTTP 404 classified as request failure.
- outage (bad port 19999): PASS — connection error classified as infra.
Run ID: `run-20261107-034915` (see `raw.jsonl` phases `harness`/`env`).

## Results (warm, 30 requests per engine, 0 infra failures)
All 60 warm attempts `ok` with non-empty replies: 30/30 per engine,
Wilson 95% `[0.8865, 1.0]`. Cold 3/3 per engine, Wilson 95% `[0.4385, 1.0]`
(small sample — wide interval, reported as-is).

| Engine | Warm total median | Warm total p95 | Warm TTFT median | Warm TTFT p95 | tokens/s median* |
|---|---|---|---|---|---|
| Ollama | 0.392 s | 1.153 s | 0.048 s | 0.196 s | 47.5 |
| llama.cpp server | 0.505 s | 1.121 s | 0.285 s | 0.399 s | 20.2 |

*Method differs: Ollama = `eval_count/eval_duration` (decode-only);
llama.cpp = `completion_tokens/wall_total` (includes prefill). Do NOT compare
the two tokens/s numbers as engine speed. Wall-clock total for identical
outputs is the fair comparison.

Per-case warm medians (5 repeats each):

| Case | Ollama total med | llama.cpp total med | Ollama TTFT med | llama.cpp TTFT med | Words (Ollama / llama.cpp) |
|---|---|---|---|---|---|
| hotel | 0.393 s | 0.449 s | 0.153 s | 0.249 s | [9,15,5,9,9] / [9]x5 |
| food | 0.269 s | 0.503 s | 0.034 s | 0.310 s | [8]x5 / [8]x5 |
| grammar | 0.298 s | 0.394 s | 0.156 s | 0.264 s | [6]x5 / [6]x5 |
| work | 1.145 s | 1.034 s | 0.050 s | 0.309 s | [37]x5 / [37]x5 |
| meaning | 1.001 s | 0.867 s | 0.046 s | 0.272 s | [29,34,34,34,34] / [29]x5 |
| travel | 0.336 s | 0.483 s | 0.049 s | 0.272 s | [10]x5 / [10]x5 |

Short replies favor Ollama total; the two long replies (work 37 words,
meaning ~30 words) favor llama.cpp total despite slower TTFT. Sample is small
and repeats share cases/state, so these are descriptive only — not proof of a
general speed advantage. String checks (`?`: 0/30 both engines, Wilson 95%
`[0.0, 0.1135]`; phrase hits identical) are not quality scores.

Cold starts (3 each, all `ok`):
- Ollama `load_duration`: 0.543 / 0.543 / 0.545 s; first-request total
  0.877 / 0.861 / 0.880 s.
- llama.cpp server-ready poll: 1.00 s x3 (1 s poll granularity — report as
  ~1 s upper bound, not a precise load time); first-request total
  0.260 / 0.244 / 0.244 s; process RSS 502 MiB x3.
- Ollama container MemUsage warmed from 512 MiB (pre-load) to ~966–970 MiB
  during warm; llama.cpp process RSS 502–510 MiB across warm. Different
  measurands (container vs process) — labeled, not ranked.

## Quality spot check — speed-only verdict
Manual read of repeat-0 replies: both engines returned **identical text**
for all 6 cases (same weights, temp 0). Known tutor content issues persist on
both: hotel reply does not use `check in`; work/meaning answers are long
(37/29 words); zero follow-up questions (0/30 `?`). Determinism is imperfect:
hotel (Ollama 3 variants vs llama.cpp 1) and meaning (2 vs 1) varied across
repeats despite fixed seed. Verdict: **speed-only, not model quality** — no
claim that either engine answers better; content issues are weight/prompt
properties shared by both.

## Files
- `contract.md` — frozen contract.
- `run-qwen-minilab.py` — harness + measurement script (manages llama-server
  lifecycle on port 18082, interleaves engines, writes raw).
- `raw.jsonl` / `raw.csv` — every attempt (run ID `run-20261107-034915`,
  env/harness/cold/warm, TTFT/total/tokens, RSS/mem, replies, outcome).
  CSV mirrors JSONL columns.
- `report.md` — this file.

## Skills and validation
- Skills used: `agent-evaluation` (installed; contract/repeat/uncertainty
  procedure followed, including Wilson helper and no-retry rule).
- Skills unavailable/not applicable: `testing-livekit-agents` (no agent-turn
  test — pure LLM latency), `reading-livekit-docs` (no LiveKit API question),
  `diagnose` (no bug to isolate), `code-review-expert` (no code change).
- Validation commands (all inside Debian WSL unless noted):
  `wsl -d Debian -- docker ps`, `docker exec english-learning-ollama-1
  ollama --version` (= 0.40.13), `llama-server --version`
  (= 0.8.0-dev build 12019), `sha256sum` of exact GGUF (= c5396e06…),
  harness `HARNESS OK`, `DONE rows=70` (1 env + 3 harness + 6 cold + 60 warm).
- Post-run state: llama-server stopped; Ollama/LiveKit containers still up as
  before; model unloaded (`keep_alive 0`); no production config edited;
  nothing staged/committed (`git status` shows only untracked
  `docs/research/qwen-runtime-minilab/`).
