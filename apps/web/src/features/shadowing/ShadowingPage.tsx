import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react"
import { Button } from "@/components/ui/button"
import { parseYouTubeId } from "@/lib/youtube"
import { fetchTranscript, translateSentence } from "./api"
import { TranscriptPane } from "./TranscriptPane"
import { VideoPane, type YouTubePlayerApi } from "./VideoPane"
import type { Sentence } from "./types"

export function ShadowingPage() {
  const [urlInput, setUrlInput] = useState("")
  const [submittedUrl, setSubmittedUrl] = useState("")
  const [sentences, setSentences] = useState<Sentence[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [transcriptStatus, setTranscriptStatus] = useState<
    "idle" | "loading" | "ready" | "error"
  >("idle")
  const [transcriptError, setTranscriptError] = useState<string | null>(null)
  const [player, setPlayer] = useState<YouTubePlayerApi | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [translatingId, setTranslatingId] = useState<string | null>(null)
  const [translateErrors, setTranslateErrors] = useState<Record<string, string>>(
    {},
  )

  const videoId = useMemo(
    () => parseYouTubeId(submittedUrl),
    [submittedUrl],
  )
  const urlError =
    submittedUrl.trim().length > 0 && videoId === null
      ? "Could not parse a YouTube video id from that URL."
      : null

  useEffect(() => {
    if (!videoId) {
      setSentences([])
      setActiveId(null)
      setTranscriptStatus("idle")
      setTranscriptError(null)
      return
    }

    let cancelled = false
    setTranscriptStatus("loading")
    setTranscriptError(null)
    void fetchTranscript(videoId)
      .then((payload) => {
        if (cancelled) {
          return
        }
        setSentences(payload.sentences)
        setActiveId(payload.sentences[0]?.id ?? null)
        setTranscriptStatus("ready")
        setTranslateErrors({})
        setTranslatingId(null)
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }
        setSentences([])
        setActiveId(null)
        setTranscriptStatus("error")
        setTranscriptError(
          error instanceof Error ? error.message : "Failed to load transcript",
        )
      })

    return () => {
      cancelled = true
    }
  }, [videoId, reloadKey])

  const handleReady = useCallback((api: YouTubePlayerApi) => {
    setPlayer(api)
  }, [])

  const handleTime = useCallback(
    (currentTimeSec: number) => {
      if (sentences.length === 0) {
        return
      }
      const ms = currentTimeSec * 1000
      const current =
        sentences.find((s) => ms >= s.startMs && ms < s.endMs) ??
        sentences.find((s) => ms >= s.startMs) ??
        null
      if (current && current.id !== activeId) {
        setActiveId(current.id)
      }
    },
    [sentences, activeId],
  )

  function handleLoad(event: FormEvent) {
    event.preventDefault()
    const nextVideoId = parseYouTubeId(urlInput)
    if (nextVideoId !== videoId) {
      setPlayer(null)
    }
    setSubmittedUrl(urlInput)
    setReloadKey((count) => count + 1)
  }

  function handleSelectSentence(id: string) {
    setActiveId(id)
    const sentence = sentences.find((item) => item.id === id)
    if (sentence && player) {
      player.seekTo(sentence.startMs / 1000, true)
    }
  }

  async function handleTranslate(id: string) {
    if (!videoId) {
      return
    }
    const sentence = sentences.find((item) => item.id === id)
    if (!sentence || sentence.vi) {
      return
    }
    setTranslatingId(id)
    setTranslateErrors((prev) => {
      const next = { ...prev }
      delete next[id]
      return next
    })
    try {
      const { vi } = await translateSentence({
        text: sentence.en,
        videoId,
        sentenceId: id,
      })
      setSentences((prev) =>
        prev.map((item) => (item.id === id ? { ...item, vi } : item)),
      )
    } catch (error: unknown) {
      setTranslateErrors((prev) => ({
        ...prev,
        [id]:
          error instanceof Error ? error.message : "Translate failed",
      }))
    } finally {
      setTranslatingId(null)
    }
  }

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-4 px-4 py-4 sm:gap-6 sm:px-6 sm:py-6 md:px-8 md:py-8">
      <header className="space-y-1">
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          English Learning
        </p>
        <h1 className="text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
          Shadowing
        </h1>
        <p className="max-w-2xl text-sm text-muted-foreground">
          Paste a YouTube URL. Timed EN (+ VI if available) loads from the
          backend via yt-dlp.
        </p>
      </header>

      <form
        onSubmit={handleLoad}
        className="flex w-full min-w-0 flex-col gap-2 sm:flex-row sm:items-center"
      >
        <label className="sr-only" htmlFor="youtube-url">
          YouTube URL
        </label>
        <input
          id="youtube-url"
          value={urlInput}
          onChange={(event) => setUrlInput(event.target.value)}
          placeholder="https://www.youtube.com/watch?v=…"
          className="h-9 w-full min-w-0 flex-1 rounded-md border border-input bg-background px-3 text-sm text-foreground outline-none ring-ring placeholder:text-muted-foreground focus-visible:ring-2"
        />
        <Button type="submit" className="w-full shrink-0 sm:w-auto">
          Load video
        </Button>
      </form>
      {urlError ? (
        <p className="text-sm text-destructive" role="alert">
          {urlError}
        </p>
      ) : null}

      <div className="grid w-full min-w-0 grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)] lg:items-start lg:gap-6">
        <div className="min-w-0">
          <VideoPane
            videoId={videoId}
            onReady={handleReady}
            onTime={handleTime}
          />
        </div>
        <div className="min-w-0 lg:sticky lg:top-4 lg:max-h-[calc(100dvh-11rem)] lg:self-start">
          <TranscriptPane
            sentences={sentences}
            activeId={activeId}
            onSelect={handleSelectSentence}
            onTranslate={handleTranslate}
            translatingId={translatingId}
            translateErrors={translateErrors}
            status={transcriptStatus}
            errorMessage={transcriptError}
          />
        </div>
      </div>
    </div>
  )
}
