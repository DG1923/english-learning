# Voice LLM benchmark handoff — 2026-11-04

## Goal and decisions

Benchmark on Debian WSL for a **single active user** and decide whether the voice tutor can respond in real time. The user plans to run the LLM on the user's device in the future, with embedding, retrieval and pronunciation assessment on the server; the current requested measurements are still on Debian CPU as a first comparison.

**User decision:** choose Qwen2.5-0.5B-Instruct Q4_K_M for the next step. This selects the model only; app integration/runtime deployment has not happened. Preserve tutor-quality checks because the one-shot prompt exposed a content error.

Current shortlist, all quantized:

| Model | Quant | Intended comparison |
|---|---|---|
| Qwen2.5-0.5B-Instruct | Q4_K_M | Existing small-model baseline |
| LFM2.5-1.2B-Instruct | Q4_K_M | Larger instruction model candidate |
| LFM3-1.7B LiteRT | mixed INT4, KV 2048 | User-added on-device candidate |

Use the same short tutor prompt, fixed retrieved teaching passage, generation limit and CPU thread count. Keep thinking disabled where supported. Separate cold load from warm-turn latency. Record TTFT, total response time, generated tokens/s, useful output/role correctness, RSS peak, and whether generation stops naturally or hits the token cap. A single prompt that returns text does not establish real-time performance.

## Debian test environment

- Debian 13.5 in WSL2; 3 vCPU, 3917 MiB RAM (~3.83 GiB), 2048 MiB swap; CPU-only.
- Existing Docker Ollama is version 0.40.13 at `http://127.0.0.1:11435`; leave this service and app configuration unchanged. This runtime did not contain the new candidates.
- Latest standalone llama.cpp CLI installed at `/usr/local/bin/llama`, version `0.8.0-dev` (build 12019, commit `1052f7e1d`); CPU features include AVX2/AVXVNNI.
- LiteRT-LM 0.18.1 installed into `/home/giap/bench-litert/runtime` using a separate uv environment.

## Downloads and run evidence

- Qwen2.5 GGUF: `/home/giap/.cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct-GGUF/snapshots/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf`.
- LFM2.5 GGUF: `/home/giap/.cache/huggingface/hub/models--LiquidAI--LFM2.5-1.2B-Instruct-GGUF/snapshots/8ed288026e23958ad9dfa92d53ed773a8eee7125/LFM2.5-1.2B-Instruct-Q4_K_M.gguf`.
- LFM3 LiteRT model: `/home/giap/.litert-lm/cache/huggingface/litert-community/LFM3-1.7B-LiteRT/LFM3-1.7B_mixed_int4_ekv2048.litertlm`.
- The standalone Qwen3.5-0.8B Q4_K_M file was also downloaded but the user later changed the shortlist to Qwen2.5 and LFM2.5, then added LFM3.
- llama.cpp server briefly loaded Qwen3.5; 12 calls generated 64 tokens each. Server logs show 32–37 generated tokens/s and ~1.7–1.9 s for the generated 64 tokens. **This is not an accepted benchmark result:** the script parsed the stream incorrectly and reported zero words/invalid timing; do not compare or cite it as valid.
- LFM3 ran one CPU prompt with thinking disabled and produced relevant pronunciation guidance, but its response ended mid-sentence at the CLI token cap. **No valid latency or RSS measurement was captured.** Official model card reports Galaxy S26 CPU numbers, not Debian results: [LFM3 LiteRT model card](https://huggingface.co/litert-community/LFM3-1.7B-LiteRT).
- Follow-up one-shot cold process test completed all three models using the same ~40-token prompt, CPU-only on 3 threads for GGUF and LiteRT CPU for LFM3. Raw output: `docs/research/edge-llm-results/cold-once.json`. Qwen2.5: cold process 3.787 s, sampled peak RSS 584.5 MiB; llama.cpp reported prompt 40.7 tok/s and generation 61.9 tok/s, but answer was poor/repetitive and falsely described ship/sheep as short/long forms. LFM2.5: 3.031 s, 1237.1 MiB; prompt 170.2 tok/s, generation 37.2 tok/s; answered as a tutor and asked a follow-up but did not directly explain vowel duration. LFM3: 9.206 s, 1819.5 MiB; relevant answer and question. Times include process/model startup; each result is only one run. This is preliminary evidence only, not a real-time/RAG benchmark. `cold-once.json` RSS is sampled every 50 ms and can miss the peak; GGUF model token rates are llama.cpp CLI reported rates.
- Existing project benchmark script `scripts/benchmark-edge-llms.py` was created for the test but its SSE response parsing is faulty. Fix or replace it before relying on its JSON output.
- The existing voice benchmark reports under `docs/research/voice-model-benchmark-wsl-2026-11-04.md` cover older Ollama prompt tests, not the current llama.cpp/LiteRT comparison.

All llama.cpp and LiteRT inference processes started in this session have been stopped. Existing Docker Ollama/LiveKit processes remain as before.

## Next steps

1. Fix the harness against llama.cpp's actual streaming response schema, or use nonstream completion timing metadata and clearly report TTFT unavailable. Capture output and whether `finish_reason` is `stop` or `length`.
2. Run Qwen2.5 and LFM2.5 sequentially using llama.cpp, 3 threads, context 2048, and the same 4 tutor/RAG cases for at least 3 warm repeats after one warm-up. Capture process peak RSS and cold load separately.
3. Run LFM3 using LiteRT-LM CPU, mixed INT4 / KV2048, thinking off; use a small explicit output cap that preserves a complete response. Measure cold and warm turns in one persistent Engine if the Python API supports it; avoid repeated model-load timing as a proxy for warm inference.
4. Add raw results and concise summary to `docs/research/edge-llm-results/` and update `docs/research/llm-rag-tutor-cpu-2026-11-04.md`. State that Debian CPU results inform the server prototype only; browser performance needs a separate target-device/WebGPU benchmark.

## Related system decisions

- TTS chosen: Pocket 7M. STT chosen: Zipformer 66.11M INT8. These selections have not been integrated into the current application runtime.
- For pronunciation, transcript/G2P alone cannot identify the sound actually spoken. A separate acoustic phoneme assessment/alignment step is still needed before the tutor explains a detected error.
- Do not change the deployed model/app settings as part of this benchmark.
