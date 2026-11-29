# Gemma Voice pilot and next learning phase

The owner selected Gemma 4 E4B for the LiveKit path. The conversation teaching policy stays as it is for the pilot. Courses UI acceptance is deferred. This supersedes the prior Qwen choice for LiveKit only. The legacy WebSocket path still uses Qwen. There is no automatic failover policy in this change.

Set `LLM_API_URL` and, when the endpoint requires it, `LLM_API_KEY` in the API/worker environment or private dotenv. The LiveKit worker uses the Gemma model ID from `apps/backend/config/settings.yaml` unless `LLM_API_MODEL` is supplied. Set `VOICE_STT_URL`, `VOICE_STT_MODEL`, and `VOICE_SPEECH_URL` for the available speech endpoints. Set `VITE_VOICE_SERVER_STT=true` when the worker has server STT, so two recognizers do not submit the same spoken turn. Local WSL relays and device-specific paths from the test preview are deployment details.

## Remaining pilot verification

- The HTTPS preview completed a synthetic mic turn with real LiveKit, Whisper, Gemma and Pocket TTS. Repeat on the candidate revision. Verify signed-in room ownership at the API boundary, audible output on a real device, disconnect/reconnect, and safe retry on inference timeout. The demo proxy login filter does not establish room ownership. The existing token route is marked dev-only and accepts caller-supplied identity and room.
- A clean Shadowing test exposed a YouTube anti-bot response. Real YouTube audio and fresh-caption ingestion need a separate pass. Captions from cache and playback fixtures remain useful to exercise the practice UI.

## Voice tutor

The current worker has a short instruction-based conversation. It can ask a follow-up without checking if the learner understood or can reuse a correction. Start by comparing the current prompt to a small lesson flow with an explicit objective and a learner-owned retry. Give at most one useful correction, wait for a retry, then ask for independent use in a different context. Treat uncertain STT as a clarification case. Report what the learner actually practiced in the recap.

Build a repeatable harness before tuning the prompt. Use a versioned suite of synthetic scripted turns and audio: correct answer, grammar error, repeated error, retry succeeds, transfer fails, silence, hesitation, misheard speech, barge-in, disconnect and timeout. Compare the same case set for the current baseline and each candidate, retain failed runs, and capture prompt/model/config versions. Use assertions for turn order, one response per utterance, expected lesson-stage transitions and stale PCM rejection. Use human rubric sampling for appropriateness, correction quality and actionable feedback. Measure speech end to first audible output, early cutoffs, and audible interruption stop separately from model timings. Preserve a second run on real Chrome devices for physical audio and recovery.

## Shadowing

Current Studio supports timed captions, selection, Loop and Auto-pause. Add a record/replay cycle per selected sentence: play the original, record on mic by button or keyboard, then play the original and learner take side by side. Keep each take in memory by default and make retry explicit. Compare normalized STT words against the selected cue to show missing, extra and changed words. If recognition is uncertain, let the learner replay and try again. Defer phoneme-level labels until a dedicated assessment method has been validated. Verify permission denial, quiet input, changing sentences mid-recording, mobile Safari formats, and player/audio focus. Allow saving a word or phrase with the sentence and source timestamp once recording/replay works.

## Vocabulary

The current app has curated exam/level cards and per-account review scheduling. Improve the first visit with a Due Today action and a guided first review from the dashboard. Grow the catalog through curated exam/topic decks and a personal word bank populated by the learner or by saving terms from Shadowing. Preserve the source context and deduplicate. Then add searchable decks, pronunciation variants, and contextual practice through Dictation and a short Voice exercise. Track first review completed, return for a due review, and delayed recall separately. Establish a baseline before using those metrics to claim wider adoption.
