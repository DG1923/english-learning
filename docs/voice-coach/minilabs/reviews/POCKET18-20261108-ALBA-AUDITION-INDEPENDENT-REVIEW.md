# Pocket TTS 18M English voice audition — independent evidence review

**Date:** 2026-11-08  
**Scope:** independent **report** review and recording the owner's **Alba** research voice preference. No experiment executed by this reviewer; no production code changed.  
**Input:** owner-supplied Markdown "Pocket TTS real-time voice audition — 2026-11-08". Audio WAVs, JSON metrics, source diff, command transcripts and interpreter environment were **not uploaded** for direct verification.  
**Disposition:** `AUDITION_RESEARCH_TASK_CLOSED_BY_OWNER__EVIDENCE_SELF_REPORTED__ALBA_SELECTED_FOR_MINILAB_ONLY`. Other CPU-TTS research/integration and Gate R remain OPEN.  
**Architecture note:** production TTS selection remains **Edge TTS online**, until changed through a separate product decision/ADR with relevant trade-offs/QA. This research **does not** authorize a provider swap.

## 1. Exact reported setup

- Execution: WSL2 Debian, **Pocket TTS 3.3.0**, `english_18m_2026-10` weights, `RAYON_NUM_THREADS=3`, original Python benchmark with proposed `--voice` and `--realtime-demo`, floating PCM streamed to `ffplay` through WSLg.
- Three final runs (Alba, Anna, Charles) reported `ffplay_exit_code=0`, files generated, zero stream-buffer deficit. Physical audibility at actual speakers **not independently observed**.
- Common short English sample included vowel pairs `ship/sheep`, `sit/seat`, `full/fool`, dates, numbers and tea request.
- faster-whisper `base.en` CPU int8 3-thread transcription screen was **not** a native-speaker pronunciation or naturalness assessment.
- Output WAV/JSON reportedly saved outside repo under Windows Temp. No file bytes provided; preservation/reproducibility cannot be assumed.

## 2. Reported measurements (research claims, not independently recomputed)

| Voice | First chunk | Stream-feed duration | Playback completed | Generated audio duration | Stream RTF (feed/audio) | ASR screen |
|---|---:|---:|---:|---:|---:|---|
| **Alba — owner selected** | **55.0 ms** | **4.615 s** | **9.201 s** | **8.44 s** | **0.547** | `fool` → `full`, others noted as recognized |
| Anna | 42.8 ms | 8.050 s | 12.036 s | 11.32 s | 0.711 | `fool` → `full` |
| Charles | 97.6 ms | 7.147 s | 11.026 s | 10.36 s | 0.690 | `fool` → `full`; `ship/sheep`, `sit/seat` also confused |

**Interpretation limits:**
- For Alba, the reported first audio chunk at 55ms and RTF `0.547` are **promising for the tested standalone playback path**. The 0.547 value is **not** pure inference RTF: stream-feed includes `ffplay`/OS backpressure and the speech durations differ by voice. Audio reached a WSLg player process, which is **not independent confirmation of physically audible speaker output**.
- All three reported stream RTF values are below 1 (stream fed faster than full audio duration) **on this WSL test environment**; the previously suggested `≤0.5` target is **not met by these feed RTF numbers** (Alba 0.547). This does not itself establish feasibility of an Ollama+STT+TTS co-located ~4GiB stack.
- Whisper one-pass transcriptions may differ due to recognition model errors, recording conditions or prosody; no claim of objectively failed `fool` pronunciation is justified without listening and expert labels.
- No independent first-audible, barge-in cancel deadline, latency p95 across many turns, real CPU/RSS/swap/4GiB container evidence, or concurrent Qwen load was provided in this audition report. "Realtime" in the trial means **streamed feed/player and faster-than-output-duration**, not production live conversation.

## 3. Repository verification and provenance gap

On `feature/livekit-web-integration`, `scripts/benchmark-light-tts.py` was fetched and **did not contain** either literal `--voice` or `--realtime-demo` at review time (blob SHA `5c2f21cebaae7d08bb2c76202ae2ffed0f6004f8`). The user-provided command points to a local directory `pocket18-realtime-20261108`, which is not itself a branch name or GitHub revision. No pushed benchmark-change commit SHA or source artifact was provided, and no source/tests were independently run.

**Recommended archiving action for external executor:** commit the actual research-only benchmark changes to a safe research branch or attach a versioned diff, plus redacted generated JSON reports and exact CLI stdout/checksums; keep WAVs private/nonpersistent as appropriate. Do not merge product configuration.

## 4. Decision and scope

**Recorded owner decision as presented:** **Alba** is the selected **Pocket 18M English preset for this minilab**; the owner considers the **audition comparison task** sufficiently complete and closed. No additional comparative audition is required merely to rechoose among Alba, Anna and Charles.

This closure applies **only to the human voice-preset audition research task**. It does not mean:
- Pocket replaces approved Edge TTS in production;
- a CPU TTS model passes 4GiB co-location or worst-case cancellation;
- the entire CPU-TTS research workstream/Gate R is passed;
- formal pronunciation/CEFR assessment, Gate V physical G50 or independent scoring is complete;
- Gate E production code is authorized.

**Follow-up only if pursuing CPU TTS as a new production alternative:** separate owner architecture change approval, verify actual model/voice license, pin model/runtime, run integrated Ollama + Pocket 18M CPU load/first-audible/cancellation tests on **truly limited** ~4GiB host with source artifacts and independent acoustic QA. No provider switch implied by this report.

## 5. Review outcome

`CLOSED_FOR_VOICE_AUDITION_ONLY` with **Alba** as research voice selection; `SELF_REPORTED_EVIDENCE_NOT_INDEPENDENTLY_REPRODUCED`; `PRODUCTION_TTS_UNCHANGED_EDGE`; `GATE_R_PENDING`; `GATE_E_NOT_AUTHORIZED`.
