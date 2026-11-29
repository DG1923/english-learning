import { describe, expect, it } from "vitest"
import {
  evaluatePendingSeek,
  filterSupportedPlaybackRates,
  findSentenceIndexAtTime,
  formatTimestampMs,
  isExternalSeekJump,
  isOutsideLoopWindow,
  normalizeCaptionText,
  resolveAdjacentIndex,
  resolveEndOfCueAction,
  type EndOfCueInput,
} from "./playbackSync"
import type { Sentence } from "./types"

const SAMPLE_SENTENCES: Sentence[] = [
  { id: "1", en: "First line.", vi: "Câu 1.", startMs: 1000, endMs: 4000 },
  { id: "2", en: "Second line.", vi: null, startMs: 4000, endMs: 7500 },
  { id: "3", en: "Third line.", vi: "Câu 3.", startMs: 10000, endMs: 13000 },
]

describe("playbackSync helpers", () => {
  it("normalizes zero-width characters and formats timestamps", () => {
    expect(normalizeCaptionText("\u200b \u200b Hello \uFEFF")).toBe("Hello")
    expect(normalizeCaptionText("\u200b \u200b")).toBe("")
    expect(formatTimestampMs(0)).toBe("0:00")
    expect(formatTimestampMs(65_000)).toBe("1:05")
    expect(formatTimestampMs(3_661_000)).toBe("1:01:01")
  })

  it("binary-searches active sentences and identifies gaps without jumping to sentence 1", () => {
    expect(findSentenceIndexAtTime([], 500)).toBeNull()
    expect(findSentenceIndexAtTime(SAMPLE_SENTENCES, 500)).toEqual({
      activeIndex: null,
      nearestIndex: 0,
      inGap: true,
    })
    expect(findSentenceIndexAtTime(SAMPLE_SENTENCES, 1000)).toEqual({
      activeIndex: 0,
      nearestIndex: 0,
      inGap: false,
    })
    expect(findSentenceIndexAtTime(SAMPLE_SENTENCES, 4000)).toEqual({
      activeIndex: 1,
      nearestIndex: 1,
      inGap: false,
    })
    // Gap between sentence 2 (ends 7500) and sentence 3 (starts 10000)
    expect(findSentenceIndexAtTime(SAMPLE_SENTENCES, 8500)).toEqual({
      activeIndex: null,
      nearestIndex: 1,
      inGap: true,
    })
    // After last sentence
    expect(findSentenceIndexAtTime(SAMPLE_SENTENCES, 15000)).toEqual({
      activeIndex: null,
      nearestIndex: 2,
      inGap: true,
    })
  })

  it("handles stale pre-seek time and keyframe undershoot on pending seeks", () => {
    const pending = {
      targetMs: 10000,
      sentenceId: "3",
      issuedAtMs: 1000,
      isLoopWrap: false,
    }
    // Stale time still reporting 45000ms shortly after seekTo
    expect(evaluatePendingSeek(pending, 45000, SAMPLE_SENTENCES[2], 1200)).toBe(
      "stale",
    )
    // Keyframe landed 200ms before targetMs
    expect(evaluatePendingSeek(pending, 9800, SAMPLE_SENTENCES[2], 1250)).toBe(
      "keyframe_undershoot",
    )
    // Landed inside target sentence
    expect(evaluatePendingSeek(pending, 10050, SAMPLE_SENTENCES[2], 1300)).toBe(
      "settled",
    )
    // Still buffering after timeout keeps seek pending
    expect(
      evaluatePendingSeek(pending, 45000, SAMPLE_SENTENCES[2], 6000, true),
    ).toBe("stale")
    // Timed out waiting for player to jump when not buffering
    expect(evaluatePendingSeek(pending, 45000, SAMPLE_SENTENCES[2], 6000)).toBe(
      "settled",
    )
  })

  it("detects external user seeks vs normal playback progression", () => {
    expect(isExternalSeekJump(null, 5000)).toBe(false)
    expect(isExternalSeekJump(5000, 5250)).toBe(false)
    expect(isExternalSeekJump(5000, 4800)).toBe(false)
    expect(isExternalSeekJump(5000, 2000)).toBe(true)
    expect(isExternalSeekJump(5000, 12000)).toBe(true)
    expect(isOutsideLoopWindow(8050, SAMPLE_SENTENCES[1])).toBe(false)
    expect(isOutsideLoopWindow(1500, SAMPLE_SENTENCES[1])).toBe(true)
    expect(isOutsideLoopWindow(10500, SAMPLE_SENTENCES[1])).toBe(true)
  })

  it("clamps adjacent sentence index at first and last edges", () => {
    expect(resolveAdjacentIndex(0, 3, -1)).toBeNull()
    expect(resolveAdjacentIndex(1, 3, -1)).toBe(0)
    expect(resolveAdjacentIndex(2, 3, 1)).toBeNull()
    expect(resolveAdjacentIndex(1, 3, 1)).toBe(2)
    expect(resolveAdjacentIndex(-1, 0, 1)).toBeNull()
  })

  it("filters supported playback rates cleanly", () => {
    expect(filterSupportedPlaybackRates(undefined)).toEqual([
      0.5, 0.75, 1, 1.25, 1.5, 2,
    ])
    expect(filterSupportedPlaybackRates([0.25, 0.5, 1, 1.5])).toEqual([
      0.5, 1, 1.5,
    ])
  })

  it("never offers 0.9x because the real YouTube player does not report it", () => {
    // The Stitch S03 sample draws .9x, but a reported rate is the only proof a
    // rate is real. 0.9 is not a documented YouTube IFrame rate and would be
    // rounded toward 1 by setPlaybackRate, so it stays out of the control.
    const rates = filterSupportedPlaybackRates([
      0.5, 0.75, 0.9, 1, 1.25, 1.5, 2,
    ])
    expect(rates).not.toContain(0.9)
    expect(rates).toEqual([0.5, 0.75, 1, 1.25, 1.5, 2])
  })
})

describe("resolveEndOfCueAction", () => {
  // Active cue 2 spans 4000–7500ms; the gap before cue 3 is 7500–10000ms.
  function at(overrides: Partial<EndOfCueInput> = {}): EndOfCueInput {
    return {
      sentence: SAMPLE_SENTENCES[1],
      timeMs: 7600,
      isLooping: false,
      autoPauseArmed: true,
      seekPending: false,
      isPlaying: true,
      externallySeeked: false,
      ...overrides,
    }
  }

  it("pauses on the first poll past cue end even though the time is in a caption gap", () => {
    expect(findSentenceIndexAtTime(SAMPLE_SENTENCES, 7600)).toEqual({
      activeIndex: null,
      nearestIndex: 1,
      inGap: true,
    })
    expect(resolveEndOfCueAction(at({ timeMs: 7499 }))).toBe("none")
    expect(resolveEndOfCueAction(at({ timeMs: 7500 }))).toBe("pause")
    expect(resolveEndOfCueAction(at())).toBe("pause")
  })

  it("gives Loop priority over auto-pause at the cue boundary", () => {
    expect(resolveEndOfCueAction(at({ isLooping: true }))).toBe("loop")
    expect(
      resolveEndOfCueAction(at({ isLooping: true, autoPauseArmed: false })),
    ).toBe("loop")
    expect(resolveEndOfCueAction(at({ isLooping: true, timeMs: 5000 }))).toBe(
      "none",
    )
    expect(resolveEndOfCueAction(at({ isLooping: true, seekPending: true }))).toBe(
      "none",
    )
  })

  it("does nothing after a seek, on an external scrub, when disabled, or with no active cue", () => {
    expect(resolveEndOfCueAction(at({ seekPending: true }))).toBe("none")
    expect(resolveEndOfCueAction(at({ externallySeeked: true }))).toBe("none")
    expect(resolveEndOfCueAction(at({ autoPauseArmed: false }))).toBe("none")
    expect(resolveEndOfCueAction(at({ isPlaying: false }))).toBe("none")
    expect(resolveEndOfCueAction(at({ sentence: undefined }))).toBe("none")
    // A seek back into the cue is not an end-of-cue crossing.
    expect(resolveEndOfCueAction(at({ timeMs: 4500 }))).toBe("none")
  })

  it("handles a crossing once until the caller re-arms", () => {
    expect(resolveEndOfCueAction(at())).toBe("pause")
    // The caller pauses and consumes the armed flag; later polls in the same
    // gap must not pause again or announce a second time.
    const consumed = at({ autoPauseArmed: false })
    expect(resolveEndOfCueAction(consumed)).toBe("none")
    expect(resolveEndOfCueAction(consumed)).toBe("none")
  })
})
