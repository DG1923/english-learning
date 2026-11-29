# ADR-010 — Edge TTS direction (draft)

**Status:** Draft; owner-selected product direction, technical architecture not approved.  
**Date:** 2026-11-07  
**Owner choice:** Use Edge TTS for speech synthesis. Tutor remains fixed Qwen 2.5 0.5B via Ollama.  
**Decision source:** `docs/documents/DECISIONS.md` owner amendment and the Gate 50 follow-up.

## Context

The current workspace contains a Python `edge-tts` adapter. Its source invokes the online Edge TTS service, collects streamed chunks into a byte buffer, then returns the complete audio payload. The user-selected `Edge TTS` direction is therefore recorded as this server-side adapter for research, but the integration is not verified for LiveKit streaming or cancellation.

The linked Chrome `chrome.tts` reference is an extension TTS API; it is not a web-app STT API. Browser STT remains a separate Gate 50 question.

## Direction

- Use Edge TTS as the selected synthesis direction. Do not substitute another TTS service without owner approval.
- Keep the fixed tutor model Qwen 2.5 0.5B through Ollama.
- Treat the current `edge-tts` Python client as a candidate implementation, not an approved production adapter.

## Consequences and constraints

- Edge TTS is online; text submitted for synthesis leaves the application server. The privacy notice and consent flow must name this third-party processing. Confirm exact data handling for the selected client/service; do not assume browser Read Aloud documentation completely specifies it.
- The current adapter buffers audio before returning it and returns empty bytes on broad exceptions. The required first-audio streaming, cancellation, failure reporting, and latency behavior are not yet proven.
- Gate R must verify dependency license, service terms/availability, data boundary, async chunk handling, cancellation on interruption, errors, voice selection, and latency against LiveKit Agents 1.8.10.
- If a required criterion fails, stop at Gate R and report evidence/options; do not silently replace Edge TTS.

## Evidence to close this ADR

- Primary sources and current repo observations: `docs/research/VOICE-001.md`.
- Required proof: an approved browser/STT matrix; real service spike with streamed first audio, interruption cancellation, error behavior and trace/timing evidence; dependency/license and service-terms review; privacy/consent review.
- No compatibility spike, production wiring, or real-device test is claimed in this draft.
