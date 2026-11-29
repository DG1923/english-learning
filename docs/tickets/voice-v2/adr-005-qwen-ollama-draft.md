# ADR-005 draft — Fixed tutor model: Qwen 2.5 0.5B via Ollama

Spec: `docs/documents/voice-speaking-coach-production-spec-v2.md` §0.1, §0.2, §12 Workstream B, ADR-005.
Status: product runtime decision accepted 2026-11-07; implementation and quality/E2E verification pending.

## Context

- Existing voice integration uses an OpenAI-compatible LLM URL, but the current checked-in configuration and running service must be verified before claiming the production path is wired.
- The Qwen runtime minilab compared Ollama 0.40.13 and llama.cpp server 0.8.0-dev using the same Q4_K_M bytes and six short prompts. Warm total median: Ollama 0.392s, llama.cpp 0.505s; warm TTFT median: 0.048s vs 0.285s. Warm total p95 was 1.153s vs 1.121s. This is CPU runtime evidence only, not conversation-quality or voice E2E evidence.
- Product owner now confirms Ollama; this supersedes the earlier same-day llama.cpp choice. Keep Qwen 2.5 0.5B as the only tutor model. LFM and runtime model switching remain out of scope.

## Decision

- Serve the fixed `qwen2.5:0.5b` model with Ollama for the voice tutor.
- Keep a provider adapter boundary. For new application-level API integration, use LangChain/LangGraph where appropriate; do not add a direct provider SDK path without an approved exception. Trace session, turn, model, and response IDs.
- Ollama does not imply that the app is proven to meet voice latency or quality targets. Preserve the frozen evaluation set and real-route acceptance gates.

## Alternatives considered

| Option | Evidence | Decision |
|---|---|---|
| Ollama + Qwen 2.5 0.5B | Existing runtime minilab; faster warm median and TTFT, near-equal warm p95 total | Accepted by product owner |
| llama.cpp server + same Qwen weights | Same-weight minilab; slightly lower warm total p95, slower warm median/TTFT; additional runtime setup | Rejected for current target; historical decision |
| LFM or runtime model switching | Prior product direction only | Out of scope |

## Consequences and verification

- AC-14 requires server acknowledgment of the configured Qwen/Ollama runtime and explicit rejection of unsupported model requests; rejection must not generate or route to another provider.
- Benchmark and report cold-start separately from warm p50/p95. Use at least the frozen evaluation set and target device route; do not reuse CPU-minilab rows as voice E2E evidence.
- Record `model_id`, Ollama version, model digest/quantization, prompt version, LangChain integration version, and runtime config in each release evidence bundle.
- Current model quality, real-time audio path, tracing completeness, and production latency remain unverified.

## Rollback

Rollback means reverting the voice application to a previously verified configuration while preserving honest status labels. No alternate model/runtime is in product scope unless a new owner-approved ADR changes this decision.
