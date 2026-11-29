# Branch gap register — source audit vs Blueprint (2026-11-07)

| ID | Topic | Baseline (source-inspected) | Target / action | Status |
|---|---|---|---|---|
| GAP-01 | Tutor model runtime | `audio_pipeline.py` sets llama.cpp; worker base URL default `11435/v1` | Ollama Qwen 2.5 0.5B | OWNER_SELECTED / IMPLEMENTATION_PENDING |
| GAP-02 | TTS | worker `PocketTTS` + WAV full-response | Edge TTS cancellable, streaming proven | OWNER_SELECTED / SPIKE_PENDING |
| GAP-03 | True barge-in | web drops finals during tutor speech; server allows interruptions | Prove user interruption on real mic / no echo false trigger | BLOCKED_REAL_DEVICE |
| GAP-04 | STT event source | browser SpeechRecognition + optional server STT URL; room mic published | explicit topology/provenance/ordering contract | PENDING |
| GAP-05 | Auth | dev-only `/livekit/token` accepts user ID + room without auth | authenticated scoped room/token | BLOCKED_SECURITY |
| GAP-06 | Session timer/coaching | implementation not established against latest Blueprint | deterministic pause/expiry/early end/retry | PENDING |
| GAP-07 | Scoring | older scorecard / xray exists | evidence-calibrated 6 skills, missing N/A, no pronunciation fabrication | PENDING |
| GAP-08 | Browser/device | synthetic tests exist, not physical acceptance | G50-W1..W4 Windows 11 25H2, two Chrome Stable generations | NOT_RUN |
| GAP-09 | Performance | previous synthetic/CPU results exist | >=200 real turns; p95 speech-end to first audio <=2s under approved network | NOT_RUN |
| GAP-10 | Privacy | historical recording/trace structures need audit | explicit opt-in, max 30 days transcript/report, no raw audio, deletion | PENDING |

No item in this register is a PASS merely because a component exists. Reference branch tree: `b09af7135a502fad12b8836d374aee09432ea9fd`.
