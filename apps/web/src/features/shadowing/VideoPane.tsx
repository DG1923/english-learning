import { useEffect, useRef, useState } from "react"

export type YouTubePlayerApi = {
  seekTo: (seconds: number, allowSeekAhead: boolean) => void
  getCurrentTime: () => number
  playVideo?: () => void
  pauseVideo?: () => void
  getPlayerState?: () => number
  setPlaybackRate?: (suggestedRate: number) => void
  getPlaybackRate?: () => number
  getAvailablePlaybackRates?: () => number[]
  destroy?: () => void
}

type VideoPaneProps = {
  videoId: string | null
  unavailableMessage?: string | null
  onReady?: (api: YouTubePlayerApi) => void
  onTime?: (currentTimeSec: number) => void
  onStateChange?: (state: number, currentTimeSec: number) => void
  onPlaybackRateChange?: (rate: number) => void
  onError?: (errorCode: number, message: string) => void
}

declare global {
  interface Window {
    YT?: {
      Player: new (
        element: HTMLElement,
        options: {
          videoId: string
          width?: string | number
          height?: string | number
          playerVars?: Record<string, number | string>
          events?: {
            onReady?: (event: { target: YouTubePlayerApi }) => void
            onStateChange?: (event: {
              target: YouTubePlayerApi
              data: number
            }) => void
            onPlaybackRateChange?: (event: {
              target: YouTubePlayerApi
              data: number
            }) => void
            onError?: (event: {
              target: YouTubePlayerApi
              data: number
            }) => void
          }
        },
      ) => YouTubePlayerApi
    }
    onYouTubeIframeAPIReady?: () => void
  }
}

let apiLoader: Promise<void> | null = null

function formatYouTubePlayerError(code: number): string {
  switch (code) {
    case 2:
      return "The YouTube video ID or player request is invalid."
    case 5:
      return "The YouTube HTML5 player encountered a playback error."
    case 100:
      return "This YouTube video is unavailable, private, or removed."
    case 101:
    case 150:
      return "This YouTube video does not allow embedded playback."
    default:
      return `YouTube player failed to load (error ${code}).`
  }
}

function loadYouTubeApi(): Promise<void> {
  if (window.YT?.Player) {
    return Promise.resolve()
  }
  if (apiLoader) {
    return apiLoader
  }
  apiLoader = new Promise((resolve, reject) => {
    const previous = window.onYouTubeIframeAPIReady
    window.onYouTubeIframeAPIReady = () => {
      previous?.()
      resolve()
    }
    const script = document.createElement("script")
    script.src = "https://www.youtube.com/iframe_api"
    script.async = true
    script.onerror = () => {
      apiLoader = null
      reject(new Error("Could not load the YouTube IFrame player script."))
    }
    document.head.appendChild(script)
  })
  return apiLoader
}

export function VideoPane({
  videoId,
  unavailableMessage = null,
  onReady,
  onTime,
  onStateChange,
  onPlaybackRateChange,
  onError,
}: VideoPaneProps) {
  const hostRef = useRef<HTMLDivElement>(null)
  const playerRef = useRef<YouTubePlayerApi | null>(null)
  const [embedError, setEmbedError] = useState<string | null>(null)

  const onReadyRef = useRef(onReady)
  const onTimeRef = useRef(onTime)
  const onStateChangeRef = useRef(onStateChange)
  const onPlaybackRateChangeRef = useRef(onPlaybackRateChange)
  const onErrorRef = useRef(onError)

  useEffect(() => {
    onReadyRef.current = onReady
    onTimeRef.current = onTime
    onStateChangeRef.current = onStateChange
    onPlaybackRateChangeRef.current = onPlaybackRateChange
    onErrorRef.current = onError
  }, [onReady, onTime, onStateChange, onPlaybackRateChange, onError])

  useEffect(() => {
    const hostEl = hostRef.current
    if (!videoId || unavailableMessage || !hostEl) {
      return
    }

    let cancelled = false
    let pollId = 0
    let createdPlayer: YouTubePlayerApi | null = null

    const stopPolling = () => {
      if (pollId !== 0) {
        window.clearInterval(pollId)
        pollId = 0
      }
    }

    const startPolling = () => {
      stopPolling()
      pollId = window.setInterval(() => {
        if (cancelled) {
          stopPolling()
          return
        }
        const player = playerRef.current
        if (!player) {
          return
        }
        try {
          onTimeRef.current?.(player.getCurrentTime())
        } catch {
          // Ignore transient bridge errors if player is tearing down
        }
      }, 100)
    }

    void loadYouTubeApi()
      .then(() => {
        if (cancelled || !window.YT?.Player) {
          return
        }
        setEmbedError(null)
        hostEl.innerHTML = ""
        const mount = document.createElement("div")
        hostEl.appendChild(mount)
        createdPlayer = new window.YT.Player(mount, {
          videoId,
          width: "100%",
          height: "100%",
          playerVars: {
            enablejsapi: 1,
            rel: 0,
            modestbranding: 1,
            playsinline: 1,
          },
          events: {
            onReady: (event) => {
              if (cancelled) {
                try {
                  event.target.destroy?.()
                } catch {
                  // ignore
                }
                return
              }
              playerRef.current = event.target
              onReadyRef.current?.(event.target)
              startPolling()
            },
            onStateChange: (event) => {
              if (cancelled) {
                return
              }
              let currentSec = 0
              try {
                currentSec = event.target.getCurrentTime()
              } catch {
                // ignore
              }
              onStateChangeRef.current?.(event.data, currentSec)
            },
            onPlaybackRateChange: (event) => {
              if (cancelled) {
                return
              }
              onPlaybackRateChangeRef.current?.(event.data)
            },
            onError: (event) => {
              if (cancelled) {
                return
              }
              stopPolling()
              const message = formatYouTubePlayerError(event.data)
              setEmbedError(message)
              onErrorRef.current?.(event.data, message)
            },
          },
        })
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }
        const message =
          error instanceof Error
            ? error.message
            : "Could not load the YouTube player."
        setEmbedError(message)
        onErrorRef.current?.(0, message)
      })

    return () => {
      cancelled = true
      stopPolling()
      const toDestroy = playerRef.current ?? createdPlayer
      playerRef.current = null
      createdPlayer = null
      if (toDestroy) {
        try {
          toDestroy.pauseVideo?.()
        } catch {
          // ignore
        }
        try {
          toDestroy.destroy?.()
        } catch {
          // ignore
        }
      }
      hostEl.innerHTML = ""
    }
  }, [videoId, unavailableMessage])

  if (!videoId) {
    return (
      <div className="flex aspect-video w-full min-w-0 items-center justify-center rounded-lg border border-dashed border-border bg-muted px-4 text-center text-sm text-muted-foreground">
        Paste a YouTube URL to load the video
      </div>
    )
  }

  const activeError = unavailableMessage ?? embedError
  if (activeError) {
    return (
      <div
        role="alert"
        className="flex aspect-video w-full min-w-0 flex-col items-center justify-center gap-2 rounded-lg border border-border bg-muted px-6 text-center"
      >
        <p className="text-sm font-medium text-foreground">
          Video playback unavailable
        </p>
        <p className="max-w-md text-sm text-destructive">{activeError}</p>
      </div>
    )
  }

  return (
    <div className="relative aspect-video w-full min-w-0 overflow-hidden rounded-lg border border-border bg-card shadow-sm">
      <div
        ref={hostRef}
        className="absolute inset-0 h-full w-full [&>div]:h-full [&>iframe]:h-full [&>iframe]:w-full"
      />
    </div>
  )
}
