import { useEffect, useRef } from "react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import type { Sentence } from "./types"

type TranscriptPaneProps = {
  sentences: Sentence[]
  activeId: string | null
  onSelect: (id: string) => void
  onTranslate?: (id: string) => void
  translatingId?: string | null
  translateErrors?: Record<string, string>
  status?: "idle" | "loading" | "ready" | "error"
  errorMessage?: string | null
}

export function TranscriptPane({
  sentences,
  activeId,
  onSelect,
  onTranslate,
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
    // Keep active sentence at the top of the pane; user can still scroll freely.
    list.scrollTo({
      top: Math.max(0, item.offsetTop - list.offsetTop),
      behavior: "smooth",
    })
  }, [activeId, status])

  return (
    <div
      className={cn(
        "flex w-full min-w-0 flex-col overflow-hidden rounded-lg border border-border bg-card",
        // Bound height so the list scrolls instead of growing the page
        "h-[min(50dvh,24rem)] md:h-[min(55dvh,28rem)]",
        "lg:h-full lg:min-h-0 lg:max-h-[calc(100dvh-11rem)]",
      )}
    >
      <div className="shrink-0 border-b border-border px-4 py-3">
        <h2 className="text-sm font-medium text-foreground">Sentences</h2>
        <p className="text-xs text-muted-foreground">
          EN + VI with timestamps from YouTube; Dịch when VI is missing
        </p>
      </div>
      {status === "loading" ? (
        <p className="p-4 text-sm text-muted-foreground">Loading transcript…</p>
      ) : null}
      {status === "error" ? (
        <p className="p-4 text-sm text-destructive" role="alert">
          {errorMessage ?? "Could not load transcript."}
        </p>
      ) : null}
      {status === "idle" ? (
        <p className="p-4 text-sm text-muted-foreground">
          Load a video to fetch timed sentences.
        </p>
      ) : null}
      {status === "ready" ? (
        <ul
          ref={listRef}
          className="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain p-2"
        >
          {sentences.map((sentence) => {
            const active = sentence.id === activeId
            const translating = translatingId === sentence.id
            const translateError = translateErrors[sentence.id]
            return (
              <li
                key={sentence.id}
                ref={active ? activeItemRef : undefined}
              >
                <button
                  type="button"
                  onClick={() => onSelect(sentence.id)}
                  className={cn(
                    "w-full rounded-md px-3 py-2.5 text-left transition-colors",
                    active
                      ? "bg-secondary text-secondary-foreground ring-1 ring-border"
                      : "hover:bg-accent/80",
                  )}
                >
                  <div
                    className={cn(
                      "min-w-0",
                      active && "border-l-2 border-primary pl-2",
                    )}
                  >
                    <p className="text-sm font-medium leading-snug break-words text-foreground">
                      {sentence.en}
                    </p>
                    {sentence.vi ? (
                      <p className="mt-1 text-sm leading-snug break-words text-muted-foreground">
                        {sentence.vi}
                      </p>
                    ) : onTranslate ? (
                      <div className="mt-2 flex flex-wrap items-center gap-2">
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={translating}
                          onClick={(event) => {
                            event.stopPropagation()
                            onTranslate(sentence.id)
                          }}
                        >
                          {translating ? "Đang dịch…" : "Dịch"}
                        </Button>
                        {translateError ? (
                          <span
                            className="text-xs text-destructive"
                            role="alert"
                          >
                            {translateError}
                          </span>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                </button>
              </li>
            )
          })}
        </ul>
      ) : null}
    </div>
  )
}
