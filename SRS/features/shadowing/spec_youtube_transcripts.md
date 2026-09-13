# Spec — YouTube transcripts (product)

**Ticket:** EL-2-youtube-transcripts  
**Status:** Aligned with `.agent-workflow/specs/2026-09-13-EL-2-youtube-transcripts.md`

## Mechanism
1. `video_id` = YouTube id from URL.  
2. Backend: yt-dlp list/download EN (manual→auto) + VI if any; parse VTT/SRT; merge sentences with `startMs`/`endMs`; cache by `video_id`.  
3. Frontend: replace demo panel; seek on click; highlight by `currentTime`.

## Not in this ticket
- MT EN→VI, ASR fallback, mic/pronunciation
