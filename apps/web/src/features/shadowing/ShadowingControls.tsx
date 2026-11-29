import {
  ChevronLeft,
  ChevronRight,
  Pause,
  Play,
  Repeat,
  RotateCcw,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { formatTimestampMs, normalizeCaptionText } from "./playbackSync"
import type { Sentence } from "./types"

type ShadowingControlsProps = {
  activeSentence: Sentence | null
  activeIndex: number
  totalSentences: number
  hasPlayer: boolean
  isPlaying: boolean
  isLooping: boolean
  isAutoPauseOn: boolean
  inGap: boolean
  playbackRate: number
  supportedRates: readonly number[]
  onPrevious: () => void
  onNext: () => void
  onReplay: () => void
  onTogglePlay: () => void
  onToggleLoop: () => void
  onToggleAutoPause: () => void
  onPlaybackRateChange: (rate: number) => void
}

export function ShadowingControls({
  activeSentence,
  activeIndex,
  totalSentences,
  hasPlayer,
  isPlaying,
  isLooping,
  isAutoPauseOn,
  inGap,
  playbackRate,
  supportedRates,
  onPrevious,
  onNext,
  onReplay,
  onTogglePlay,
  onToggleLoop,
  onToggleAutoPause,
  onPlaybackRateChange,
}: ShadowingControlsProps) {
  const hasSentences = totalSentences > 0 && activeSentence !== null
  const canMovePrev = hasSentences && activeIndex > 0
  const canMoveNext = hasSentences && activeIndex < totalSentences - 1
  const canReplayOrLoop = hasSentences && hasPlayer

  const sentenceRange = activeSentence
    ? `${formatTimestampMs(activeSentence.startMs)} – ${formatTimestampMs(activeSentence.endMs)}`
    : null
  const previewText = activeSentence
    ? normalizeCaptionText(activeSentence.en)
    : ""

  // One stable, dedicated live region for intentional status only. The
  // changing transcript preview and the playback transport controls stay
  // outside it so screen readers are not re-announced on every cue.
  const statusAnnouncement = !hasSentences
    ? "Load a video with captions to practice sentences."
    : `${isLooping ? "Looping on." : "Looping off."}${
        inGap ? " In caption gap." : ""
      }${isAutoPauseOn ? isLooping ? " Auto-pause waits while looping." : " Auto-pause on." : ""}`

  return (
    <section
      aria-label="Sentence playback controls"
      className="w-full min-w-0 rounded-xl border border-border bg-card p-3 sm:p-4"
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border pb-3">
        <div className="flex min-w-0 flex-col gap-1 text-xs text-muted-foreground">
          <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
            {hasSentences ? (
              <>
                <span className="font-medium text-foreground tabular-nums">
                  Sentence {activeIndex + 1} of {totalSentences}
                </span>
                {sentenceRange ? (
                  <span className="font-mono tabular-nums">{sentenceRange}</span>
                ) : null}
                {isLooping ? (
                  <span className="rounded-lg bg-active-tint px-1.5 py-0.5 text-[11px] font-medium text-active">
                    Looping
                  </span>
                ) : null}
                {inGap ? (
                  <span className="rounded-lg bg-muted px-1.5 py-0.5 text-[11px] font-medium text-foreground">
                    In caption gap
                  </span>
                ) : null}
              </>
            ) : (
              <span>Load a video with captions to practice sentences.</span>
            )}
          </div>

          <p
            data-testid="shadowing-status-live"
            role="status"
            aria-live="polite"
            className="sr-only"
          >
            {statusAnnouncement}
          </p>

          {activeSentence ? (
            <div className="flex min-w-0 items-start gap-2 rounded-lg border border-active/20 border-l-4 border-l-active bg-active-tint px-3 py-2 text-sm leading-snug text-foreground">
              <span className="mt-px shrink-0 font-mono text-[11px] font-semibold uppercase tracking-wide text-active">
                Active
              </span>
              <p className="min-w-0 line-clamp-2">
                {previewText || "(Instrumental / non-speech caption)"}
              </p>
            </div>
          ) : null}
        </div>

        {/* Speed and loop stay together beside the active line, compact on mobile. */}
        <div className="flex flex-wrap items-center gap-2">
          <label
            htmlFor="shadowing-speed"
            className="text-xs font-medium text-muted-foreground"
          >
            Speed
          </label>
          <select
            id="shadowing-speed"
            aria-label="Playback speed"
            value={String(playbackRate)}
            disabled={!hasPlayer}
            onChange={(event) => {
              const rate = Number(event.target.value)
              if (Number.isFinite(rate)) {
                onPlaybackRateChange(rate)
              }
            }}
            className="h-9 min-h-[44px] w-[76px] rounded-lg border border-input bg-background px-2 font-mono text-xs font-medium text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50 sm:min-h-[36px]"
          >
            {supportedRates.map((rate) => (
              <option key={rate} value={String(rate)}>
                {rate}x
              </option>
            ))}
          </select>

          <Button
            type="button"
            variant={isLooping ? "default" : "outline"}
            aria-pressed={isLooping}
            disabled={!canReplayOrLoop}
            onClick={onToggleLoop}
            aria-keyshortcuts="l"
            className="min-h-[44px] gap-1.5 px-2.5 text-xs sm:min-h-[36px]"
          >
            <Repeat className="size-4" aria-hidden="true" />
            <span>{isLooping ? "Stop loop" : "Loop"}</span>
          </Button>
          <Button
            type="button"
            variant={isAutoPauseOn ? "default" : "outline"}
            aria-pressed={isAutoPauseOn}
            disabled={!canReplayOrLoop}
            onClick={onToggleAutoPause}
            className="min-h-11 gap-1.5 px-2.5 text-xs"
          >
            <Pause className="size-4" aria-hidden="true" />
            <span>Auto-pause</span>
          </Button>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button
          type="button"
          variant="outline"
          disabled={!canMovePrev}
          onClick={onPrevious}
          aria-keyshortcuts="["
          className="min-h-[44px] sm:min-h-[36px]"
        >
          <ChevronLeft className="size-4" aria-hidden="true" />
          <span>Previous</span>
        </Button>

        <Button
          type="button"
          variant="default"
          disabled={!canReplayOrLoop}
          onClick={onReplay}
          aria-keyshortcuts="r"
          className="min-h-[44px] sm:min-h-[36px]"
        >
          <RotateCcw className="size-4" aria-hidden="true" />
          <span>Replay</span>
        </Button>

        <Button
          type="button"
          variant="outline"
          disabled={!hasPlayer}
          onClick={onTogglePlay}
          className="min-h-[44px] sm:min-h-[36px]"
        >
          {isPlaying ? (
            <>
              <Pause className="size-4" aria-hidden="true" />
              <span>Pause</span>
            </>
          ) : (
            <>
              <Play className="size-4" aria-hidden="true" />
              <span>Play</span>
            </>
          )}
        </Button>

        <Button
          type="button"
          variant="outline"
          disabled={!canMoveNext}
          onClick={onNext}
          aria-keyshortcuts="]"
          className="min-h-[44px] sm:min-h-[36px]"
        >
          <span>Next</span>
          <ChevronRight className="size-4" aria-hidden="true" />
        </Button>
      </div>
    </section>
  )
}
