# VOICE-001 Reuse and Runtime Research

**Status:** Preliminary research; Gate R is not closed.  
**Contract:** [Acceptance contract](../acceptance/VOICE-001.md); production spec v2.0.4-draft.  
**Owner-decision record:** [DECISIONS.md](../documents/DECISIONS.md).  
**Runtime selected:** Ollama + fixed `qwen2.5:0.5b`.  
**Search date:** 2026-11-07.

## Repository evidence

Commands: `rg -n -i 'langchain|ollama|openai|livekit.agents' apps/backend/pyproject.toml apps/backend/src apps/backend/scripts uv.lock docker-compose.yml` and `rg --files docs/scenarios-testing/voice-agent`.

- `docker-compose.yml` already defines Ollama and defaults the tutor model to `qwen2.5:0.5b`; it exposes Ollama on host port 11435 and backend URL `/v1`.
- `apps/backend/pyproject.toml` already includes `langchain-openai>=0.3`; `uv.lock` resolves `langchain-openai 1.7.3`, `langchain-core 1.7.2`, and `livekit-agents 1.8.10`. `langgraph` is not declared in backend dependencies.
- `infra/llm/llm_langchain.py` uses LangChain `ChatOpenAI` against an OpenAI-compatible base URL; app dependency injection uses this adapter.
- `scripts/livekit_agent.py` still constructs `livekit.plugins.openai.LLM` directly for tutor generation and imports `httpx` for lifecycle calls. This conflicts with the owner’s “LangChain/LangGraph instead of provider SDK” preference for API integration; it needs a focused adapter/orchestration design before implementation.
- `domain/voice/audio_pipeline.py` and several ticket drafts still label the model runtime llama.cpp. Existing worktree files are dirty/user-owned; this research records the findings and does not change code.
- Existing voice QA pack is a valuable test source but has stale dual-model Qwen/LFM acceptance and still identifies spec v2.0.0. Its catalog must be reconciled with the fixed Ollama contract before Gate T.
- Installed source inspection (resolved through `uv run --project apps/backend python`): `livekit.agents.llm.LLM` is an abstract interface with `chat(...) -> LLMStream`; the existing `livekit.plugins.openai.LLM` implements it. LangChain `ChatOpenAI` exposes async streaming. No built-in LangChain-to-LiveKit bridge was found in the inspected package entry points. A custom bridge must preserve streaming, cancellation, metrics, tool compatibility, and errors; prove this with a spike before implementation.

## Runtime minilab evidence

See [`qwen-runtime-minilab/report.md`](qwen-runtime-minilab/report.md) and raw rows. The same exact Q4_K_M bytes were tested with 30 warm and 3 cold requests per engine. Ollama warm total median was 0.392s and TTFT median 0.048s; llama.cpp was 0.505s and 0.285s. Warm total p95 was 1.153s vs 1.121s. Thus Ollama led on medians/TTFT while p95 total was close and slightly favored llama.cpp. The test was CPU-only with short text prompts; it does not settle conversation quality, streaming-to-audible latency, full-duplex behavior, or device/network performance.

## Primary-source review

- Ollama documents `POST /api/chat`, streaming by default, model identity, and generation timing fields: [Ollama chat API](https://docs.ollama.com/api/chat).
- Ollama documents local OpenAI-compatible chat endpoints at `/v1/chat/completions`: [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility). This supports reuse of the current LangChain OpenAI-compatible adapter, subject to exact-version testing.
- LangChain documents `ChatOllama` in the `langchain-ollama` package, including native async and token-level streaming support: [LangChain ChatOllama integration](https://docs.langchain.com/oss/python/integrations/chat/ollama). This package is not currently in the backend dependency list.
- LangGraph documents a stateful graph runtime and streamable graph events, with explicit state/control flow as the reason to use it here: [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview) and [LangGraph streaming](https://docs.langchain.com/oss/python/langgraph/streaming). LangGraph is not installed in this backend today. The upstream repository declares MIT licensing: [LangGraph source/license](https://github.com/langchain-ai/langgraph).

## Owner amendments and browser/TTS source checks (2026-11-07)

- Gate 30 is resolved as the mean of valid, validated skill scores with an explicit contributing count `n/6`; the draft interprets `n=0` as Overall `N/A`, pending Gate T review. Gate 36 is resolved as learner-controlled difficulty: the AI may suggest a level but never changes it automatically, including during a session. These are product choices, not score-method validation or Gate A approval.
- The owner selected Edge TTS. Assumption for this draft: use the existing server-side Python `edge-tts` adapter in `apps/backend/src/english_learning_api/infra/tts/edge_tts.py`. Its installed-source pattern streams chunks from the online service but then buffers all chunks before returning bytes; reliable first-audio streaming and cancellation into LiveKit are not proven. The adapter also catches all exceptions and returns empty bytes, so operational error behavior must be verified before using it as production proof.
- The upstream [`rany2/edge-tts` README](https://github.com/rany2/edge-tts) describes a Python client for Microsoft Edge's online TTS service. This is a community client of an online service, not evidence of a vendor-supported product API. Microsoft documents that Edge online voices for Read Aloud send text to Microsoft for synthesis ([Edge privacy documentation](https://learn.microsoft.com/en-us/legal/microsoft-edge/privacy)); confirm exact data handling for the selected client/service before release rather than assuming the browser Read Aloud policy fully describes it.
- The owner-linked [`chrome.tts` reference](https://developer.chrome.com/docs/extensions/reference/api/tts?hl=vi) is a Chrome Extensions TTS API; it is not an STT API and is not directly callable by the current website as an extension API.
- Chrome documents on-device Speech Recognition for the Web Speech API in [Chrome 139](https://developer.chrome.com/blog/new-in-chrome-139?hl=en). Microsoft documents local `SpeechRecognition` in [Edge Canary/Dev 150.0.4076+](https://learn.microsoft.com/en-us/microsoft-edge/web-platform/speech-recognition-api), with a feature flag and a limited language list. Owner chose Chrome Desktop Stable browser-provided STT and explicitly permits browser-hosted cloud recognition. This is a product choice, not proof that Chrome Stable exposes the required API/provider/language on the target host; record actual mode and verify full-duplex behavior in Gate R/physical acceptance.
- The current dirty `domain/voice/audio_pipeline.py` still sets `TUTOR_RUNTIME = "llama.cpp"`, which conflicts with the fixed Ollama decision. This source remains unverified/user-owned in this pre-Executor phase; reconcile it only in an authorized implementation ticket.

## Candidate assessment

| Candidate | Reuse / fit | Cost and unknowns | Decision |
|---|---|---|---|
| Ollama with existing `langchain-openai` adapter over `/v1` | Already installed; existing adapter is in the FastAPI composition root; Ollama officially supports the protocol | Must test streaming/cancellation, tracing, and compatibility with LiveKit Agents 1.8.10; protocol feature parity must be checked | Preferred minimal path, pending compatibility spike |
| Native `langchain-ollama` / `ChatOllama` | First-party LangChain integration; async and token streaming documented | Adds a package and a second adapter path; LiveKit bridge and cancellation still need validation | Keep as alternative if `/v1` adapter misses required semantics |
| Direct OpenAI/Ollama provider SDK in app code | Existing LiveKit plugin uses this pattern | Conflicts with owner’s explicit API integration preference and splits tracing/model policy | Reject for application-level tutor API calls |
| Custom LLM / turn orchestration | Can match required interfaces precisely | Highest maintenance; unjustified until supported LangChain composition fails a real compatibility test | Do not build without a failing spike and documented reason |

## Reuse decision

**`BUILD_MINIMAL_ADAPTER` after an OPEN-SPIKE.** Reuse the installed LangChain OpenAI-compatible adapter with Ollama `/v1`; add LangGraph for explicit conversation state/control and traceable graph events, as requested by the owner. A narrow adapter is needed to implement the LiveKit 1.8.10 `LLM.chat(...) -> LLMStream` contract. No direct provider SDK should be introduced for tutor API calls. Do not proceed with production implementation until the spike verifies async streaming, cancellation, errors, metrics, and trace lineage on pinned versions. If it fails, stop and return alternatives rather than silently using an SDK.

## Gate R exit checklist

Owner approved Spec/Gate A complete and advanced to Gate T. Gate T remains in progress; this preliminary reuse research does not authorize a compatibility spike or implementation while acceptance details remain unresolved. The selected Chrome STT path still needs compatibility evidence.

- [ ] Inspect exact installed LiveKit Agents 1.8.10 source/API and document the LLM interface.
- [ ] Prototype the adapter boundary with actual installed LangChain, Ollama, and LiveKit packages; prove streaming and cancellation/error behavior (not a toy mock).
- [ ] Confirm LangGraph is needed for the graph boundary and tracing semantics; avoid adding a dependency that has no owner-approved use.
- [ ] Check dependency licenses, maintenance, security posture, resource footprint, and pinned compatible versions before adding anything.
- [ ] Record spike commands/output and update this decision; mark `REUSE_EXISTING`/`ADOPT_LIBRARY` only when the compatibility evidence exists.

Until the compatibility spike and dependency review pass, Gate R remains `BLOCKED`; the Planner may only prepare a conditional draft whose first item is this spike. Executor stays closed.
