import type { Sentence } from "./types"

export const YT_PLAYER_STATE = {
  UNSTARTED: -1,
  ENDED: 0,
  PLAYING: 1,
  PAUSED: 2,
  BUFFERING: 3,
  CUED: 5,
} as const

export const SUPPORTED_PLAYBACK_RATES = [0.5, 0.75, 1, 1.25, 1.5, 2] as const

export const SEEK_SETTLE_TIMEOUT_MS = 4000
export const SEEK_UNDERSHOOT_TOLERANCE_MS = 1500
export const EXTERNAL_SEEK_JUMP_THRESHOLD_MS = 1500
export const LOOP_END_OVERSHOOT_GRACE_MS = 2000

export type PendingSeek = {
  targetMs: number
  sentenceId: string
  issuedAtMs: number
  isLoopWrap: boolean
}

export type TimeSyncMatch = {
  activeIndex: number | null
  nearestIndex: number
  inGap: boolean
}

/**
 * Strip zero-width characters and outer whitespace for caption display checks
 * without mutating the source text used for translation requests.
 */
export function normalizeCaptionText(text: string): string {
  return text.replace(/[\u200B-\u200D\uFEFF]/g, "").trim()
}

/**
 * Format millisecond timestamp as M:SS or H:MM:SS.
 */
export function formatTimestampMs(ms: number): string {
  const totalSeconds = Math.max(0, Math.floor(ms / 1000))
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  const secStr = String(seconds).padStart(2, "0")
  if (hours > 0) {
    return `${hours}:${String(minutes).padStart(2, "0")}:${secStr}`
  }
  return `${minutes}:${secStr}`
}

/**
 * Binary-search monotonic sentences for the active interval [startMs, endMs).
 * When timeMs falls inside a gap (before first, between cues, or after last),
 * returns activeIndex = null and nearestIndex pointing to the surrounding cue.
 */
export function findSentenceIndexAtTime(
  sentences: readonly Sentence[],
  timeMs: number,
): TimeSyncMatch | null {
  if (sentences.length === 0) {
    return null
  }
  if (timeMs < sentences[0].startMs) {
    return { activeIndex: null, nearestIndex: 0, inGap: true }
  }

  let low = 0
  let high = sentences.length - 1
  let candidate = 0

  while (low <= high) {
    const mid = (low + high) >> 1
    if (sentences[mid].startMs <= timeMs) {
      candidate = mid
      low = mid + 1
    } else {
      high = mid - 1
    }
  }

  const sentence = sentences[candidate]
  if (timeMs >= sentence.startMs && timeMs < sentence.endMs) {
    return { activeIndex: candidate, nearestIndex: candidate, inGap: false }
  }

  return { activeIndex: null, nearestIndex: candidate, inGap: true }
}

/**
 * Evaluate whether a programmatic seekTo has settled, is still showing stale
 * pre-seek player time, or landed slightly early on a video keyframe.
 */
export function evaluatePendingSeek(
  pending: PendingSeek,
  timeMs: number,
  targetSentence: Sentence | undefined,
  nowMs: number,
  isBuffering = false,
): "stale" | "keyframe_undershoot" | "settled" {
  const age = nowMs - pending.issuedAtMs
  const targetEnd = targetSentence ? targetSentence.endMs : pending.targetMs + 1000

  const withinTargetWindow =
    timeMs >= pending.targetMs - SEEK_UNDERSHOOT_TOLERANCE_MS &&
    timeMs < Math.max(targetEnd, pending.targetMs + 1500)

  if (withinTargetWindow) {
    if (timeMs < pending.targetMs) {
      return "keyframe_undershoot"
    }
    return "settled"
  }

  if (isBuffering || age < SEEK_SETTLE_TIMEOUT_MS) {
    return "stale"
  }

  return "settled"
}

/**
 * Detect whether a jump in observed player time indicates a user-initiated
 * manual scrub rather than normal playback progression.
 */
export function isExternalSeekJump(
  previousTimeMs: number | null,
  currentTimeMs: number,
): boolean {
  if (previousTimeMs === null) {
    return false
  }
  const delta = currentTimeMs - previousTimeMs
  return delta < -SEEK_UNDERSHOOT_TOLERANCE_MS || delta > EXTERNAL_SEEK_JUMP_THRESHOLD_MS
}

/**
 * Determine if current playback time is outside the active loop window by enough
 * margin to represent an explicit user scrub rather than normal end-of-line overshoot.
 */
export function isOutsideLoopWindow(
  timeMs: number,
  sentence: Sentence,
): boolean {
  return (
    timeMs < sentence.startMs - SEEK_UNDERSHOOT_TOLERANCE_MS ||
    timeMs > sentence.endMs + LOOP_END_OVERSHOOT_GRACE_MS
  )
}

export type EndOfCueInput = {
  /** The active cue from selection state, not the time-based match. */
  sentence: Sentence | undefined
  /** Time observed on the shared player clock. */
  timeMs: number
  isLooping: boolean
  /** True only while an end-of-cue pause has not been handled yet. */
  autoPauseArmed: boolean
  /** A programmatic seek has not settled; its time is still stale. */
  seekPending: boolean
  isPlaying: boolean
  /** The observed jump was a user scrub, not playback crossing the cue. */
  externallySeeked: boolean
}

export type EndOfCueAction = "none" | "loop" | "pause"

/**
 * Pick the single action at the end of the active cue from the shared clock.
 *
 * Pure on purpose: it never starts a timer or touches the player. The caller
 * consumes `autoPauseArmed` after a pause and clears it on seek, route change,
 * player error and loop toggle. Loop owns the boundary while on, so auto-pause
 * is evaluated only after the loop branch. The threshold uses the active
 * sentence's endMs because that instant is a caption gap for a time-based
 * match (intervals are [startMs, endMs)).
 */
export function resolveEndOfCueAction(input: EndOfCueInput): EndOfCueAction {
  const {
    sentence,
    timeMs,
    isLooping,
    autoPauseArmed,
    seekPending,
    isPlaying,
    externallySeeked,
  } = input

  if (!sentence || seekPending || externallySeeked || !isPlaying) {
    return "none"
  }
  if (timeMs < sentence.endMs) {
    return "none"
  }
  if (isLooping) {
    return "loop"
  }
  if (!autoPauseArmed) {
    return "none"
  }
  return "pause"
}

export function resolveAdjacentIndex(
  currentIndex: number,
  total: number,
  direction: -1 | 1,
): number | null {
  if (total <= 0) {
    return null
  }
  const next = currentIndex + direction
  if (next < 0 || next >= total) {
    return null
  }
  return next
}

export function filterSupportedPlaybackRates(
  availableRates?: readonly number[],
): number[] {
  if (!availableRates || availableRates.length === 0) {
    return [...SUPPORTED_PLAYBACK_RATES]
  }
  const availableSet = new Set(availableRates)
  const filtered = SUPPORTED_PLAYBACK_RATES.filter((rate) =>
    availableSet.has(rate),
  )
  return filtered.length > 0 ? filtered : [...SUPPORTED_PLAYBACK_RATES]
}
