from __future__ import annotations

import json
import re

from english_learning_api.shared.settings.ytdlp import SentenceLimits
from english_learning_api.domain.transcript import Cue, Sentence, TimedWord

_TS = re.compile(
    r"(?:(\d{2}):)?(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(?:(\d{2}):)?(\d{2}):(\d{2})[.,](\d{3})"
)
_TAG = re.compile(r"<[^>]+>")
_SENTENCE_END = re.compile(r"[.!?…][\"')\]]*$")


def _to_ms(hours: str | None, minutes: str, seconds: str, millis: str) -> int:
    h = int(hours or "0")
    return ((h * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int(millis)


def parse_vtt(content: str) -> list[Cue]:
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cues: list[Cue] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        match = _TS.search(line)
        if not match:
            i += 1
            continue
        start_ms = _to_ms(match.group(1), match.group(2), match.group(3), match.group(4))
        end_ms = _to_ms(match.group(5), match.group(6), match.group(7), match.group(8))
        i += 1
        text_parts: list[str] = []
        while i < len(lines) and lines[i].strip():
            if _TS.search(lines[i]):
                break
            cleaned = _TAG.sub("", lines[i]).strip()
            if cleaned and cleaned.upper() != "WEBVTT" and not cleaned.isdigit():
                text_parts.append(cleaned)
            i += 1
        text = " ".join(text_parts).strip()
        if text and end_ms > start_ms and start_ms >= 0:
            cues.append(Cue(start_ms=start_ms, end_ms=end_ms, text=text))
    cues.sort(key=lambda c: (c.start_ms, c.end_ms))
    return cues


def merge_cues_to_sentences(
    cues: list[Cue],
    *,
    max_gap_ms: int | None = None,
    limits: SentenceLimits | None = None,
) -> list[Sentence]:
    limits = limits or SentenceLimits()
    gap = max_gap_ms if max_gap_ms is not None else limits.max_gap_ms
    if not cues:
        return []

    ordered = sorted(
        (
            Cue(start_ms=max(0, c.start_ms), end_ms=c.end_ms, text=c.text)
            for c in cues
            if c.text.strip() and c.end_ms > max(0, c.start_ms)
        ),
        key=lambda c: (c.start_ms, c.end_ms),
    )
    if not ordered:
        return []

    sentences: list[Sentence] = []
    buf_text: list[str] = [ordered[0].text]
    start_ms = ordered[0].start_ms
    end_ms = ordered[0].end_ms

    for prev, cue in zip(ordered, ordered[1:]):
        ends_sentence = bool(_SENTENCE_END.search(prev.text.strip()))
        gap_ms = cue.start_ms - prev.end_ms
        if ends_sentence or gap_ms > gap:
            sentences.append(
                Sentence(
                    start_ms=start_ms,
                    end_ms=end_ms,
                    en=" ".join(buf_text).strip(),
                )
            )
            buf_text = [cue.text]
            start_ms = cue.start_ms
            end_ms = cue.end_ms
        else:
            buf_text.append(cue.text)
            end_ms = max(end_ms, cue.end_ms)

    sentences.append(
        Sentence(start_ms=start_ms, end_ms=end_ms, en=" ".join(buf_text).strip())
    )
    return normalize_sentence_intervals(sentences)


def align_vi_to_en(en_sentences: list[Sentence], vi_cues: list[Cue]) -> list[Sentence]:
    """Attach VI text from cues overlapping each EN sentence window."""
    if not vi_cues:
        return list(en_sentences)
    result: list[Sentence] = []
    for sentence in en_sentences:
        parts = [
            cue.text
            for cue in vi_cues
            if cue.end_ms > sentence.start_ms and cue.start_ms < sentence.end_ms
        ]
        vi = " ".join(parts).strip() or None
        result.append(
            Sentence(
                start_ms=sentence.start_ms,
                end_ms=sentence.end_ms,
                en=sentence.en,
                vi=vi,
            )
        )
    return result


def _pack_words(words: list[str], max_chars: int) -> list[str]:
    if not words:
        return []
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for word in words:
        extra = len(word) + (1 if current else 0)
        if current and length + extra > max_chars:
            chunks.append(" ".join(current))
            current = [word]
            length = len(word)
        else:
            current.append(word)
            length += extra
    if current:
        chunks.append(" ".join(current))
    return chunks


def _split_one(
    sentence: Sentence,
    *,
    max_duration_ms: int,
    max_chars: int,
) -> list[Sentence]:
    duration = sentence.end_ms - sentence.start_ms
    text = sentence.en.strip()
    if not text:
        return []

    needs_time_split = duration > max_duration_ms
    needs_char_split = len(text) > max_chars
    if not needs_time_split and not needs_char_split:
        return [sentence]

    words = text.split()
    if not words:
        return [sentence]

    by_chars = _pack_words(words, max_chars)
    n_from_time = max(1, (duration + max_duration_ms - 1) // max_duration_ms)
    n = max(len(by_chars), n_from_time if needs_time_split else 1)

    if n == 1:
        return [sentence]

    if len(by_chars) >= n:
        chunks = by_chars
    else:
        size = max(1, (len(words) + n - 1) // n)
        chunks = [
            " ".join(words[i : i + size])
            for i in range(0, len(words), size)
            if words[i : i + size]
        ]
        chunks = [
            piece
            for chunk in chunks
            for piece in (_pack_words(chunk.split(), max_chars) or [chunk])
        ]

    total_chars = sum(max(len(c), 1) for c in chunks)
    if duration < len(chunks):
        # Cannot give every chunk >= 1ms positive width if total duration < len(chunks);
        # keep at most `max(1, duration)` chunks by merging trailing chunks.
        cap = max(1, duration)
        if cap == 1:
            return [
                Sentence(
                    start_ms=sentence.start_ms,
                    end_ms=sentence.end_ms,
                    en=" ".join(chunks),
                    vi=None,
                )
            ]
        chunks = chunks[: cap - 1] + [" ".join(chunks[cap - 1 :])]
        total_chars = sum(max(len(c), 1) for c in chunks)

    parts: list[Sentence] = []
    cursor = sentence.start_ms
    for index, chunk in enumerate(chunks):
        remaining_slots = len(chunks) - 1 - index
        if index == len(chunks) - 1:
            end = sentence.end_ms
        else:
            share = max(len(chunk), 1) / total_chars
            span = max(1, int(duration * share))
            max_end = sentence.end_ms - remaining_slots
            end = min(max_end, cursor + span)
            if end - cursor > max_duration_ms:
                end = min(max_end, cursor + max_duration_ms)
        if end <= cursor:
            end = min(sentence.end_ms - remaining_slots, cursor + 1)
        parts.append(
            Sentence(
                start_ms=cursor,
                end_ms=end,
                en=chunk,
                vi=None,
            )
        )
        cursor = end
    if parts:
        parts[-1] = Sentence(
            start_ms=parts[-1].start_ms,
            end_ms=sentence.end_ms,
            en=parts[-1].en,
            vi=None,
        )
    return [p for p in parts if p.en and p.end_ms > p.start_ms]


def split_long_sentences(
    sentences: list[Sentence],
    *,
    max_duration_ms: int | None = None,
    max_chars: int | None = None,
    limits: SentenceLimits | None = None,
) -> list[Sentence]:
    """Split oversized sentences by duration and/or character budget."""
    limits = limits or SentenceLimits()
    duration_cap = (
        max_duration_ms if max_duration_ms is not None else limits.max_duration_ms
    )
    char_cap = max_chars if max_chars is not None else limits.max_chars
    if duration_cap <= 0 or char_cap <= 0:
        return list(sentences)
    result: list[Sentence] = []
    for sentence in sentences:
        result.extend(
            _split_one(
                sentence,
                max_duration_ms=duration_cap,
                max_chars=char_cap,
            )
        )
    return result


def normalize_sentence_intervals(sentences: list[Sentence]) -> list[Sentence]:
    """Enforce non-negative starts, positive widths, and non-overlapping order.

    Interval policy for shadowing captions and player sync
    (``ShadowingPage`` matches the first sentence where ``ms >= startMs && ms < endMs``):
    - Blank sentences and non-positive intervals (``end_ms <= 0`` or ``end_ms <= start_ms``
      after clamping ``start_ms >= 0``) are dropped.
    - Sentences are stably sorted by ``(start_ms, end_ms)``.
    - When consecutive sentences overlap (``prev.end_ms > curr.start_ms``), ``prev.end_ms``
      is clamped to ``curr.start_ms`` if ``curr.start_ms > prev.start_ms`` so intervals
      stay half-open and disjoint (``s[i].start_ms < s[i].end_ms <= s[i+1].start_ms``).
      If two sentences share the exact same ``start_ms``, the earlier retains at least 1 ms
      and the following sentence starts immediately after it so no text is dropped.
    """
    cleaned: list[Sentence] = []
    for sentence in sentences:
        text = sentence.en.strip()
        if not text:
            continue
        start_ms = max(0, sentence.start_ms)
        end_ms = sentence.end_ms
        if end_ms <= start_ms:
            continue
        cleaned.append(
            Sentence(
                start_ms=start_ms,
                end_ms=end_ms,
                en=text,
                vi=sentence.vi,
            )
        )

    cleaned.sort(key=lambda s: (s.start_ms, s.end_ms))
    normalized: list[Sentence] = []
    for curr in cleaned:
        if not normalized:
            normalized.append(curr)
            continue
        prev = normalized[-1]
        if curr.start_ms >= prev.end_ms:
            normalized.append(curr)
            continue
        if curr.start_ms > prev.start_ms:
            normalized[-1] = Sentence(
                start_ms=prev.start_ms,
                end_ms=curr.start_ms,
                en=prev.en,
                vi=prev.vi,
            )
            normalized.append(curr)
            continue
        # Equal start_ms: keep >= 1 ms on prev and advance curr start immediately after.
        prev_end = prev.start_ms + 1
        if prev.end_ms != prev_end:
            normalized[-1] = Sentence(
                start_ms=prev.start_ms,
                end_ms=prev_end,
                en=prev.en,
                vi=prev.vi,
            )
        next_start = prev_end
        next_end = max(curr.end_ms, next_start + 1)
        normalized.append(
            Sentence(
                start_ms=next_start,
                end_ms=next_end,
                en=curr.en,
                vi=curr.vi,
            )
        )
    return normalized


def parse_json3_words(content: str) -> list[TimedWord]:
    """Extract timed words from YouTube timedtext json3."""
    payload = json.loads(content)
    events = payload.get("events") or []
    words: list[TimedWord] = []

    for event in events:
        segs = event.get("segs") or []
        if not segs:
            continue
        t_start = max(0, int(event.get("tStartMs") or 0))
        duration = max(0, int(event.get("dDurationMs") or 0))
        event_end = t_start + duration if duration > 0 else t_start

        cleaned: list[tuple[str, int]] = []
        for seg in segs:
            raw = str(seg.get("utf8") or "")
            text = raw.strip()
            if not text or text == "\n":
                continue
            offset = int(seg.get("tOffsetMs") or 0)
            cleaned.append((text, max(0, t_start + offset)))

        for index, (text, start_ms) in enumerate(cleaned):
            if index + 1 < len(cleaned):
                end_ms = cleaned[index + 1][1]
            else:
                end_ms = max(event_end, start_ms + 1)
            if end_ms <= start_ms:
                end_ms = start_ms + 1
            words.append(TimedWord(text=text, start_ms=start_ms, end_ms=end_ms))

    deduped: list[TimedWord] = []
    seen: set[tuple[str, int]] = set()
    for word in words:
        key = (word.text.lower(), word.start_ms)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(word)
    deduped.sort(key=lambda w: (w.start_ms, w.end_ms))
    return deduped


def group_words_to_sentences(
    words: list[TimedWord],
    *,
    max_gap_ms: int | None = None,
    max_chars: int | None = None,
    max_duration_ms: int | None = None,
    limits: SentenceLimits | None = None,
) -> list[Sentence]:
    """Group timed words into phrases using punctuation and gaps (real word times)."""
    limits = limits or SentenceLimits()
    gap = max_gap_ms if max_gap_ms is not None else limits.max_gap_ms
    chars_cap = max_chars if max_chars is not None else limits.max_chars
    duration_cap = (
        max_duration_ms if max_duration_ms is not None else limits.max_duration_ms
    )
    if not words:
        return []

    ordered_words = sorted(words, key=lambda w: (max(0, w.start_ms), w.end_ms))
    sentences: list[Sentence] = []
    buf: list[TimedWord] = [ordered_words[0]]

    def flush(buffer: list[TimedWord]) -> None:
        if not buffer:
            return
        text = " ".join(w.text for w in buffer).strip()
        if not text:
            return
        start_ms = max(0, buffer[0].start_ms)
        end_ms = max(w.end_ms for w in buffer)
        if end_ms <= start_ms:
            end_ms = start_ms + 1
        sentences.append(
            Sentence(
                start_ms=start_ms,
                end_ms=end_ms,
                en=text,
            )
        )

    for prev, word in zip(ordered_words, ordered_words[1:]):
        gap_ms = word.start_ms - prev.end_ms
        ends = bool(_SENTENCE_END.search(prev.text))
        duration = word.end_ms - buf[0].start_ms
        chars = len(" ".join(w.text for w in buf)) + 1 + len(word.text)
        should_split = (
            ends
            or gap_ms > gap
            or chars > chars_cap
            or duration > duration_cap
        )
        if should_split:
            flush(buf)
            buf = [word]
        else:
            buf.append(word)

    flush(buf)
    return normalize_sentence_intervals(sentences)
