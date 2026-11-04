import { useCallback, useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import {
  createTurnRecorder,
  isSpeechRecognitionSupported,
  shouldDropFinalTranscript,
  startRecognition,
} from "@/lib/speech/webSpeech"
import { startVoiceSession, endVoiceSession, fetchScorecard, fetchLivekitToken } from "./api"
import { MissionBriefing } from "./MissionBriefing"
import { XRayScorecard } from "./XRayScorecard"

// LiveKit is the default transport; VITE_VOICE_TRANSPORT=ws keeps the legacy path.
const isLivekitTransport = () => (import.meta as any).env?.VITE_VOICE_TRANSPORT !== "ws"

// R1: drop final transcripts heard while the agent is speaking (+ grace after it stops).
const AGENT_SPEAK_GRACE_MS = 300
const STT_RESTART_MS = 100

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
  const [userId] = useState(props?.userId ?? props?.user_id ?? "default")
  const [topicId] = useState(props?.topicId ?? props?.topic_id ?? "travel")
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
  const [turns, setTurns] = useState<Turn[]>(props?.turns ?? [])
  const [followUp, setFollowUp] = useState<string | null>(
    props?.followUp ?? props?.follow_up ?? props?.followup ?? props?.followupText ?? null,
  )
  const [listening, setListening] = useState(false)
  const [startingRecording, setStartingRecording] = useState(false)
  const [scorecard, setScorecard] = useState<any>(
    props?.scorecard ?? props?.data?.scorecard ?? props?.result ?? props?.xray ?? null,
  )
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const [livekitStatus, setLivekitStatus] = useState<string | null>(null)
  const [micError, setMicError] = useState<string | null>(null)
  const [sttError, setSttError] = useState<string | null>(null)
  const [agentSpeaking, setAgentSpeaking] = useState(false)
  const [model, setModel] = useState("qwen2.5:0.5b")
  const [turnPending, setTurnPending] = useState(false)

  const socketRef = useRef<any>(null)
  const turnPendingRef = useRef(false)
  const modelRef = useRef(model)
  const roomRef = useRef<any>(null)
  const recognitionRef = useRef<any>(null)
  const recognitionEnabledRef = useRef(false)
  const recognitionRestartRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const startRecognitionRef = useRef<() => void>(() => {})
  const agentSpeakingRef = useRef(false)
  const agentSpeakingUntilRef = useRef<number>(0)
  const agentSpeechEndTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const streamRef = useRef<any>(null)
  const recorderRef = useRef<any>(null)

  const cancelRecognitionRestart = useCallback(() => {
    if (recognitionRestartRef.current !== null) {
      clearTimeout(recognitionRestartRef.current)
      recognitionRestartRef.current = null
    }
  }, [])

  const scheduleRecognitionRestart = useCallback((delay: number = STT_RESTART_MS) => {
    cancelRecognitionRestart()
    recognitionRestartRef.current = setTimeout(() => {
      recognitionRestartRef.current = null
      startRecognitionRef.current()
    }, delay)
  }, [cancelRecognitionRestart])

  const suspendRecognition = useCallback(() => {
    cancelRecognitionRestart()
    const recognition = recognitionRef.current
    recognitionRef.current = null
    recognition?.abort()
    setListening(false)
  }, [cancelRecognitionRestart])

  const markAgentSpeaking = useCallback((speaking: boolean) => {
    if (speaking) {
      if (agentSpeechEndTimerRef.current !== null) {
        clearTimeout(agentSpeechEndTimerRef.current)
        agentSpeechEndTimerRef.current = null
      }
      agentSpeakingRef.current = true
      agentSpeakingUntilRef.current = Infinity
      setAgentSpeaking(true)
      suspendRecognition()
      return
    }
    if (!agentSpeakingRef.current && agentSpeakingUntilRef.current === 0) return
    agentSpeakingRef.current = false
    agentSpeakingUntilRef.current = Date.now() + AGENT_SPEAK_GRACE_MS
    if (agentSpeechEndTimerRef.current !== null) return
    agentSpeechEndTimerRef.current = setTimeout(() => {
      agentSpeechEndTimerRef.current = null
      agentSpeakingUntilRef.current = 0
      setAgentSpeaking(false)
      turnPendingRef.current = false
      setTurnPending(false)
      if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
    }, AGENT_SPEAK_GRACE_MS)
  }, [scheduleRecognitionRestart, suspendRecognition])

  const handleLivekitFinal = useCallback((text: string) => {
    const transcript = text.trim()
    if (
      !transcript ||
      turnPendingRef.current ||
      shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
    ) return
    const room = roomRef.current
    if (!room?.localParticipant?.publishData) return

    turnPendingRef.current = true
    setTurnPending(true)
    setError(null)
    setTurns((prev) => [...prev, { userText: transcript, reply: "", followUp: null, audioBlob: null }])
    setFollowUp(null)
    suspendRecognition()

    const failed = () => {
      turnPendingRef.current = false
      setTurnPending(false)
      setError("Could not send voice turn")
      if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
    }
    try {
      // The LK agent consumes raw UTF-8 transcript text, not a JSON envelope.
      const payload = new TextEncoder().encode(transcript)
      void room.localParticipant.publishData(payload, { reliable: true }).catch(failed)
    } catch {
      failed()
    }
  }, [scheduleRecognitionRestart, suspendRecognition])

  const startLivekitRecognition = useCallback(() => {
    if (
      !recognitionEnabledRef.current ||
      recognitionRef.current ||
      !roomRef.current ||
      turnPendingRef.current ||
      shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
    ) return
    if (!isSpeechRecognitionSupported()) {
      setSttError("Speech recognition is not supported in this browser")
      return
    }

    setSttError(null)
    let handle: ReturnType<typeof startRecognition> = null
    handle = startRecognition("en-US", () => {}, handleLivekitFinal, {
      continuous: true,
      interimResults: true,
      shouldDropFinal: () =>
        turnPendingRef.current ||
        shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current),
      onError: (error) => {
        if (error !== "aborted" && error !== "no-speech") {
          recognitionEnabledRef.current = false
          setSttError(typeof error === "string" ? error : "Speech recognition failed")
        }
      },
      onEnd: () => {
        if (recognitionRef.current !== handle) return
        recognitionRef.current = null
        setListening(false)
        if (
          recognitionEnabledRef.current &&
          !turnPendingRef.current &&
          !shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
        ) scheduleRecognitionRestart()
      },
    })
    if (!handle) {
      setSttError("Speech recognition is not supported in this browser")
      return
    }
    recognitionRef.current = handle
    setListening(true)
  }, [handleLivekitFinal, scheduleRecognitionRestart])

  useEffect(() => {
    startRecognitionRef.current = startLivekitRecognition
  }, [startLivekitRecognition])

  const connectLivekit = useCallback(
    async (sessionId: string) => {
      setLivekitStatus("connecting")
      setMicError(null)
      setSttError(null)
      let room: any = null
      try {
        const { token, url } = await fetchLivekitToken(sessionId, userId)
        const { Room } = await import("livekit-client")
        room = new Room()
        room.on("trackSubscribed", (track: any) => {
          if (roomRef.current !== room || track.kind !== "audio") return
          try {
            const el = track.attach()
            el.autoplay = true
            // MediaElement "playing" also fires for a silent remote stream;
            // LiveKit active-speaker events are the actual speech signal.
            el.onended = () => markAgentSpeaking(false)
            el.onpause = () => markAgentSpeaking(false)
            el.onerror = () => markAgentSpeaking(false)
            document.getElementById("livekit-agent-audio")?.appendChild(el)
            void el.play().catch(() => setError("Could not play coach audio"))
          } catch (e) {
            console.warn("[livekit] attach failed", e)
          }
        })
        room.on("activeSpeakersChanged", (speakers: any[]) => {
          if (roomRef.current !== room) return
          const agentIsSpeaking = speakers.some((speaker) =>
            !speaker?.isLocal && speaker?.identity !== room.localParticipant.identity,
          )
          markAgentSpeaking(agentIsSpeaking)
        })
        room.on("disconnected", () => {
          if (roomRef.current !== room) return
          roomRef.current = null
          recognitionEnabledRef.current = false
          suspendRecognition()
          turnPendingRef.current = false
          setTurnPending(false)
          agentSpeakingRef.current = false
          agentSpeakingUntilRef.current = 0
          if (agentSpeechEndTimerRef.current !== null) {
            clearTimeout(agentSpeechEndTimerRef.current)
            agentSpeechEndTimerRef.current = null
          }
          setAgentSpeaking(false)
          setLivekitStatus("disconnected")
        })
        roomRef.current = room
        await room.connect(url, token)
        setLivekitStatus("connected")
        try {
          await room.localParticipant.setMicrophoneEnabled(true, {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          })
          setMicError(null)
          recognitionEnabledRef.current = true
          startRecognitionRef.current()
        } catch (e: unknown) {
          const msg = e instanceof Error ? e.message : "mic unavailable"
          console.warn("[livekit] setMicrophoneEnabled failed", msg)
          setMicError(msg)
        }
      } catch (e: unknown) {
        recognitionEnabledRef.current = false
        suspendRecognition()
        if (roomRef.current === room) roomRef.current = null
        try {
          await room?.disconnect()
        } catch {
          // ignore cleanup after a failed join
        }
        const msg = e instanceof Error ? e.message : "LiveKit join failed"
        console.warn("[livekit]", msg)
        setLivekitStatus(`error: ${msg}`)
      }
    },
    [userId, markAgentSpeaking, suspendRecognition],
  )

  const handleWsMessage = useCallback((event: any) => {
    try {
      const data = JSON.parse(event.data)
      if (data?.error) {
        turnPendingRef.current = false
        setTurnPending(false)
        setError(String(data.error))
        return
      }
      if (data?.reply == null && data?.reply_text == null) return
      turnPendingRef.current = false
      setTurnPending(false)
      const reply = data?.reply ?? data?.reply_text ?? ""
      const fu = data?.follow_up ?? data?.followUp ?? null
      setTurns((prev) => {
        const last = prev[prev.length - 1]
        if (last && !last.reply) {
          const next = [...prev]
          next[next.length - 1] = { ...last, userText: data.transcript ?? last.userText, reply, followUp: fu }
          return next
        }
        return [...prev, { userText: "", reply, followUp: fu, audioBlob: null }]
      })
      setFollowUp(fu)
      if (data.audio) {
        const audio = new Audio(`data:${data.audio_mime || "audio/mpeg"};base64,${data.audio}`)
        audio.onplaying = () => markAgentSpeaking(true)
        audio.onended = () => markAgentSpeaking(false)
        audio.onerror = () => markAgentSpeaking(false)
        void audio.play().catch(() => setError("Could not play coach audio"))
      }
    } catch {
      turnPendingRef.current = false
      setTurnPending(false)
      setError("Invalid response from voice server")
    }
  }, [markAgentSpeaking])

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

      if (isLivekitTransport()) {
        // Token mint and room join stay invisible; room name is the session id.
        // Agent audio arrives on a subscribed track; WS turns stay off.
        await connectLivekit(sessionId)
      }
      setStatus("ready")

    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to start session")
      setStatus("error")
    }
  }, [userId, topicId, connectLivekit])

  const sendViaWs = useCallback(
    (audio: string) => {
      const sid = session?.sessionId
      if (isLivekitTransport() && roomRef.current) {
        turnPendingRef.current = false
        setTurnPending(false)
        setError("Voice turns use the active LiveKit connection")
        return
      }
      if (!sid || typeof WebSocket === "undefined") {
        turnPendingRef.current = false
        setTurnPending(false)
        setError("Voice connection is unavailable")
        return
      }
      const ws = socketRef.current
      if (ws && ws.readyState === 1) {
        try {
          ws.send(JSON.stringify({ audio, model: modelRef.current }))
          return
        } catch {
          // fall through to re-open
        }
      }
      // Lazy legacy socket after a LiveKit join/disconnect failure.
      // Backend accepts only the active session.
      try {
        const sock = new WebSocket(`/api/voice/sessions/${encodeURIComponent(sid)}`)
        sock.onmessage = handleWsMessage
        sock.onopen = () => {
          try {
            sock.send(JSON.stringify({ audio, model: modelRef.current }))
          } catch {
            turnPendingRef.current = false
            setTurnPending(false)
            setError("Could not send voice turn")
          }
        }
        sock.onerror = () => {
          turnPendingRef.current = false
          setTurnPending(false)
          setError("Could not connect to voice server")
        }
        sock.onclose = () => {
          if (turnPendingRef.current) {
            turnPendingRef.current = false
            setTurnPending(false)
            setError("Voice connection closed before a reply")
          }
        }
        socketRef.current = sock
      } catch {
        turnPendingRef.current = false
        setTurnPending(false)
        setError("Could not connect to voice server")
      }
    },
    [session, handleWsMessage],
  )

  const toggleListening = useCallback(async () => {
    if (listening) {
      setListening(false)
      turnPendingRef.current = true
      setTurnPending(true)
      setError(null)
      try {
        const blob = await recorderRef.current.stop()
        recorderRef.current = null
        streamRef.current?.getTracks().forEach((track: MediaStreamTrack) => track.stop())
        streamRef.current = null
        const audio = await new Promise<string>((resolve, reject) => {
          const reader = new FileReader()
          reader.onload = () => resolve(String(reader.result).split(",")[1])
          reader.onerror = () => reject(reader.error)
          reader.readAsDataURL(blob)
        })
        setTurns((prev) => [...prev, { userText: "", reply: "", followUp: null, audioBlob: blob }])
        setFollowUp(null)
        sendViaWs(audio)
      } catch {
        turnPendingRef.current = false
        setTurnPending(false)
        setError("Could not record voice turn")
      }
      return
    }
    setStartingRecording(true)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      })
      streamRef.current = stream
      const recorder = createTurnRecorder(stream)
      if (!recorder) throw new Error("Audio recording is unavailable in this browser")
      recorder.start()
      recorderRef.current = recorder
      setSttError(null)
      setListening(true)
    } catch (e: unknown) {
      streamRef.current?.getTracks().forEach((track: MediaStreamTrack) => track.stop())
      streamRef.current = null
      setSttError(e instanceof Error ? e.message : "Microphone unavailable")
    } finally {
      setStartingRecording(false)
    }
  }, [listening, sendViaWs])

  const endSession = useCallback(async () => {
    const sid = session?.sessionId
    if (!sid) return
    setStatus("ending")
    recognitionEnabledRef.current = false
    suspendRecognition()
    cancelRecognitionRestart()
    if (agentSpeechEndTimerRef.current !== null) {
      clearTimeout(agentSpeechEndTimerRef.current)
      agentSpeechEndTimerRef.current = null
    }
    agentSpeakingRef.current = false
    agentSpeakingUntilRef.current = 0
    turnPendingRef.current = false
    setTurnPending(false)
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
      // leave LiveKit room
      if (roomRef.current) {
        try {
          await roomRef.current.disconnect()
        } catch {
          // ignore
        }
        roomRef.current = null
      }
      document.getElementById("livekit-agent-audio")?.replaceChildren()
      setLivekitStatus(null)
      setMicError(null)
      setSttError(null)
      setAgentSpeaking(false)
      setListening(false)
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
  }, [session, suspendRecognition, cancelRecognitionRestart])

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
      recognitionEnabledRef.current = false
      recognitionRef.current?.abort()
      recognitionRef.current = null
      if (recognitionRestartRef.current !== null) clearTimeout(recognitionRestartRef.current)
      if (agentSpeechEndTimerRef.current !== null) clearTimeout(agentSpeechEndTimerRef.current)
      if (socketRef.current) try { socketRef.current.close() } catch {}
      if (roomRef.current) try { void roomRef.current.disconnect() } catch {}
      streamRef.current?.getTracks().forEach((track: MediaStreamTrack) => track.stop())
      if (audioUrl) try { URL.revokeObjectURL(audioUrl) } catch {}
    }
  }, [])

  const livekitConnected = livekitStatus === "connected"
  const supported = livekitConnected
    ? isSpeechRecognitionSupported()
    : typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== "undefined"
  const turnBusy = turnPending || listening || startingRecording || agentSpeaking
  const modelName = model === "qwen2.5:0.5b" ? "Qwen 2.5 · 0.5B" : "LFM 2.5 · 350M"
  const voiceStatus = startingRecording
    ? "Waiting for microphone permission…"
    : agentSpeaking
      ? "Tutor is speaking · Microphone off"
      : turnPending
        ? "Coach is preparing a reply…"
        : listening
          ? "Listening · Microphone on"
          : "Your turn · Microphone off"

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6 md:px-8 md:py-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">English Learning</p>
          <h1 className="text-2xl font-semibold tracking-tight">Voice Practice</h1>
          <p className="text-sm text-muted-foreground">A focused conversation, one question at a time.</p>
        </div>
        {status === "ready" ? (
          <Button variant="outline" className="min-h-11" onClick={() => void endSession()} disabled={startingRecording}>End session</Button>
        ) : null}
      </header>

      <section aria-label="Lesson topic" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border bg-muted/60 px-5 py-4">
        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <h2 className="font-medium">{topicId === "travel" ? "Travel in London" : topicId}</h2>
          <p className="text-sm text-muted-foreground">Practice a short conversation about your trip.</p>
        </div>
        <span className="rounded-md border bg-background px-3 py-1 text-xs text-muted-foreground">Single-topic lesson</span>
      </section>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <label htmlFor="voice-model" className="text-sm font-medium">Coach model</label>
        <select
          id="voice-model"
          value={model}
          disabled={livekitConnected || turnBusy || status === "starting" || status === "ending"}
          onChange={(e) => { modelRef.current = e.target.value; setModel(e.target.value) }}
          aria-describedby="voice-model-help"
          className="min-h-11 w-full rounded-md border border-input bg-muted/60 px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring sm:w-auto"
        >
          <option value="qwen2.5:0.5b">Qwen 2.5 · 0.5B</option>
          <option value="hf.co/LiquidAI/LFM2.5-350M-GGUF:Q4_K_M">LFM 2.5 · 350M</option>
        </select>
        <p id="voice-model-help" className="text-xs text-muted-foreground">
          {livekitConnected
            ? "The LiveKit coach uses the server-selected model."
            : turnBusy
              ? "Finish this turn to change models."
              : `${modelName} selected · Applies to your next turn.`}
        </p>
      </div>

      {error ? <p className="rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive" role="alert">{error}</p> : null}

      <div className="grid min-w-0 grid-cols-1 items-start gap-6 md:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)]">
        <section aria-labelledby="conversation-heading" className="min-w-0 overflow-hidden rounded-lg border bg-card">
          <h2 id="conversation-heading" className="border-b px-5 py-4 font-semibold sm:px-6">Conversation</h2>
          <div className="min-h-56 p-5 sm:p-6">
            {turns.length === 0 ? (
              <div className="max-w-prose space-y-3 py-6">
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Let's begin</p>
                <p className="text-lg font-medium">What would you like to visit in London?</p>
                <p className="text-sm leading-relaxed text-muted-foreground">
                  {status === "ready"
                    ? "Record a short answer, then send it to your tutor. Your conversation will appear here."
                    : "Start a lesson to practice speaking. You can change your coach model between turns."}
                </p>
              </div>
            ) : (
              <ol className="space-y-7">
                {turns.map((turn, index) => {
                  const t = (turn ?? {}) as any
                  const userText = t.userText ?? t.user_text ?? t.text ?? ""
                  const reply = t.reply ?? t.reply_text ?? t.coach ?? ""
                  const turnFollowUp = t.followUp ?? t.follow_up ?? t.followup ?? null
                  const audioBlob = t.audioBlob ?? t.audio_blob ?? t.blob ?? null
                  return (
                    <li key={index} className="space-y-4">
                      {userText || audioBlob ? (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">You</p>
                          <p className="break-words text-base leading-relaxed">{userText || "Recording sent"}</p>
                          {audioBlob ? (
                            <button type="button" className="min-h-11 text-xs underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-ring" onClick={() => replayAudio(audioBlob)}>Replay audio</button>
                          ) : null}
                        </div>
                      ) : null}
                      {reply ? (
                        <div className="space-y-1 border-l-2 border-primary/20 pl-4">
                          <p className="text-xs font-medium text-muted-foreground">Tutor</p>
                          <p className="whitespace-pre-wrap break-words text-base leading-relaxed">{reply}</p>
                        </div>
                      ) : null}
                      {turnFollowUp ? (
                        <div className="rounded-md bg-muted p-4 text-sm leading-relaxed" data-testid="follow-up">
                          <p className="mb-1 text-xs font-medium text-muted-foreground">Follow-up</p>
                          <p>{turnFollowUp}</p>
                        </div>
                      ) : null}
                    </li>
                  )
                })}
              </ol>
            )}
            {audioUrl ? <audio id="voice-replay-audio" src={audioUrl} controls className="mt-4 w-full" /> : null}
          </div>

          <div className="space-y-4 border-t bg-muted/60 p-5 sm:p-6">
            {status === "ready" ? (
              <>
                <p className="text-sm font-medium" role="status" aria-live="polite">{voiceStatus}</p>
                {followUp ? <p className="text-base font-medium" data-testid="follow-up">{followUp}</p> : null}
                {livekitConnected ? (
                  <p className="text-xs leading-relaxed text-muted-foreground">Speak naturally. Your answer is sent automatically.</p>
                ) : (
                  <div className="flex flex-wrap items-center gap-3">
                    <Button className="min-h-11" onClick={() => void toggleListening()} disabled={!supported || turnPending || startingRecording || agentSpeaking}>
                      {startingRecording ? "Allow microphone…" : listening ? "Send recording" : "Start recording"}
                    </Button>
                    <p className="text-xs leading-relaxed text-muted-foreground">
                      {listening ? "Speak naturally. Send your recording when you finish." : "Record an answer and hear your tutor's reply."}
                    </p>
                  </div>
                )}
                {sttError ? <p className="text-sm text-destructive" data-testid="stt-error" role="alert">Voice input: {sttError}</p> : null}
                {!livekitConnected && !supported ? <p className="text-sm text-muted-foreground">Audio recording is not supported in this browser.</p> : null}
                {isLivekitTransport() && (livekitStatus || micError) ? (
                  <p className="text-sm text-muted-foreground" data-testid="livekit-status">
                    LiveKit: {livekitStatus ?? "connecting…"}{micError ? ` · mic: ${micError}` : ""}{agentSpeaking ? " · AI speaking" : ""}
                  </p>
                ) : null}
              </>
            ) : status === "ending" ? (
              <p role="status">Ending session…</p>
            ) : (
              <div className="flex flex-wrap items-center gap-3">
                <Button className="min-h-11" onClick={() => void startSession()} disabled={status === "starting"}>
                  {status === "starting" ? "Starting…" : "Start practice"}
                </Button>
                <p className="text-xs text-muted-foreground" role="status">
                  {status === "starting" ? "Preparing your lesson…" : status === "ended" ? "Session ended. Your conversation is still here." : "Starting practice asks for microphone access."}
                </p>
              </div>
            )}
            <div id="livekit-agent-audio" className="hidden" aria-hidden="true" />
          </div>
        </section>

        <aside className="min-w-0 rounded-lg border bg-card p-5 sm:p-6" aria-labelledby="lesson-notes-heading">
          <h2 id="lesson-notes-heading" className="border-b pb-4 font-semibold">Lesson notes</h2>
          <div className="space-y-5 pt-5 text-sm leading-relaxed">
            <div className="space-y-2">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Today's focus</p>
              <h3 className="font-medium">Talking about your trip</h3>
              <p className="text-muted-foreground">Describe a place, share what you did, and ask a question.</p>
            </div>
            {session?.briefing ? (
              <MissionBriefing briefing={session.briefing} className="space-y-3 rounded-md bg-muted p-4 [&_h2]:text-xs [&_h2]:font-medium [&_.mission-topic]:text-muted-foreground [&_ul]:space-y-2" />
            ) : (
              <div className="space-y-2 rounded-md bg-muted p-4">
                <p className="text-xs font-medium text-muted-foreground">Try this phrase</p>
                <p className="font-medium">“I'd like to visit…”</p>
                <p className="text-xs text-muted-foreground">Use it in your first answer.</p>
              </div>
            )}
            <p className="text-xs text-muted-foreground">One answer at a time. Your tutor will help you keep the conversation going.</p>
          </div>
        </aside>
      </div>

      {scorecard ? <XRayScorecard scorecard={scorecard} className="space-y-4 rounded-lg border p-5 [&_h2]:font-semibold [&_h3]:font-medium" /> : null}
    </main>
  )
}

export { MissionBriefing } from "./MissionBriefing"
export { XRayScorecard } from "./XRayScorecard"
export * from "./api"
export default VoicePage
