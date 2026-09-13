# English Learning — Project SRS (stub)

## Goal

Web app for English **shadowing** with YouTube videos: sentence EN + translation, optional pronunciation check, vocabulary lists.

## Status

Skeleton only (`EL-0-stack`). Feature mechanisms live in:

| Feature | Spec path (to write later) |
|---------|----------------------------|
| Shadowing playback / captions | `SRS/features/shadowing/spec_shadowing.md` |
| Pronunciation check | `SRS/features/pronunciation/spec_pronunciation.md` |
| Vocabulary lists | `SRS/features/vocabulary/spec_vocabulary.md` |

Use each `spec_*.md` as the source to cut GitHub issues. Implement slices via gsuper (`.agent-workflow/specs/` + plans) after the feature SRS exists.

## Non-goals (for now)

- Native mobile
- Pronunciation engine choice (deferred until pronunciation SRS)
