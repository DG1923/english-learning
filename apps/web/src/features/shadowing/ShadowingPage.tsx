import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react"
import { Button } from "@/components/ui/button"
import type { IdentitySession } from "@/features/identity/types"
import { recordLineProgress, saveSavedVideo } from "@/features/shadowing-library/api"
import { createStudioPersistence } from "@/features/shadowing-library/studioProgress"
import { isShadowingLibraryEnabled } from "@/lib/features"
import { parseYouTubeId } from "@/lib/youtube"
import { parseShadowingDeepLink } from "./shadowingDeepLink"
import {
  fetchTranscript,
  TranscriptApiError,
  translateSentence,
} from "./api"
import {
  evaluatePendingSeek,
  filterSupportedPlaybackRates,
  findSentenceIndexAtTime,
  isExternalSeekJump,
  isOutsideLoopWindow,
  normalizeCaptionText,
  resolveAdjacentIndex,
  resolveEndOfCueAction,
  SUPPORTED_PLAYBACK_RATES,
  YT_PLAYER_STATE,
  type PendingSeek,
} from "./playbackSync"
import { ShadowingControls } from "./ShadowingControls"
import { DictationPane } from "./DictationPane"
import { TranscriptPane } from "./TranscriptPane"
import { VideoPane, type YouTubePlayerApi } from "./VideoPane"
import type { Sentence } from "./types"

export interface ShadowingPageProps {
  identityEnabled: boolean
  session: IdentitySession | null
}

export function ShadowingPage({ identityEnabled, session }: ShadowingPageProps) {
  // A deep link from the Library is read once. Without query parameters both
  // `/` and `/shadowing` keep their original idle behavior.
  const initialLink = useMemo(
    () =>
      parseShadowingDeepLink(
        typeof window !== "undefined" ? window.location.search : undefined,
      ),
    [],
  )
  const initialVideoId = initialLink.videoId
  const resumeLineId = initialLink.lineId
  const authenticated = identityEnabled && session?.authenticated === true
  const libraryEnabled = isShadowingLibraryEnabled()

  const [urlInput, setUrlInput] = useState("")
  const [submittedUrl, setSubmittedUrl] = useState(
    initialVideoId ? `https://www.youtube.com/watch?v=${initialVideoId}` : "",
  )
  const [sentences, setSentences] = useState<Sentence[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [transcriptStatus, setTranscriptStatus] = useState<
    "idle" | "loading" | "ready" | "error"
  >("idle")
  const [transcriptError, setTranscriptError] = useState<string | null>(null)
  const [transcriptErrorCode, setTranscriptErrorCode] = useState<string | null>(
    null,
  )
  const [player, setPlayer] = useState<YouTubePlayerApi | null>(null)
  const [playerError, setPlayerError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [playerResetKey, setPlayerResetKey] = useState(0)
  const [translatingId, setTranslatingId] = useState<string | null>(null)
  const [translateErrors, setTranslateErrors] = useState<
    Record<string, string>
  >({})
  const [librarySaveError, setLibrarySaveError] = useState<string | null>(null)

  const [isPlaying, setIsPlaying] = useState(false)
  const [dictating, setDictating] = useState(false)
  const [openedDictation, setOpenedDictation] = useState(false)
  const [dictationPlaybackNotice, setDictationPlaybackNotice] = useState<string | null>(null)
  const [isLooping, setIsLooping] = useState(false)
  const [isAutoPauseOn, setIsAutoPauseOn] = useState(false)
  const [inGap, setInGap] = useState(false)
  const [playbackRate, setPlaybackRate] = useState<number>(1)
  const [supportedRates, setSupportedRates] = useState<number[]>([
    ...SUPPORTED_PLAYBACK_RATES,
  ])

  const sentencesRef = useRef<Sentence[]>(sentences)
  const activeIdRef = useRef<string | null>(activeId)
  const isLoopingRef = useRef<boolean>(isLooping)
  const autoPauseEnabledRef = useRef(false)
  const autoPauseCueRef = useRef<Sentence | null>(null)
  const autoPausedAtRef = useRef<number | null>(null)
  const inGapRef = useRef<boolean>(inGap)
  const playerRef = useRef<YouTubePlayerApi | null>(player)
  const videoIdRef = useRef<string | null>(null)
  const playbackRateRef = useRef<number>(playbackRate)
  const pendingSeekRef = useRef<PendingSeek | null>(null)
  const lastTimeMsRef = useRef<number | null>(null)
  const resumeAppliedRef = useRef(false)
  const dictatingRef = useRef(false)
  const dictationClipRef = useRef<{ endMs: number; previousMs: number } | null>(null)

  const videoId = useMemo(
    () => parseYouTubeId(submittedUrl),
    [submittedUrl],
  )
  const urlError =
    submittedUrl.trim().length > 0 && videoId === null
      ? "Could not parse a YouTube video id from that URL."
      : null

  // One save-then-progress queue per video load. A reload or an explicit Load
  // creates a fresh session token, so old in-flight clicks cannot masquerade
  // as the new page's intent.
  const persistence = useMemo(
    () =>
      createStudioPersistence({
        save: (id, signal) => saveSavedVideo(id, signal),
        record: (id, line, order, signal) =>
          recordLineProgress(id, line, order, signal),
      }),
    [videoId, reloadKey],
  )

  useEffect(() => {
    sentencesRef.current = sentences
    activeIdRef.current = activeId
    isLoopingRef.current = isLooping
    inGapRef.current = inGap
    playerRef.current = player
    videoIdRef.current = videoId
    playbackRateRef.current = playbackRate
  }, [sentences, activeId, isLooping, inGap, player, videoId, playbackRate])

  const resetPlaybackTracking = useCallback(() => {
    autoPauseCueRef.current = null
    autoPausedAtRef.current = null
    pendingSeekRef.current = null
    lastTimeMsRef.current = null
    setIsLooping(false)
    setIsPlaying(false)
    setInGap(false)
    setPlayerError(null)
  }, [])

  useEffect(() => {
    if (!videoId) {
      return
    }

    let cancelled = false
    void fetchTranscript(videoId)
      .then((payload) => {
        if (cancelled) {
          return
        }
        setSentences(payload.sentences)
        const resumeSentence = resumeLineId
          ? payload.sentences.find((item) => item.id === resumeLineId)
          : undefined
        setActiveId(resumeSentence?.id ?? payload.sentences[0]?.id ?? null)
        setInGap(false)
        setTranscriptStatus("ready")
        setTranscriptError(null)
        setTranscriptErrorCode(null)
        setTranslateErrors({})
        setTranslatingId(null)
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }
        setSentences([])
        setActiveId(null)
        setInGap(false)
        setIsLooping(false)
        setTranscriptStatus("error")
        setTranscriptError(
          error instanceof Error ? error.message : "Failed to load transcript",
        )
        setTranscriptErrorCode(
          error instanceof TranscriptApiError ? error.code : null,
        )
      })

    return () => {
      cancelled = true
    }
  }, [videoId, reloadKey, resumeLineId])

  // Resume seeks the player to the saved line but never autoplays audio.
  useEffect(() => {
    if (!player || !resumeLineId || resumeAppliedRef.current) return
    const sentence = sentences.find((item) => item.id === resumeLineId)
    if (!sentence) return
    resumeAppliedRef.current = true
    player.seekTo(sentence.startMs / 1000, true)
  }, [player, sentences, resumeLineId])

  // A signed-in learner's Studio activity is what the Library lists, but only
  // when the additive flag is on. URLs are normalized above; no audio,
  // transcript text or caller owner is sent. The save is shared with the click
  // path, so the earliest valid click waits for setup instead of hitting a 404.
  useEffect(() => {
    if (!libraryEnabled || !authenticated || !videoId) return
    let active = true
    persistence.ensureSetup(videoId).catch((error: unknown) => {
      if (active) {
        setLibrarySaveError(
          error instanceof Error ? error.message : "Could not save video",
        )
      }
    })
    return () => {
      active = false
    }
  }, [authenticated, libraryEnabled, videoId, persistence])

  const sentenceIndexMap = useMemo(() => {
    const map = new Map<string, number>()
    for (let i = 0; i < sentences.length; i += 1) {
      map.set(sentences[i].id, i)
    }
    return map
  }, [sentences])

  const activeIndex =
    activeId !== null ? (sentenceIndexMap.get(activeId) ?? -1) : -1
  const activeSentence =
    activeIndex >= 0 ? (sentences[activeIndex] ?? null) : null
  const dictationSentences = useMemo(
    () => sentences.filter((sentence) => /[\p{L}\p{N}]/u.test(normalizeCaptionText(sentence.en))),
    [sentences],
  )

  const seekAndPlaySentence = useCallback(
    (
      sentence: Sentence,
      options: { keepLoop?: boolean; play?: boolean; isLoopWrap?: boolean; startMs?: number } = {},
    ) => {
      const { keepLoop = false, play = true, isLoopWrap = false, startMs = sentence.startMs } = options
      autoPausedAtRef.current = null
      autoPauseCueRef.current = autoPauseEnabledRef.current && play && !dictatingRef.current ? sentence : null
      if (!keepLoop) {
        isLoopingRef.current = false
        setIsLooping(false)
      }
      activeIdRef.current = sentence.id
      setActiveId(sentence.id)
      inGapRef.current = false
      setInGap(false)

      pendingSeekRef.current = {
        targetMs: startMs,
        sentenceId: sentence.id,
        issuedAtMs: Date.now(),
        isLoopWrap,
      }
      lastTimeMsRef.current = startMs

      const activePlayer = playerRef.current
      if (activePlayer) {
        activePlayer.seekTo(startMs / 1000, true)
        if (play) {
          activePlayer.playVideo?.()
        }
      }
    },
    [],
  )

  const clearDictationPlayback = useCallback(() => {
    dictationClipRef.current = null
    pendingSeekRef.current = null
    playerRef.current?.pauseVideo?.()
    setIsPlaying(false)
  }, [])

  const selectDictationSentence = useCallback((sentence: Sentence, play: boolean) => {
    if (!dictatingRef.current) return
    setDictationPlaybackNotice(null)
    const activePlayer = playerRef.current
    if (!activePlayer || !play) {
      activeIdRef.current = sentence.id
      setActiveId(sentence.id)
      return
    }
    const list = sentencesRef.current
    const index = list.findIndex((item) => item.id === sentence.id)
    if (index < 0) return
    const previousEnd = list[index - 1]?.endMs ?? 0
    const nextStart = list[index + 1]?.startMs ?? sentence.endMs + 250
    const startMs = Math.min(sentence.startMs, Math.max(0, sentence.startMs - 150, previousEnd))
    dictationClipRef.current = {
      endMs: Math.max(sentence.endMs, Math.min(sentence.endMs + 250, nextStart)),
      previousMs: activePlayer.getCurrentTime() * 1000,
    }
    seekAndPlaySentence(sentence, { startMs })
  }, [seekAndPlaySentence])

  function changePracticeMode(next: boolean) {
    if (next === dictatingRef.current) return
    dictatingRef.current = next
    autoPauseCueRef.current = null
    autoPausedAtRef.current = null
    clearDictationPlayback()
    setDictationPlaybackNotice(null)
    isLoopingRef.current = false
    setIsLooping(false)
    setDictating(next)
    if (next) setOpenedDictation(true)
  }

  const handleReady = useCallback((api: YouTubePlayerApi) => {
    playerRef.current = api
    setPlayer(api)
    setPlayerError(null)
    const rates = filterSupportedPlaybackRates(
      api.getAvailablePlaybackRates?.(),
    )
    setSupportedRates(rates)
    if (api.setPlaybackRate) {
      api.setPlaybackRate(playbackRateRef.current)
    }
  }, [])

  const syncToTimeSec = useCallback(
    (currentTimeSec: number) => {
      const list = sentencesRef.current
      if (list.length === 0) {
        return
      }
      const timeMs = currentTimeSec * 1000
      const nowMs = Date.now()
      const playerState = playerRef.current?.getPlayerState?.()
      const isBufferingOrUnstarted =
        playerState === YT_PLAYER_STATE.BUFFERING ||
        playerState === YT_PLAYER_STATE.UNSTARTED
      const pending = pendingSeekRef.current

      // A YouTube seek can land after a very short cue. Stop after the
      // requested clock visibly changes or the old sample has aged out.
      const clip = dictationClipRef.current
      if (dictatingRef.current && clip && timeMs >= clip.endMs && !isBufferingOrUnstarted) {
        if (pending && Math.abs(timeMs - clip.previousMs) <= 150 && nowMs - pending.issuedAtMs < 400) return
        clearDictationPlayback()
        if (pending) setDictationPlaybackNotice("YouTube skipped past this short clip. Try Replay again or move to the next sentence.")
        return
      }

      if (pending) {
        const targetSentence = list.find((s) => s.id === pending.sentenceId)
        const outcome = evaluatePendingSeek(
          pending,
          timeMs,
          targetSentence,
          nowMs,
          isBufferingOrUnstarted,
        )
        if (outcome === "stale") {
          return
        }
        if (outcome === "keyframe_undershoot") {
          lastTimeMsRef.current = timeMs
          if (activeIdRef.current !== pending.sentenceId) {
            activeIdRef.current = pending.sentenceId
            setActiveId(pending.sentenceId)
          }
          if (inGapRef.current) {
            inGapRef.current = false
            setInGap(false)
          }
          return
        }
        pendingSeekRef.current = null
      }

      const previousTimeMs = lastTimeMsRef.current
      const externalJump = isExternalSeekJump(previousTimeMs, timeMs)
      lastTimeMsRef.current = timeMs

      if (dictatingRef.current) return

      const playbackActive = playerState === YT_PLAYER_STATE.PLAYING
      const pausedAt = autoPausedAtRef.current
      if (pausedAt !== null) {
        // Keep the just-finished cue selected while the pause holds, even if
        // the player sampled the start of its neighbor at the boundary.
        if (!playbackActive && Math.abs(timeMs - pausedAt) <= 150) return
        autoPausedAtRef.current = null
      }
      if (externalJump) autoPauseCueRef.current = null

      const currentActiveId = activeIdRef.current
      const loopedSentence = isLoopingRef.current
        ? list.find((s) => s.id === currentActiveId)
        : undefined

      if (loopedSentence && isLoopingRef.current) {
        if (isBufferingOrUnstarted) {
          return
        }
        if (isOutsideLoopWindow(timeMs, loopedSentence)) {
          // User scrubbed outside the looped sentence: cancel loop and resync.
          isLoopingRef.current = false
          autoPauseCueRef.current = null
          setIsLooping(false)
        } else if (timeMs >= loopedSentence.endMs) {
          seekAndPlaySentence(loopedSentence, {
            keepLoop: true,
            play: true,
            isLoopWrap: true,
          })
          return
        } else {
          // Stay locked on the looped sentence while inside its window.
          if (inGapRef.current) {
            inGapRef.current = false
            setInGap(false)
          }
          return
        }
      }

      if (resolveEndOfCueAction({
        sentence: autoPauseCueRef.current ?? undefined,
        timeMs,
        isLooping: false,
        autoPauseArmed: autoPauseCueRef.current !== null,
        seekPending: false,
        isPlaying: playbackActive,
        externallySeeked: externalJump,
      }) === "pause") {
        autoPauseCueRef.current = null
        autoPausedAtRef.current = timeMs
        playerRef.current?.pauseVideo?.()
        setIsPlaying(false)
        return
      }

      const match = findSentenceIndexAtTime(list, timeMs)
      if (!match) {
        return
      }

      if (match.inGap) {
        if (!inGapRef.current) {
          inGapRef.current = true
          setInGap(true)
        }
        // Only change selection during a gap if user jumped externally or nothing is selected yet.
        if (externalJump || activeIdRef.current === null) {
          const nextId = list[match.nearestIndex].id
          if (activeIdRef.current !== nextId) {
            activeIdRef.current = nextId
            setActiveId(nextId)
          }
        }
        return
      }

      if (inGapRef.current) {
        inGapRef.current = false
        setInGap(false)
      }
      if (match.activeIndex !== null) {
        const matchedSentence = list[match.activeIndex]
        const matchedId = matchedSentence.id
        if (autoPauseEnabledRef.current && playbackActive && !externalJump) {
          autoPauseCueRef.current = matchedSentence
        }
        if (activeIdRef.current !== matchedId) {
          activeIdRef.current = matchedId
          setActiveId(matchedId)
        }
      }
    },
    [clearDictationPlayback, seekAndPlaySentence],
  )

  const handleStateChange = useCallback(
    (state: number, currentTimeSec: number) => {
      if (state === YT_PLAYER_STATE.PLAYING) {
        setIsPlaying(true)
        syncToTimeSec(currentTimeSec)
        return
      }
      if (
        state === YT_PLAYER_STATE.PAUSED ||
        state === YT_PLAYER_STATE.CUED
      ) {
        setIsPlaying(false)
        syncToTimeSec(currentTimeSec)
        return
      }
      if (state === YT_PLAYER_STATE.ENDED) {
        dictationClipRef.current = null
        autoPauseCueRef.current = null
        autoPausedAtRef.current = null
        if (isLoopingRef.current && activeIdRef.current) {
          const sentence = sentencesRef.current.find(
            (item) => item.id === activeIdRef.current,
          )
          if (sentence) {
            seekAndPlaySentence(sentence, {
              keepLoop: true,
              play: true,
              isLoopWrap: true,
            })
            return
          }
        }
        setIsPlaying(false)
      }
    },
    [seekAndPlaySentence, syncToTimeSec],
  )

  const handlePlayerRateChange = useCallback((rate: number) => {
    setPlaybackRate(rate)
  }, [])

  const handlePlayerError = useCallback((_code: number, message: string) => {
    autoPauseCueRef.current = null
    autoPausedAtRef.current = null
    setPlayerError(message)
    setPlayer(null)
    playerRef.current = null
    isLoopingRef.current = false
    setIsLooping(false)
    setIsPlaying(false)
  }, [])

  function handleLoad(event: FormEvent) {
    event.preventDefault()
    if (dictatingRef.current) clearDictationPlayback()
    setDictationPlaybackNotice(null)
    const nextVideoId = parseYouTubeId(urlInput)
    const isSameVideo = nextVideoId !== null && nextVideoId === videoId
    const shouldRecreatePlayer = !isSameVideo || playerError !== null

    resetPlaybackTracking()
    setLibrarySaveError(null)
    if (shouldRecreatePlayer) {
      setPlayer(null)
      playerRef.current = null
      setSupportedRates([...SUPPORTED_PLAYBACK_RATES])
      if (isSameVideo) {
        setPlayerResetKey((count) => count + 1)
      }
    }
    setSentences([])
    setActiveId(null)
    setTranslateErrors({})
    setTranslatingId(null)
    setTranscriptError(null)
    setTranscriptErrorCode(null)
    setTranscriptStatus(nextVideoId ? "loading" : "idle")
    setSubmittedUrl(urlInput)
    setReloadKey((count) => count + 1)
  }

  const handleRetryTranscript = useCallback(() => {
    if (!videoIdRef.current) {
      return
    }
    setTranscriptError(null)
    setTranscriptErrorCode(null)
    setTranscriptStatus("loading")
    setReloadKey((count) => count + 1)
  }, [])

  const handleSelectSentence = useCallback(
    (id: string) => {
      const sentence = sentencesRef.current.find((item) => item.id === id)
      if (!sentence) {
        return
      }
      seekAndPlaySentence(sentence, { keepLoop: false, play: true })
      if (libraryEnabled && authenticated && videoIdRef.current) {
        // The queue captures this click's relative order now and flushes it
        // after the one-time save; playback never waits on persistence.
        void persistence.recordProgress(videoIdRef.current, id)
      }
    },
    [authenticated, libraryEnabled, persistence, seekAndPlaySentence],
  )

  const handlePrevious = useCallback(() => {
    const list = sentencesRef.current
    const currentIndex =
      activeIdRef.current !== null
        ? list.findIndex((item) => item.id === activeIdRef.current)
        : -1
    const targetIndex = resolveAdjacentIndex(currentIndex, list.length, -1)
    if (targetIndex === null) {
      return
    }
    seekAndPlaySentence(list[targetIndex], { keepLoop: false, play: true })
  }, [seekAndPlaySentence])

  const handleNext = useCallback(() => {
    const list = sentencesRef.current
    const currentIndex =
      activeIdRef.current !== null
        ? list.findIndex((item) => item.id === activeIdRef.current)
        : -1
    const targetIndex = resolveAdjacentIndex(currentIndex, list.length, 1)
    if (targetIndex === null) {
      return
    }
    seekAndPlaySentence(list[targetIndex], { keepLoop: false, play: true })
  }, [seekAndPlaySentence])

  const handleReplay = useCallback(() => {
    const list = sentencesRef.current
    const current = list.find((item) => item.id === activeIdRef.current)
    if (!current) {
      return
    }
    seekAndPlaySentence(current, {
      keepLoop: isLoopingRef.current,
      play: true,
    })
  }, [seekAndPlaySentence])

  const handleTogglePlay = useCallback(() => {
    const activePlayer = playerRef.current
    if (!activePlayer) {
      return
    }
    const state = activePlayer.getPlayerState?.()
    if (state === YT_PLAYER_STATE.PLAYING || isPlaying) {
      activePlayer.pauseVideo?.()
      setIsPlaying(false)
      return
    }
    activePlayer.playVideo?.()
    setIsPlaying(true)
  }, [isPlaying])

  const handleToggleLoop = useCallback(() => {
    if (isLoopingRef.current) {
      isLoopingRef.current = false
      setIsLooping(false)
      return
    }
    const current = sentencesRef.current.find(
      (item) => item.id === activeIdRef.current,
    )
    if (!current || !playerRef.current) {
      return
    }
    isLoopingRef.current = true
    setIsLooping(true)
    const timeMs = playerRef.current.getCurrentTime() * 1000
    const insideSentence = timeMs >= current.startMs && timeMs < current.endMs
    const state = playerRef.current.getPlayerState?.()
    if (!insideSentence || state !== YT_PLAYER_STATE.PLAYING) {
      seekAndPlaySentence(current, { keepLoop: true, play: true })
    }
  }, [seekAndPlaySentence])

  const handleToggleAutoPause = useCallback(() => {
    const enabled = !autoPauseEnabledRef.current
    autoPauseEnabledRef.current = enabled
    autoPauseCueRef.current = null
    setIsAutoPauseOn(enabled)
  }, [])

  const handlePlaybackRateChange = useCallback((rate: number) => {
    setPlaybackRate(rate)
    playerRef.current?.setPlaybackRate?.(rate)
  }, [])

  const handleTranslate = useCallback(async (id: string) => {
    const currentVideoId = videoIdRef.current
    if (!currentVideoId) {
      return
    }
    const sentence = sentencesRef.current.find((item) => item.id === id)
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
        videoId: currentVideoId,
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
      setTranslatingId((prev) => (prev === id ? null : prev))
    }
  }, [])

  useEffect(() => {
    if (dictating) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.altKey || event.ctrlKey || event.metaKey) {
        return
      }
      const target = event.target as HTMLElement | null
      const tag = target?.tagName
      if (
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        tag === "SELECT" ||
        target?.isContentEditable
      ) {
        return
      }
      if (event.key === "[") {
        event.preventDefault()
        handlePrevious()
      } else if (event.key === "]") {
        event.preventDefault()
        handleNext()
      } else if (event.key.toLowerCase() === "r") {
        event.preventDefault()
        handleReplay()
      } else if (event.key.toLowerCase() === "l") {
        event.preventDefault()
        handleToggleLoop()
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [dictating, handleNext, handlePrevious, handleReplay, handleToggleLoop])

  const unavailableMessage =
    transcriptErrorCode === "VIDEO_UNAVAILABLE" ? transcriptError : playerError

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[1200px] flex-col gap-4 px-4 py-4 sm:gap-6 sm:px-6 sm:py-6 md:px-8 md:py-8">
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
        {libraryEnabled ? (
          <a
            data-testid="shadowing-library-link"
            href="/shadowing/library"
            className="inline-flex min-h-11 items-center rounded-lg text-sm text-active underline decoration-rule underline-offset-4 hover:bg-active-tint"
          >
            Saved videos
          </a>
        ) : null}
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
          className="h-10 min-h-[44px] w-full min-w-0 flex-1 rounded-md border border-input bg-background px-3 text-sm text-foreground outline-none ring-ring placeholder:text-muted-foreground focus-visible:ring-2 sm:h-9 sm:min-h-[36px]"
        />
        <Button
          type="submit"
          className="min-h-[44px] w-full shrink-0 sm:min-h-[36px] sm:w-auto"
        >
          Load video
        </Button>
      </form>
      {urlError ? (
        <p className="text-sm text-destructive" role="alert">
          {urlError}
        </p>
      ) : null}
      {librarySaveError ? (
        <p
          data-testid="library-save-error"
          className="text-sm text-destructive"
          role="alert"
        >
          Progress saving is unavailable: {librarySaveError}
        </p>
      ) : null}

      {transcriptStatus === "ready" && (dictationSentences.length > 0 || dictating) ? (
        <div role="group" aria-label="Practice mode" className="flex w-fit gap-1 rounded-lg border border-rule bg-card p-1">
          <Button variant={!dictating ? "default" : "outline"} aria-pressed={!dictating} onClick={() => changePracticeMode(false)} className="min-h-11">Shadowing</Button>
          <Button variant={dictating ? "default" : "outline"} aria-pressed={dictating} onClick={() => changePracticeMode(true)} className="min-h-11">Dictation</Button>
        </div>
      ) : null}
      {/* Two-pane studio: the URL field and transcript stay real-data driven;
          no design-sample café video or transcript is bundled here. */}
      <div className={`grid w-full min-w-0 grid-cols-1 gap-4 lg:items-start lg:gap-6 ${dictating ? "lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]" : "lg:grid-cols-[minmax(0,45fr)_minmax(0,55fr)]"}`}>
        <div className={`flex min-w-0 flex-col gap-3 sm:gap-4 ${dictating ? "" : "lg:sticky lg:top-20"}`}>
          <VideoPane
            key={playerResetKey}
            videoId={videoId}
            unavailableMessage={
              transcriptErrorCode === "VIDEO_UNAVAILABLE"
                ? transcriptError
                : null
            }
            onReady={handleReady}
            onTime={syncToTimeSec}
            onStateChange={handleStateChange}
            onPlaybackRateChange={handlePlayerRateChange}
            onError={handlePlayerError}
          />
          {dictating ? (
            <fieldset className="flex flex-wrap items-center gap-2 rounded-xl border border-rule bg-card p-3">
              <legend className="px-1 text-sm font-medium">Playback speed</legend>
              {supportedRates.map((rate) => (
                <Button key={rate} variant={rate === playbackRate ? "default" : "outline"} aria-pressed={rate === playbackRate} disabled={!player} onClick={() => handlePlaybackRateChange(rate)} className="min-h-11">{rate}×</Button>
              ))}
            </fieldset>
          ) : <ShadowingControls
            activeSentence={activeSentence}
            activeIndex={activeIndex}
            totalSentences={sentences.length}
            hasPlayer={player !== null && unavailableMessage === null}
            isPlaying={isPlaying}
            isLooping={isLooping}
            isAutoPauseOn={isAutoPauseOn}
            inGap={inGap}
            playbackRate={playbackRate}
            supportedRates={supportedRates}
            onPrevious={handlePrevious}
            onNext={handleNext}
            onReplay={handleReplay}
            onTogglePlay={handleTogglePlay}
            onToggleLoop={handleToggleLoop}
            onToggleAutoPause={handleToggleAutoPause}
            onPlaybackRateChange={handlePlaybackRateChange}
          />}
          {dictating && dictationPlaybackNotice ? <p role="status" className="text-sm text-ink-secondary">{dictationPlaybackNotice}</p> : null}
        </div>
        {openedDictation && transcriptStatus === "ready" && dictationSentences.length > 0 ? (
          <DictationPane
            key={`${videoId}:${reloadKey}`}
            active={dictating}
            sentences={dictationSentences}
            initialIndex={Math.max(dictationSentences.findIndex((item) => item.id === activeId), 0)}
            canPlay={player !== null && unavailableMessage === null}
            onSelect={selectDictationSentence}
            onClearPlayback={clearDictationPlayback}
          />
        ) : null}
        {dictating && transcriptStatus === "ready" && dictationSentences.length === 0 ? (
          <p role="status" className="rounded-xl border border-rule bg-card p-5">No speech captions are available for dictation.</p>
        ) : null}
        {!dictating || transcriptStatus !== "ready" ? <div className="min-w-0 lg:h-[min(70dvh,42rem)] lg:self-start">
          <TranscriptPane
            sentences={sentences}
            activeId={activeId}
            onSelect={handleSelectSentence}
            onTranslate={handleTranslate}
            onRetry={handleRetryTranscript}
            translatingId={translatingId}
            translateErrors={translateErrors}
            status={transcriptStatus}
            errorMessage={transcriptError}
          />
        </div> : null}
      </div>
    </div>
  )
}
