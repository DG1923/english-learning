# EL-3-json3-word-timestamps — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket:** EL-3-json3-word-timestamps

## Purpose
Replace rolling-VTT merge/hard-split with YouTube **json3** word offsets so shadowing sentences have correct text and timestamps.

## Do
- Prefer `--sub-format json3` from yt-dlp; parse `events[].segs` → words with `start_ms = tStartMs + tOffsetMs`
- Group words into sentences (punctuation / `max_gap_ms`); apply `max_chars` / `max_duration_ms` only by splitting on word boundaries
- Add settings: `transcript.max_gap_ms` (default ~800)
- Fallback to existing VTT parse only if json3 unavailable
- VI still from `vi*` track aligned by time window after EN phrases built

## Do not
- Merge all rolling VTT cues then proportional hard-split
- WhisperX/MFA in this ticket

## Done when
- [ ] Unit tests on json3 fixture → words + phrases without duplicated roll-up
- [ ] Live path uses json3 when yt-dlp provides it
- [ ] Settings document max_gap_ms / existing caps
