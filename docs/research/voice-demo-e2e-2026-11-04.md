# Voice tutor demo E2E — 2026-11-04

## Hands-free LiveKit follow-up — 2026-11-05

The page now starts a LiveKit room, publishes the microphone continuously, and lets AgentSession detect turns and interruptions. Zipformer INT8, Qwen2.5-0.5B/LFM2.5-350M through local Ollama, Pocket 7M, and VAD all ran in Debian WSL. The model selector waits for the agent's server acknowledgement and applies the selected model on the next turn.

- Chromium fake-microphone smoke: transcript, tutor reply, and Pocket audio completed over the LiveKit WebRTC path.
- Barge-in smoke: a second phrase arrived while the tutor was speaking; the first tutor transcript stopped mid-sentence, then the next learner transcript and tutor reply followed.
- LFM smoke: the server acknowledged `hf.co/LiquidAI/LFM2.5-350M-GGUF:Q4_K_M` and used it for the following turn. The answer was understandable but did not handle the sample's context reliably; this is not a tutor-quality pass.
- Tailnet media route: LiveKit advertises Windows Tailscale IP `100.105.19.50`; Tailscale Serve forwards TCP ICE port 7881 to WSL localhost. `Test-NetConnection 100.105.19.50 -Port 7881` passed on the host. Funnel still serves the page and signaling and remains internet-public.

These checks used Chromium with prerecorded audio as a fake microphone on the development host. A physical microphone/speaker session and a second tailnet device have not been tested. The remote-device step is ready for user review; the prior WebSocket latency table below is historical and does not measure this LiveKit flow.

## Result

One browser session completed two recorded-audio turns through the existing Tailscale Funnel URL. The page used its server WebSocket path and successfully switched from Qwen2.5-0.5B to LFM2.5-350M between turns. Both responses included Zipformer transcripts, Ollama model replies and Pocket 7M WAV audio; Chromium fired the media `playing` event for both WAVs. The session ended cleanly.

- Demo: <https://gip.taile8926a.ts.net/voice>
- Topic: Travel in London
- Server: Debian WSL; Ollama at `127.0.0.1:11435`, API at `127.0.0.1:8000`, Zipformer/Pocket speech bridge at `127.0.0.1:18766`, Pocket at `127.0.0.1:18765`.
- Client: headless Chromium with microphone permission and a prerecorded human voice sample passed as a fake microphone.
- Tailscale status: Funnel is on and proxies `https://gip.taile8926a.ts.net` to `http://localhost:5173`. Funnel is public on the internet; this is not restricted to tailnet devices.

## Browser turn measurements

Latency is measured from the browser sending the completed WebM recording over WebSocket until the full server response frame (transcript, model reply and complete WAV) arrived. It includes STT, LLM, TTS and response transfer. It excludes the 8.5-second recording period and is not first-audible-audio latency.

| Model | Send-to-response | Transcript | WAV | Playback |
|---|---:|---|---:|---|
| Qwen2.5-0.5B Q4 | 2.54 s | Recognized the London society passage; repeated the ending | 314,940 base64 characters | `playing`, 4.92 s |
| LFM2.5-350M Q4_K_M | 3.06 s | Recognized the same passage; repeated its ending | 299,580 base64 characters | `playing`, 4.68 s |

These two turns show that both model choices complete the recorded-audio server flow. A repeat run after restarting the API measured 3.76 s for Qwen and 2.70 s for LFM, demonstrating variability with only one turn per model. This does not establish the proposed 1.0-second p50 / 1.5-second p95 first-audio target, model quality, pronunciation diagnosis, streaming behavior, or multi-user capacity. The recognized text contained repetition because the sample played through an 8.5-second recording window. Test a live microphone and speaker on the target device before making a real-time suitability decision.

## Verification

- Playwright Chromium through the HTTPS Funnel: session start, microphone capture, Qwen turn, model switch, LFM turn, visible transcript, playable WAV, and session end all passed.
- Web package: `corepack pnpm test` — 15 passed; `corepack pnpm build` — passed; `corepack pnpm lint` — passed with existing warnings.
- Backend voice slice: 36 tests passed.
- Full `make check`: web/Turbo and `uv lock --check` passed; backend suite had 152 passes and 6 failures. Four failures are translate route tests and two are xray route tests (404). The two architecture import failures from the earlier run were corrected by routing the protocol helper through the application layer. The translate/xray route failures are outside this voice demo.

## Try it

1. Connect the browser device to the Tailscale network, then open <https://gip.taile8926a.ts.net/voice> and allow microphone access. Funnel serves the web/signaling publicly; LiveKit media ICE TCP is tailnet-only on port 7881.
2. Select Qwen or LFM, start practice once, and speak naturally. No per-turn send button is used; interrupt the tutor to begin another turn.
3. Use **Mute microphone** or **End session** as needed.

Keep Vite, the WSL API, agent, Pocket, and Zipformer bridge running. The server-first inference path uses Qwen by default and does not include RAG.
