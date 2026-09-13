import { useEffect, useRef } from "react"

type VideoPaneProps = {
  videoId: string | null
  onReady?: (api: YouTubePlayerApi) => void
  onTime?: (currentTimeSec: number) => void
}

export type YouTubePlayerApi = {
  seekTo: (seconds: number, allowSeekAhead: boolean) => void
  getCurrentTime: () => number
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
          }
        },
      ) => unknown
    }
    onYouTubeIframeAPIReady?: () => void
  }
}

let apiLoader: Promise<void> | null = null

function loadYouTubeApi(): Promise<void> {
  if (window.YT?.Player) {
    return Promise.resolve()
  }
  if (apiLoader) {
    return apiLoader
  }
  apiLoader = new Promise((resolve) => {
    const previous = window.onYouTubeIframeAPIReady
    window.onYouTubeIframeAPIReady = () => {
      previous?.()
      resolve()
    }
    const script = document.createElement("script")
    script.src = "https://www.youtube.com/iframe_api"
    document.head.appendChild(script)
  })
  return apiLoader
}

export function VideoPane({ videoId, onReady, onTime }: VideoPaneProps) {
  const hostRef = useRef<HTMLDivElement>(null)
  const playerRef = useRef<YouTubePlayerApi | null>(null)
  const onReadyRef = useRef(onReady)
  const onTimeRef = useRef(onTime)
  onReadyRef.current = onReady
  onTimeRef.current = onTime

  useEffect(() => {
    if (!videoId || !hostRef.current) {
      return
    }

    let cancelled = false
    let pollId = 0

    void loadYouTubeApi().then(() => {
      if (cancelled || !hostRef.current || !window.YT?.Player) {
        return
      }
      hostRef.current.innerHTML = ""
      const mount = document.createElement("div")
      hostRef.current.appendChild(mount)
      new window.YT.Player(mount, {
        videoId,
        width: "100%",
        height: "100%",
        playerVars: {
          enablejsapi: 1,
          rel: 0,
          modestbranding: 1,
        },
        events: {
          onReady: (event) => {
            playerRef.current = event.target
            onReadyRef.current?.(event.target)
            pollId = window.setInterval(() => {
              const player = playerRef.current
              if (!player) {
                return
              }
              onTimeRef.current?.(player.getCurrentTime())
            }, 250)
          },
        },
      })
    })

    return () => {
      cancelled = true
      window.clearInterval(pollId)
      playerRef.current = null
    }
  }, [videoId])

  if (!videoId) {
    return (
      <div className="flex aspect-video w-full min-w-0 items-center justify-center rounded-lg border border-dashed border-border bg-muted text-sm text-muted-foreground">
        Paste a YouTube URL to load the video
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
