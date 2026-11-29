# VOICE-001 Intake

The goal is to complete the real-time, audio-first Voice Speaking Coach in `docs/documents/voice-speaking-coach-production-spec-v2.md` and the user-authored QA pack at `docs/scenarios-testing/voice-agent/voice-agent-qa-pack/`.

Confirmed choices:

- Use only Qwen 2.5 0.5B through Ollama. This supersedes the earlier llama.cpp decision.
- Use LangChain + LangGraph for tutor API calls, conversation orchestration, and tracing; do not use direct provider SDKs for this path.
- Track issues locally, one ticket at a time. Do not create/update GitHub issues.
- Before Executor, pass through Spec, Acceptance, Search-Before-Build, and Planner phases and record their artifacts.
- During Executor, use Orca/OpenCode with Muse 1.3 as the worker model; verify the actual selected model before dispatch.
- No bypasses: mocked or injected paths may support lower-level tests but cannot pass real microphone/WebRTC or human conversation-quality acceptance.

Current limits:

- The source tree is already dirty. Treat existing code changes as unverified until inspected and tested on the active SHA.
- `pstack`/`ps-*` are unavailable in the current host/repo; keep a capability gap and use the local artifacts until the tool exists.
- Device/network support, echo policy, STT/VAD implementation, retention policy, and latency feasibility remain open in the production spec.
