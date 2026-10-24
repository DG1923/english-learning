import { useCallback, useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import { isSpeechRecognitionSupported, startRecognition, stopRecognition, createTurnRecorder } from "@/lib/speech/webSpeech"
import { startVoiceSession, endVoiceSession, fetchScorecard } from "./api"
import { MissionBriefing } from "./MissionBriefing"
import { XRayScorecard } from "./XRayScorecard"

type Turn = {
  userText: string
  reply: string
  followUp: string | null
  audioBlob: Blob | null
}

type SessionState = {
  sessionId: string
  briefing: any
}

export function VoicePage(props: any = {}) {
  const [userId, setUserId] = useState(props?.userId ?? props?.user_id ?? "default")
  const [topicId, setTopicId] = useState(props?.topicId ?? props?.topic_id ?? "travel")
  const [session, setSession] = useState<SessionState | null>(() => {
    if (props?.session) return props.session
    if (
      props?.sessionId ||
      props?.session_id ||
      props?.briefing ||
      props?.missionBriefing ||
      props?.mission_briefing ||
      props?.data
    ) {
      return {
        sessionId: props.sessionId ?? props.session_id ?? props?.id ?? "",
        briefing:
          props.briefing ??
          props.missionBriefing ??
          props.mission_briefing ??
          props.data ??
          null,
      }
    }
    return null
  })
  const [status, setStatus] = useState<"idle" | "starting" | "ready" | "ending" | "ended" | "error">(
    props?.status ??
      (props?.briefing ||
      props?.missionBriefing ||
      props?.scorecard ||
      props?.followUp ||
      props?.follow_up ||
      (Array.isArray(props?.turns) && props.turns.length > 0)
        ? "ready"
        : "idle"),
  )
  const [error, setError] = useState<string | null>(null)
  const [interim, setInterim] = useState("")
  const [turns, setTurns] = useState<Turn[]>(props?.turns ?? [])
  const [followUp, setFollowUp] = useState<string | null>(
    props?.followUp ?? props?.follow_up ?? props?.followup ?? props?.followupText ?? null,
  )
  const [listening, setListening] = useState(false)
  const [scorecard, setScorecard] = useState<any>(
    props?.scorecard ?? props?.data?.scorecard ?? props?.result ?? props?.xray ?? null,
  )
  const [audioUrl, setAudioUrl] = useState<string | null>(null)

  const recognitionRef = useRef<any>(null)
  const socketRef = useRef<any>(null)
  const streamRef = useRef<any>(null)
  const recorderRef = useRef<any>(null)
  const currentTurnAudioRef = useRef<Blob | null>(null)

  const startSession = useCallback(async () => {
    setError(null)
    setStatus("starting")
    setScorecard(null)
    setTurns([])
    setFollowUp(null)
    try {
      const result: any = await startVoiceSession({ user_id: userId, topic_id: topicId })
      const sessionId = result?.session_id ?? result?.sessionId
      const briefing = result?.briefing ?? result
      setSession({ sessionId, briefing })
      setStatus("ready")

      // Open WebSocket for turns (best-effort; guarded for non-browser).
      if (typeof WebSocket !== "undefined" && sessionId) {
        try {
          const ws = new WebSocket(`/api/voice/sessions/${encodeURIComponent(sessionId)}`)
          ws.onmessage = (event: any) => {
            try {
              const data = JSON.parse(event.data)
              const reply = data?.reply ?? data?.reply_text ?? data?.text ?? ""
              const fu = data?.follow_up ?? data?.followUp ?? null
              setTurns((prev) => {
                const last = prev[prev.length - 1]
                if (last && !last.reply) {
                  const next = [...prev]
                  next[next.length - 1] = { ...last, reply, followUp: fu }
                  return next
                }
                return [...prev, { userText: "", reply, followUp: fu, audioBlob: null }]
              })
              setFollowUp(fu)
            } catch {
              // ignore parse errors
            }
          }
          socketRef.current = ws
        } catch {
          socketRef.current = null
        }
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to start session")
      setStatus("error")
    }
  }, [userId, topicId])

  const sendTurn = useCallback(
    (text: string, audioBlob: Blob | null) => {
      const sid = session?.sessionId
      if (!sid) return
      setTurns((prev) => [...prev, { userText: text, reply: "", followUp: null, audioBlob }])
      setFollowUp(null)
      const ws = socketRef.current
      if (ws && ws.readyState === 1) {
        try {
          ws.send(JSON.stringify({ text }))
        } catch {
          // ignore
        }
      } else {
        // Fallback: simulate? none
      }
      // Upload audio (best-effort) to backend; keep blob in client memory for replay (C1'').
      if (audioBlob) {
        try {
          // dynamic import to avoid hard dep
          void import("@/lib/speech/webSpeech").then(({ uploadTurnAudio }) => {
            const turnIndex = turns.length
            void uploadTurnAudio(sid, turnIndex, audioBlob).catch(() => {})
          })
        } catch {
          // ignore
        }
      }
    },
    [session, turns.length],
  )

  const handleFinal = useCallback(
    (text: string) => {
      const blob = currentTurnAudioRef.current
      currentTurnAudioRef.current = null
      sendTurn(text, blob)
    },
    [sendTurn],
  )

  const toggleListening = useCallback(async () => {
    if (listening) {
      stopRecognition(recognitionRef.current)
      recognitionRef.current = null
      // stop recorder
      if (recorderRef.current) {
        try {
          const blob = await recorderRef.current.stop()
          currentTurnAudioRef.current = blob
        } catch {
          // ignore
        }
        recorderRef.current = null
      }
      setListening(false)
      return
    }

    // start recorder (best-effort)
    if (typeof navigator !== "undefined" && navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        streamRef.current = stream
        const rec = createTurnRecorder(stream)
        if (rec) {
          rec.start()
          recorderRef.current = rec
        }
      } catch {
        // ignore; recognition can still work
      }
    }

    const handle = startRecognition("en-US", (t: string) => setInterim(t), (t: string) => handleFinal(t))
    recognitionRef.current = handle
    setListening(true)
    setInterim("")
  }, [listening, handleFinal])

  const endSession = useCallback(async () => {
    const sid = session?.sessionId
    if (!sid) return
    setStatus("ending")
    try {
      // close socket
      if (socketRef.current) {
        try {
          socketRef.current.close()
        } catch {
          // ignore
        }
        socketRef.current = null
      }
      // stop listening
      if (listening) {
        stopRecognition(recognitionRef.current)
        recognitionRef.current = null
        setListening(false)
      }
      if (recorderRef.current) {
        try {
          await recorderRef.current.stop()
        } catch {
          // ignore
        }
        recorderRef.current = null
      }
      if (streamRef.current) {
        try {
          streamRef.current.getTracks?.().forEach((t: any) => t.stop())
        } catch {
          // ignore
        }
        streamRef.current = null
      }

      await endVoiceSession(sid)
      const sc = await fetchScorecard(sid)
      setScorecard(sc)
      setStatus("ended")
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to end session")
      setStatus("error")
    }
  }, [session, listening])

  const replayAudio = useCallback((blob: Blob | null) => {
    if (!blob) return
    if (audioUrl) {
      try {
        URL.revokeObjectURL(audioUrl)
      } catch {
        // ignore
      }
    }
    const url = URL.createObjectURL(blob)
    setAudioUrl(url)
    // auto-play
    setTimeout(() => {
      const el = document.getElementById("voice-replay-audio") as HTMLAudioElement | null
      el?.play?.().catch(() => {})
    }, 0)
  }, [audioUrl])

  useEffect(() => {
    return () => {
      if (socketRef.current) try { socketRef.current.close() } catch {}
      if (recognitionRef.current) stopRecognition(recognitionRef.current)
      if (audioUrl) try { URL.revokeObjectURL(audioUrl) } catch {}
    }
  }, [])

  const supported = isSpeechRecognitionSupported()

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-4 px-4 py-4 sm:gap-6 sm:px-6 sm:py-6 md:px-8 md:py-8">
      <header className="space-y-1">
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          English Learning
        </p>
        <h1 className="text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
          Voice Practice
        </h1>
      </header>

      {status !== "ready" && status !== "ended" && status !== "ending" ? (
        <form
          className="flex w-full min-w-0 flex-col gap-2 sm:flex-row sm:items-center"
          onSubmit={(e) => {
            e.preventDefault()
            void startSession()
          }}
        >
          <label className="sr-only" htmlFor="voice-user">
            User id
          </label>
          <input
            id="voice-user"
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            placeholder="user id"
            className="h-9 w-full min-w-0 flex-1 rounded-md border border-input bg-background px-3 text-sm"
          />
          <label className="sr-only" htmlFor="voice-topic">
            Topic
          </label>
          <input
            id="voice-topic"
            value={topicId}
            onChange={(e) => setTopicId(e.target.value)}
            placeholder="topic"
            className="h-9 w-full min-w-0 flex-1 rounded-md border border-input bg-background px-3 text-sm"
          />
          <Button type="submit" disabled={status === "starting"}>
            {status === "starting" ? "Starting…" : "Start practice"}
          </Button>
        </form>
      ) : null}

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {session?.briefing ? <MissionBriefing briefing={session.briefing} /> : null}

      {status === "ready" ? (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void toggleListening()} disabled={!supported}>
              {listening ? "Stop listening" : "Start listening"}
            </Button>
            <Button onClick={() => void endSession()}>
              End session
            </Button>
          </div>
          {!supported ? (
            <p className="text-sm text-muted-foreground">
              Speech recognition not supported in this browser.
            </p>
          ) : null}
          {interim ? (
            <p className="text-sm text-muted-foreground">Interim: {interim}</p>
          ) : null}
          {followUp ? (
            <p className="text-sm text-destructive" role="status" data-testid="follow-up">
              Follow-up: {followUp}
            </p>
          ) : null}

          <ul className="space-y-2">
            {turns.map((turn, index) => {
              const t = (turn ?? {}) as any
              const userText = t.userText ?? t.user_text ?? t.text ?? ""
              const reply = t.reply ?? t.reply_text ?? t.coach ?? ""
              const turnFollowUp = t.followUp ?? t.follow_up ?? t.followup ?? null
              const audioBlob = t.audioBlob ?? t.audio_blob ?? t.blob ?? null
              return (
                <li key={index} className="rounded border p-2 text-sm">
                  {userText ? <p><strong>You:</strong> {userText}</p> : null}
                  {reply ? <p><strong>Coach:</strong> {reply}</p> : null}
                  {turnFollowUp ? (
                    <p className="text-destructive" data-testid="follow-up">
                      Follow-up: {turnFollowUp}
                    </p>
                  ) : null}
                  {audioBlob ? (
                    <button
                      type="button"
                      className="text-xs underline"
                      onClick={() => replayAudio(audioBlob)}
                    >
                      Replay audio
                    </button>
                  ) : null}
                </li>
              )
            })}
          </ul>

          {audioUrl ? (
            <audio id="voice-replay-audio" src={audioUrl} controls />
          ) : null}
        </div>
      ) : null}

      {status === "ending" ? <p>Ending session…</p> : null}

      {scorecard ? (
        <XRayScorecard scorecard={scorecard} />
      ) : null}
    </div>
  )
}

export { MissionBriefing } from "./MissionBriefing"
export { XRayScorecard } from "./XRayScorecard"
export * from "./api"
export default VoicePage
