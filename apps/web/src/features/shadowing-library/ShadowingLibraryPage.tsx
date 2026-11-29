import { useEffect, useRef, useState, type FormEvent } from "react"
import { parseYouTubeId } from "@/lib/youtube"
import type { IdentitySession } from "@/features/identity/types"
import { shadowingHref } from "@/features/shadowing/shadowingDeepLink"
import { fetchSavedVideos, saveSavedVideo } from "./api"
import type { SavedVideoItem } from "./types"

type Status = "signed-out" | "loading" | "ready" | "error"

interface ShadowingLibraryPageProps {
  identityEnabled: boolean
  session: IdentitySession | null
}

const cellClass = "px-3 py-3 text-sm text-ink-secondary"

/** S09 — a real start/resume entry into the existing Studio. */
export function ShadowingLibraryPage({
  identityEnabled,
  session,
}: ShadowingLibraryPageProps) {
  const authenticated = identityEnabled && session?.authenticated === true
  const [urlInput, setUrlInput] = useState("")
  const [urlError, setUrlError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [status, setStatus] = useState<Status>(authenticated ? "loading" : "signed-out")
  const [videos, setVideos] = useState<SavedVideoItem[]>([])
  const urlInputRef = useRef<HTMLInputElement | null>(null)

  const showEmpty = authenticated && status === "ready" && videos.length === 0

  useEffect(() => {
    if (showEmpty) urlInputRef.current?.focus()
  }, [showEmpty])

  useEffect(() => {
    if (!authenticated) return
    let active = true
    setStatus("loading")
    fetchSavedVideos()
      .then((page) => {
        if (!active) return
        setVideos(page.items)
        setStatus("ready")
        setActionError(null)
      })
      .catch((error: unknown) => {
        if (!active) return
        setVideos([])
        setActionError(error instanceof Error ? error.message : "Could not load saved videos")
        setStatus("error")
      })
    return () => {
      active = false
    }
  }, [authenticated])

  async function handleStart(event: FormEvent) {
    event.preventDefault()
    setUrlError(null)
    setActionError(null)
    const videoId = parseYouTubeId(urlInput)
    if (!videoId) {
      setUrlError("Could not parse a YouTube video id from that URL.")
      return
    }
    if (authenticated) {
      try {
        await saveSavedVideo(videoId)
      } catch (error: unknown) {
        setActionError(error instanceof Error ? error.message : "Could not save video")
        return
      }
    }
    // Real navigation keeps the Studio's own history and deep-link behavior.
    window.location.assign(shadowingHref(videoId))
  }

  return (
    <main
      data-testid="page-shadowing-library"
      className="mx-auto w-full max-w-[1200px] px-3 py-10 sm:px-6"
    >
      <header className="space-y-2">
        <p className="text-xs font-medium uppercase tracking-wide text-ink-secondary">
          English Learning
        </p>
        <h1 className="font-reading text-3xl text-ink">Shadowing Library</h1>
        <p className="max-w-[70ch] font-reading text-[17px] leading-relaxed text-ink-secondary">
          Paste a YouTube video to start the Studio, or resume a saved video at
          the line you last practiced.
        </p>
      </header>

      <section
        data-testid="library-import"
        className="mt-8 rounded-xl border border-rule bg-card p-4 sm:p-6"
      >
        <h2 className="font-reading text-xl text-ink">Start from a YouTube URL</h2>
        <form onSubmit={handleStart} className="mt-4 flex flex-col gap-2 sm:flex-row sm:items-center">
          <label htmlFor="library-youtube-url" className="text-sm text-ink-secondary">
            YouTube URL
          </label>
          <input
            id="library-youtube-url"
            ref={urlInputRef}
            data-testid="library-url-input"
            value={urlInput}
            onChange={(event) => setUrlInput(event.target.value)}
            placeholder="https://www.youtube.com/watch?v=…"
            className="h-11 w-full min-w-0 shrink-0 rounded-lg border border-rule bg-card px-3 text-sm text-ink outline-none placeholder:text-ink-secondary focus-visible:ring-2 focus-visible:ring-active sm:w-auto sm:flex-1"
          />
          <button
            type="submit"
            data-testid="library-start"
            className="inline-flex min-h-11 items-center justify-center rounded-lg bg-ink px-4 text-sm font-medium text-card hover:bg-active"
          >
            Start shadowing
          </button>
        </form>
        {urlError ? (
          <p data-testid="library-url-error" role="alert" className="mt-2 text-sm text-danger">
            {urlError}
          </p>
        ) : null}
        {!authenticated ? (
          <p
            data-testid="library-signed-out"
            className="mt-4 max-w-[70ch] text-sm text-ink-secondary"
          >
            Sign in to save videos and track progress. Starting a video works
            without signing in.
          </p>
        ) : null}
        {actionError ? (
          <p data-testid="library-error" role="alert" className="mt-4 text-sm text-danger">
            {actionError}
          </p>
        ) : null}
      </section>

      <section className="mt-10" aria-labelledby="library-saved-heading">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="library-saved-heading" className="font-reading text-xl text-ink">
            Saved videos
          </h2>
          <p className="text-xs text-ink-secondary">
            Level and duration are not provided by the transcript API.
          </p>
        </div>

        {status === "loading" ? (
          <p data-testid="library-loading" className="mt-4 text-sm text-ink-secondary">
            Loading saved videos…
          </p>
        ) : null}

        {showEmpty ? (
          <div
            data-testid="library-empty"
            className="mt-4 rounded-xl border border-rule bg-card p-6 text-sm text-ink-secondary"
          >
            No saved videos yet
          </div>
        ) : null}

        {!authenticated ? (
          <p className="mt-4 text-sm text-ink-secondary">
            Your saved videos appear here after you sign in.
          </p>
        ) : null}

        {videos.length > 0 ? (
          <>
            <div className="mt-4 hidden grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.6fr)] gap-3 border-b border-rule px-3 pb-2 text-xs uppercase tracking-wide text-ink-secondary md:grid">
              <span>Video</span>
              <span>Level</span>
              <span>Duration</span>
              <span>Progress</span>
            </div>
            <ul data-testid="library-list" className="mt-2 space-y-2">
              {videos.map((video) => (
                <li
                  key={video.video_id}
                  data-testid="saved-video-row"
                  data-video-id={video.video_id}
                  className="rounded-xl border border-rule bg-card px-3 py-3 md:grid md:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.6fr)] md:items-center md:gap-3 md:py-2"
                >
                  <span className="text-sm text-ink">
                    <span className="mr-2 text-xs uppercase tracking-wide text-ink-secondary md:hidden">
                      Video
                    </span>
                    <span className="font-mono text-sm">{video.video_id}</span>
                  </span>
                  <span className={cellClass}>
                    <span className="mr-2 text-xs uppercase tracking-wide text-ink-secondary md:hidden">
                      Level
                    </span>
                    —
                  </span>
                  <span className={cellClass}>
                    <span className="mr-2 text-xs uppercase tracking-wide text-ink-secondary md:hidden">
                      Duration
                    </span>
                    —
                  </span>
                  <span className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-sm text-ink-secondary">
                      {video.lines_practiced > 0
                        ? `${video.lines_practiced} ${video.lines_practiced === 1 ? "line" : "lines"} practiced`
                        : "not yet"}
                    </span>
                    <a
                      data-testid="library-resume"
                      href={shadowingHref(video.video_id, video.last_line_id)}
                      className="inline-flex min-h-11 items-center rounded-lg border border-rule px-3 text-sm text-active hover:bg-active-tint"
                    >
                      {video.last_line_id ? "Resume" : "Start"}
                    </a>
                  </span>
                </li>
              ))}
            </ul>
          </>
        ) : null}
      </section>
    </main>
  )
}
