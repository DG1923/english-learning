import { memo, useEffect, useRef } from "react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { formatTimestampMs, normalizeCaptionText } from "./playbackSync"
import type { Sentence } from "./types"

type TranscriptPaneProps = {
  sentences: Sentence[]
  activeId: string | null
  onSelect: (id: string) => void
  onTranslate?: (id: string) => void
  onRetry?: () => void
  translatingId?: string | null
  translateErrors?: Record<string, string>
  status?: "idle" | "loading" | "ready" | "error"
  errorMessage?: string | null
}

type SentenceRowProps = {
  sentence: Sentence
  index: number
  active: boolean
  translating: boolean
  translateError?: string
  onSelect: (id: string) => void
  onTranslate?: (id: string) => void
  activeItemRef?: React.RefObject<HTMLLIElement | null>
}

const SentenceRow = memo(function SentenceRow({
  sentence,
  index,
  active,
  translating,
  translateError,
  onSelect,
  onTranslate,
  activeItemRef,
}: SentenceRowProps) {
  const cleanEn = normalizeCaptionText(sentence.en)
  const cleanVi = sentence.vi ? normalizeCaptionText(sentence.vi) : ""
  const startLabel = formatTimestampMs(sentence.startMs)

  return (
    <li
      ref={active ? activeItemRef : undefined}
      data-sentence-id={sentence.id}
      data-active-sentence={active ? "true" : undefined}
      aria-current={active ? "true" : undefined}
      className={cn(
        "rounded-md transition-colors",
        active
          ? "bg-active-tint ring-1 ring-active/30"
          : "hover:bg-accent/70",
      )}
    >
      <div
        className={cn(
          "flex flex-col gap-2 px-3 py-2.5",
          active && "border-l-4 border-active pl-2.5",
        )}
      >
        <button
          type="button"
          onClick={() => onSelect(sentence.id)}
          aria-pressed={active}
          className="w-full min-w-0 rounded-sm text-left outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <div className="mb-1 flex items-center justify-between gap-2 text-xs">
            <span className="flex items-center gap-2">
              <span className="font-medium tabular-nums text-muted-foreground">
                #{index + 1}
              </span>
              {active ? (
                <span className="font-mono text-[11px] font-semibold uppercase tracking-wide text-active">
                  Active
                </span>
              ) : null}
            </span>
            <span
              className={cn(
                "tabular-nums",
                active
                  ? "font-mono font-semibold text-active"
                  : "text-muted-foreground",
              )}
            >
              {startLabel}
            </span>
          </div>
          {cleanEn ? (
            <p className="text-sm font-medium leading-snug break-words text-foreground sm:text-base sm:leading-relaxed">
              {cleanEn}
            </p>
          ) : (
            <p className="text-sm italic leading-snug text-muted-foreground">
              (Instrumental / non-speech caption)
            </p>
          )}
          {cleanVi ? (
            <p className="mt-1 text-sm leading-snug break-words text-muted-foreground">
              {cleanVi}
            </p>
          ) : null}
        </button>

        {!cleanVi && onTranslate ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={translating || !cleanEn}
              onClick={() => onTranslate(sentence.id)}
            >
              {translating ? "Đang dịch…" : "Dịch"}
            </Button>
            {translateError ? (
              <span className="text-xs text-destructive" role="alert">
                {translateError}
              </span>
            ) : null}
          </div>
        ) : null}
      </div>
    </li>
  )
})

export const TranscriptPane = memo(function TranscriptPane({
  sentences,
  activeId,
  onSelect,
  onTranslate,
  onRetry,
  translatingId = null,
  translateErrors = {},
  status = "ready",
  errorMessage = null,
}: TranscriptPaneProps) {
  const listRef = useRef<HTMLUListElement | null>(null)
  const activeItemRef = useRef<HTMLLIElement | null>(null)

  useEffect(() => {
    if (!activeId || status !== "ready") {
      return
    }
    const list = listRef.current
    const item = activeItemRef.current
    if (!list || !item) {
      return
    }
    const targetTop = Math.max(0, item.offsetTop - list.offsetTop)
    const distance = Math.abs(list.scrollTop - targetTop)
    const prefersReducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches

    // Instant scroll for large jumps or reduced-motion; smooth only for nearby cues.
    list.scrollTo({
      top: targetTop,
      behavior: prefersReducedMotion || distance > 1200 ? "auto" : "smooth",
    })
  }, [activeId, status])

  return (
    <div
      className={cn(
        "flex w-full min-w-0 flex-col overflow-hidden rounded-lg border border-border bg-card",
        // Bound height so the list scrolls instead of growing the page
        "h-[min(55dvh,26rem)] md:h-[min(60dvh,30rem)]",
        "lg:h-full lg:min-h-0 lg:max-h-[calc(100dvh-11rem)]",
      )}
    >
      <div className="shrink-0 border-b border-border px-4 py-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-serif text-base font-medium text-foreground">
            Transcript &amp; shadowing
          </h2>
          {status === "ready" && sentences.length > 0 ? (
            <span className="text-xs tabular-nums text-muted-foreground">
              {sentences.length} lines
            </span>
          ) : null}
        </div>
        <p className="text-xs text-muted-foreground">
          EN + VI with timestamps from YouTube; Dịch when VI is missing
        </p>
      </div>
      {status === "loading" ? (
        <p className="p-4 text-sm text-muted-foreground" role="status">
          Loading transcript…
        </p>
      ) : null}
      {status === "error" ? (
        <div className="space-y-3 p-4" role="alert">
          <p className="text-sm text-destructive">
            {errorMessage ?? "Could not load transcript."}
          </p>
          {onRetry ? (
            <Button type="button" variant="outline" size="sm" onClick={onRetry}>
              Retry transcript
            </Button>
          ) : null}
        </div>
      ) : null}
      {status === "idle" ? (
        <p className="p-4 text-sm text-muted-foreground">
          Load a video to fetch timed sentences.
        </p>
      ) : null}
      {status === "ready" && sentences.length === 0 ? (
        <p className="p-4 text-sm text-muted-foreground" role="status">
          No timed sentences available for this video.
        </p>
      ) : null}
      {status === "ready" && sentences.length > 0 ? (
        <ul
          ref={listRef}
          aria-label="Timed transcript sentences"
          className="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain p-2"
        >
          {sentences.map((sentence, index) => (
            <SentenceRow
              key={sentence.id}
              sentence={sentence}
              index={index}
              active={sentence.id === activeId}
              translating={translatingId === sentence.id}
              translateError={translateErrors[sentence.id]}
              onSelect={onSelect}
              onTranslate={onTranslate}
              activeItemRef={activeItemRef}
            />
          ))}
        </ul>
      ) : null}
    </div>
  )
})
