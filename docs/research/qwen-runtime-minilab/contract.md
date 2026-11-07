# Qwen 2.5 0.5B runtime minilab — frozen contract (2026-11-07)

Skill: `agent-evaluation` (installed) drives procedure. `research`, `diagnose`,
`code-review-expert` not needed for benchmark-only task. LiveKit-doc skills not
applicable (no agent code change).

## Identities (exact bytes)
- Baseline engine A: Docker Ollama `english-learning-ollama-1`, image
  `ollama/ollama:latest`, version 0.40.13, endpoint `http://127.0.0.1:11435/api`,
  model `qwen2.5:0.5b`, quantization `Q4_K_M`, Ollama blob
  `sha256-c5396e06af294bd101b30dce59131a76d2b773e76950acc870eda801d3ab0515`,
  size 397807936 bytes, digest `a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67`.
- Candidate engine B: isolated llama.cpp `llama-server` version 0.8.0-dev
  (build 12019, commit 1052f7e1d), binary
  `/home/giap/qwen-runtime-minilab/llamacpp-b12019/llama-b12019/llama-server`,
  serving the **exact same GGUF bytes** copied via
  `docker cp english-learning-ollama-1:/root/.ollama/models/blobs/sha256-c539...`
  to `/home/giap/qwen-runtime-minilab/qwen2.5-0.5b-ollama-exact.gguf`
  (sha256 `c5396e06af294bd101b30dce59131a76d2b773e76950acc870eda801d3ab0515`).
  Previous HF cache file (491400032 bytes) is NOT used — sizes differ, so it
  would violate exact-match. Port `127.0.0.1:18082`, CPU-only.
- Quantization match: PASS (same bytes, Q4_K_M). No incompatibility stop.

## Frozen cases (rev `qwen-minilab-v1`, 6 cases)
Same tutor prompt as `scripts/benchmark-voice-models.py`:
system = `You are an English conversation tutor. Reply in 1-2 short sentences,
then ask one follow-up question. Target phrases to use: {phrase}.`
user texts: hotel/food/grammar/work/meaning/travel (see script CASES).
`num_ctx=2048`, `num_predict/max_tokens=80`, `temperature=0`, `seed=42`.
Ollama `keep_alive=5m` for warm; `keep_alive=0` to unload for cold.
llama.cpp flags: `-m <exact gguf> -c 2048 -t 3 --port 18082 -n 80`
  plus per-request `temperature 0`, `seed 42`, `max_tokens 80`
  (`--n-gpu-layers 0` default CPU; no GPU in WSL).
Output cap 80 tokens both engines.

## Repeat plan and order
- 3 cold-starts per engine (unload/restart + single `Say hello.` probe).
- 30 warm requests per engine: 6 cases x 5 repeats, case order shuffled with
  seed 1234, engines interleaved per pair (random first-engine per pair,
  seed 999) to control drift. No retry-until-green; every attempt kept.
- Budgets: per-request timeout 120 s; total budget ~30 min; stop on repeated
  infra outage and mark inconclusive.

## Metrics
TTFT (first content chunk), total LLM latency, generation tokens/s
(Ollama `eval_count/eval_duration`; llama.cpp `timings_predicted_n/timings_predicted_ms`
or wall-clock fallback with `n_predicted` noted), cold load time
(Ollama `load_duration`; llama.cpp server-ready + first-request wall),
CPU/RAM sampled equivalently (docker stats snapshot + `/proc` RSS sampler
every 200 ms during each request for both engines; Ollama container RSS vs
llama-server process RSS, clearly labeled, not compared as equal).
Per-case + median/p95; Wilson 95% interval for success proportions;
descriptive latency stats only (no equivalence claim from overlap).

## Decision rule
Report-only minilab. No production wiring/runtime/default change.
Speed-only unless spot checks pass: string checks (`?`, phrase, words) are
not quality scores. Quality verdict only from manual spot read, else state
`speed-only, not model quality`.

## Harness validation (must pass before measuring)
- known-pass: valid warm case returns non-empty reply, TTFT>0, total>0.
- known-fail: unknown model name must be classified as request failure
  (not infra), harness must not crash.
- outage: bad port must be classified as infra failure (connection error),
  trace excludes bodies beyond case text.
