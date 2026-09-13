# YouTube auto-captions → timed phrases for shadowing

**Date:** 2026-09-13  
**Scope:** english-learning shadowing app — sentence/phrase units with accurate `startMs`/`endMs`, optional later word highlight  
**Observed case:** `https://www.youtube.com/watch?v=7DncQnIjZmA` — auto VTT ~640 cues; many ~10 ms transitional frames; overlapping/duplicated rolling text; naive merge-then-hard-split garbles text; stable cues often ~1–2 s

---

## Verdict

**Do not treat YouTube auto WebVTT as a list of clean sentences.** Auto tracks are **roll-up / karaoke** captions: short transition cues, overlapping windows, and duplicated text. Word timing *is* encoded — either as **WebVTT cue timestamps** inside VTT, or more cleanly as **`json3` `segs[].tOffsetMs`** from YouTube timedtext (via yt-dlp).

**Best practical pipeline for this app (weak CPU, zero paid API):**

1. Prefer **manual EN** subtitles when present; else auto.
2. Download **`json3`** (fallback: raw **VTT** and parse karaoke tags) with yt-dlp `--skip-download`.
3. Extract **word list** with absolute start times (`tStartMs + tOffsetMs`).
4. Build **phrase/sentence units** by grouping words (punctuation + pause gaps between word starts) — use the first word’s start and last word’s estimated end (next word start, or event duration).
5. Keep VTT “stable cue only” as a **fallback** if json3 is unavailable — never merge all rolling cues and then hard-split by max duration/chars.

**Later (optional word highlight):** reuse the same json3 word offsets when available; only escalate to WhisperX/MFA if captions are missing or quality is unacceptable — those need audio download and meaningful CPU/GPU.

---

## 1. Structure of YouTube auto-caption VTT / rolling captions

### WebVTT (spec)

WebVTT cues have a start/end timestamp range and cue text. Cue text may include **WebVTT cue timestamps** (`<HH:MM:SS.mmm>`) that mark when a point *inside* the cue becomes active — the mechanism players use for karaoke-style word reveal.

- Spec: [W3C WebVTT § cue timestamps](https://www.w3.org/TR/webvtt1/#webvtt-cue-timestamp) — a cue timestamp is `<` + timestamp + `>`; times must increase within the cue and lie strictly between the cue’s start and end offsets.
- Cue text components include timestamps and class spans (`<c>…</c>`): [W3C WebVTT § caption or subtitle cue text](https://www.w3.org/TR/webvtt1/#webvtt-caption-or-subtitle-cue-text).

YouTube auto VTT commonly looks like:

```text
00:00:00.160 --> 00:00:03.270 align:start position:0%

all<00:00:00.240><c> right</c><00:00:00.640><c> last</c>...

00:00:03.270 --> 00:00:03.280 align:start position:0%
all right last apple story of the day
```

(Example pattern documented in [sabbaken/vtt-to-text README](https://github.com/sabbaken/vtt-to-text/blob/main/README.md).)

Implications:

| Piece | What it encodes |
|-------|-----------------|
| Cue `start --> end` | On-screen window for that roll-up frame (often overlapping the next cue) |
| ~10 ms cues | Transition frames between roll-up states (display churn, not speech units) |
| Multi-line cue text | Previous line + newly appended line (roll-up) |
| Inline `<time><c>word</c>` | **Word-level onset times** (karaoke) |
| Stripped plain text of consecutive cues | Heavily duplicated if you concatenate every cue |

**Cue-level start/end alone is not a reliable “spoken phrase” boundary.** Overlap and roll-up are intentional for player display, not for transcript segmentation ([youtube-dl#30833](https://github.com/ytdl-org/youtube-dl/issues/30833) — auto subs duplicate lines because previous line is pushed up as words are spoken; [r/youtubedl / yt-dlp maintainer](https://www.reddit.com/r/youtubedl/comments/1pozwhu/exported_srt_subtitle_sometimes_duplicates_lines/) — roll-up is conveyed by duplicating lines in WebVTT; not a yt-dlp bug).

Our current parser strips all tags (`subtitle_parse.parse_vtt`), so **inline word timestamps are discarded** today.

### YouTube timedtext `json3` (primary structured form)

YouTube’s internal timedtext API exposes formats including `json3`, `srv1`–`srv3`, `ttml`, `vtt` ([youtube-transcript-api#106](https://github.com/jdepoix/youtube-transcript-api/issues/106); yt-dlp maintainer list in [yt-dlp#13353](https://github.com/yt-dlp/yt-dlp/issues/13353): `vtt, ttml, srv3, srv2, srv1, json3`).

Typical `json3` shape (from public samples / community reverse-engineering of timedtext; **not** an official Google public API doc):

```json
{
  "events": [
    {
      "tStartMs": 80,
      "dDurationMs": 3440,
      "segs": [
        { "utf8": "today", "acAsrConf": 0 },
        { "utf8": " we're", "tOffsetMs": 240, "acAsrConf": 0 },
        { "utf8": " going", "tOffsetMs": 400, "acAsrConf": 0 }
      ]
    }
  ]
}
```

([Example fixture](https://github.com/thisis-romar/mcp-youtube-transcript-pro/blob/main/test-output.en.json3); parsing pattern also in [jdepoix/youtube-transcript-api#106](https://github.com/jdepoix/youtube-transcript-api/issues/106).)

| Field | Meaning |
|-------|---------|
| `events[].tStartMs` | Event/cue start (ms) |
| `events[].dDurationMs` | How long the window stays on screen (display duration), **not** always “speech end” ([#106 discussion](https://github.com/jdepoix/youtube-transcript-api/issues/106)) |
| `segs[].utf8` | Word/token text (may include leading space) |
| `segs[].tOffsetMs` | Offset from `tStartMs` → **word start ≈ `tStartMs + tOffsetMs`** |
| Events with only `"\n"` / `aAppend` | Line-break / roll-up markers — filter out |
| Events without `segs` | Style/window markers — skip |

**Word timing for ASR tracks:** historically noted as aligned per-word for automatic captions more than for many manual tracks ([youtube-dlc#33](https://github.com/blackjack4494/youtube-dlc/issues/33)). Still treat `tOffsetMs` as best-effort YouTube ASR timing, not gold phoneme alignment.

**Caveat:** Timedtext URLs expire; `fmt=json3` is undocumented and may change ([#106](https://github.com/jdepoix/youtube-transcript-api/issues/106)). Prefer going through **yt-dlp** so extractors absorb breakage.

---

## 2. Established approaches to recover clean timed segments

### A. Prefer `json3` via yt-dlp (recommended)

yt-dlp subtitle options: `--write-subs` / `--write-auto-subs`, `--sub-langs`, `--sub-format`, `--skip-download` ([yt-dlp README — Subtitle Options](https://github.com/yt-dlp/yt-dlp#subtitle-options)).

```bash
yt-dlp --skip-download --write-auto-subs --sub-langs en \
  --sub-format json3 "https://www.youtube.com/watch?v=VIDEO_ID"
```

Or resolve URL from metadata without relying on file extension quirks:

```python
# Pseudocode: info["automatic_captions"]["en"] → entry with ext == "json3" → url
# then HTTP GET that URL (see youtube-transcript-api#106 / community snippets)
```

**Parse:** for each event with `segs`, emit words `(text, start_ms=tStartMs+tOffsetMs)`. Group into phrases (see §4).

**Note:** Older yt-dlp builds hit `_UnsafeExtensionError` writing `*.json3` ([yt-dlp#10360](https://github.com/yt-dlp/yt-dlp/issues/10360)); use a current yt-dlp, or fetch the timedtext URL from `--dump-json` / `extract_info` and parse in memory.

### B. Deduplicate rolling VTT (fallback)

Established heuristics (community + youtube-dl discussion):

1. Drop ultra-short cues (e.g. duration &lt; ~50–200 ms) — transition frames.
2. For multi-line cues, keep the **last** line (new content) or dedupe consecutive identical text ([youtube-dl#30833](https://github.com/ytdl-org/youtube-dl/issues/30833); [vtt-to-text](https://github.com/sabbaken/vtt-to-text)).
3. Prefer “stable” cues (~1–2 s) over every intermediate roll-up frame.
4. Optionally parse karaoke tags instead of stripping them — recover word onsets without json3.

This yields usable **line-ish** segments. Timing is still **display** timing unless karaoke/json3 offsets are used.

### C. Do not convert away word data

`--convert-subs srt` ([yt-dlp README](https://github.com/yt-dlp/yt-dlp#subtitle-options)) flattens to cue-level SRT and **drops** karaoke / word offsets. Fine for reading; bad for word-aligned shadowing.

---

## 3. Alternatives for true word-level timestamps

| Approach | How it works | Primary sources | Accuracy (typical) | Cost / CPU | Fit for this app |
|----------|--------------|-----------------|--------------------|------------|------------------|
| **YouTube `json3` word offsets** | ASR timedtext `tOffsetMs` | [timedtext via yt-dlp](https://github.com/yt-dlp/yt-dlp#subtitle-options), [#106](https://github.com/jdepoix/youtube-transcript-api/issues/106) | Good enough for UI seek/highlight; YouTube ASR quality | Near-zero CPU; no audio download | **Best default** |
| **YouTube VTT karaoke tags** | WebVTT cue timestamps + `<c>` | [WebVTT](https://www.w3.org/TR/webvtt1/#webvtt-cue-timestamp), [vtt-to-text example](https://github.com/sabbaken/vtt-to-text) | Same underlying ASR as json3 | Near-zero | Strong fallback if only VTT |
| **Stable-cue VTT dedupe (no words)** | Drop transitions; keep ~1–2 s cues | [#30833](https://github.com/ytdl-org/youtube-dl/issues/30833) | Phrase-level OK; no true word times | Near-zero | Fallback for phrases only |
| **OpenAI Whisper `word_timestamps`** | Cross-attention + DTW | [whisper/transcribe.py](https://github.com/openai/whisper/blob/main/whisper/transcribe.py) (`word_timestamps`) | Better than naive segment times; still experimental; heavy on CPU | Needs audio; slow on weak CPU | Only if no captions / poor ASR |
| **WhisperX** | Whisper + wav2vec2 forced alignment | [WhisperX README](https://github.com/m-bain/whisperX); [paper](https://arxiv.org/abs/2303.00747) | Strong word times; designed for subtitle sync | GPU preferred; CPU `int8` possible but slow; models + audio | Optional later pipeline |
| **Montreal Forced Aligner** | Align *known* transcript to audio → TextGrid/json | [MFA `mfa align`](https://montreal-forced-aligner.readthedocs.io/en/stable/user_guide/workflows/alignment.html) | Excellent if transcript is correct | Needs audio + dictionary/models; batch-oriented; not light for on-demand | Research / offline polish; poor interactive default |

**Tradeoff summary for a weak CPU server, zero paid API:**

- **Shadowing phrases now:** YouTube captions (json3 → words → phrases) win on latency and ops cost.
- **Word highlight later:** Prefer storing json3-derived word arrays alongside sentences; don’t re-run ASR.
- **Whisper / WhisperX / MFA:** reserve for videos with **no** EN captions, or when YouTube ASR is clearly wrong — budget for audio download, disk, and minutes of CPU (or require GPU).

---

## 4. Recommendation for this app

### (a) Phrase / sentence units with accurate start/end

**Pipeline (next ticket):**

```
yt-dlp list tracks
  → prefer manual en*, else a.en / auto en
  → download json3 (else vtt)
  → parse_words(json3|vtt_karaoke)
  → group_words_to_sentences(words, max_gap_ms, sentence punctuation)
  → Sentence{startMs, endMs, en} (+ optional words[])
  → cache by video_id
```

**Grouping rules (concrete):**

- Word start = `tStartMs + (tOffsetMs or 0)`.
- Word end ≈ next word’s start within the same event, else `tStartMs + dDurationMs` for the last word (acknowledge display-duration caveat).
- New sentence when: previous text matches `[.!?…]`, **or** gap between consecutive word starts &gt; threshold (e.g. 600–1000 ms — tune on fixtures).
- Soft cap length by char count **only by splitting on word boundaries using real word times** — never proportional time guess over duplicated merged text.

**Fallback if json3 fails:** stable-cue VTT path (skip &lt;200 ms cues; last line of multi-line; drop consecutive duplicate text) — same merge-on-punctuation/gap as today, but on **deduped** cues only.

### (b) Optional later word-level highlighting

- Persist `words: [{text, startMs, endMs}]` from the same parse.
- FE: highlight active word from player `currentTime` vs word intervals.
- No Whisper required while YouTube ASR words exist.

### What NOT to do

1. **Do not** concatenate every rolling VTT cue and then **hard-split** by max duration / max chars with proportional timestamps — that duplicates text and invents boundaries (failure mode already observed on `7DncQnIjZmA`).
2. **Do not** treat stripped cue text as independent sentences without dedupe.
3. **Do not** rely on `dDurationMs` alone as speech end for overlapping roll-up events.
4. **Do not** `--convert-subs srt` if you still need word timing.
5. **Do not** default to WhisperX/MFA on a weak CPU server for every video when timedtext already provides word offsets.

### Relation to current code

`apps/backend/.../subtitle_parse.py` today: `parse_vtt` strips tags; `merge_cues_to_sentences` + `split_long_sentences` assume clean cues. That works for the **non-rolling fixture** (`tests/fixtures/sample_en.vtt`) but breaks on real YouTube auto VTT. Next work should add `parse_json3` / karaoke-aware VTT and **replace** merge-all-rolling as the primary path.

---

## Concrete next implementation ticket

**Title:** EL-?: Parse YouTube `json3` (and karaoke VTT) into timed phrases + optional words  

**Done when:**

- [ ] yt-dlp download prefers `json3` for selected EN track; VTT karaoke fallback.
- [ ] Fixtures: rolling auto VTT + sample `json3` with `tOffsetMs`; tests assert no duplicated roll-up text; phrase `startMs` equals first word start.
- [ ] `split_long_sentences` either removed for auto path or only splits on real word boundaries.
- [ ] API can return optional `words[]` (nullable) without requiring FE to use it yet.
- [ ] Document: current yt-dlp required; json3 extension / URL-fetch workaround if needed.

**Out of scope for that ticket:** WhisperX/MFA, paid ASR APIs, VI machine translation.

---

## Source index

| Claim area | Source |
|------------|--------|
| WebVTT cue timestamps / karaoke | [W3C WebVTT](https://www.w3.org/TR/webvtt1/#webvtt-cue-timestamp) |
| yt-dlp subtitle flags | [yt-dlp README § Subtitle Options](https://github.com/yt-dlp/yt-dlp#subtitle-options) |
| YouTube formats `vtt/ttml/srv*/json3` | [yt-dlp#13353](https://github.com/yt-dlp/yt-dlp/issues/13353), [youtube-transcript-api#106](https://github.com/jdepoix/youtube-transcript-api/issues/106) |
| `json3` word = `tStartMs + tOffsetMs` | [#106](https://github.com/jdepoix/youtube-transcript-api/issues/106), [sample json3](https://github.com/thisis-romar/mcp-youtube-transcript-pro/blob/main/test-output.en.json3) |
| Rolling / duplicate auto VTT | [youtube-dl#30833](https://github.com/ytdl-org/youtube-dl/issues/30833), [vtt-to-text](https://github.com/sabbaken/vtt-to-text), [yt-dlp#1734](https://github.com/yt-dlp/yt-dlp/issues/1734) |
| json3 write safety | [yt-dlp#10360](https://github.com/yt-dlp/yt-dlp/issues/10360) |
| Whisper word timestamps | [openai/whisper `transcribe.py`](https://github.com/openai/whisper/blob/main/whisper/transcribe.py) |
| WhisperX alignment | [m-bain/whisperX](https://github.com/m-bain/whisperX), [arXiv:2303.00747](https://arxiv.org/abs/2303.00747) |
| MFA word/phone TextGrids | [MFA align docs](https://montreal-forced-aligner.readthedocs.io/en/stable/user_guide/workflows/alignment.html) |

*Note: Google does not publish a full public schema for timedtext `json3`; structure above is from timedtext responses and first-party tooling that consumes them (yt-dlp format list + community parsers). Prefer yt-dlp as the integration boundary.*
