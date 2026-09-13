# EL-2b-sentence-limits — Spec

**Date:** 2026-09-13  
**Status:** Approved  
**Ticket:** EL-2b-sentence-limits

## Purpose
Cap shadowing sentence length/duration via YAML settings so auto-caption blobs become usable timed lines; VI remains track-only.

## Do
- Add `transcript.max_duration_ms` and `transcript.max_chars` to `settings.yaml` (sensible defaults e.g. 10000 / 140)
- After merge (and for single long cues), split text+time windows by those limits (prefer whitespace/comma breaks)
- Load limits via existing settings loader; document in README

## Do not
- Machine-translate EN→VI
- Change YouTube fetch priority rules beyond existing

## Done when
- [ ] Settings control split behavior
- [ ] Unit tests cover over-long cue split
- [ ] VI still only from `vi*` tracks
