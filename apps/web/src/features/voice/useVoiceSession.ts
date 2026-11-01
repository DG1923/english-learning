import { useCallback, useEffect, useRef, useState } from "react"
import {
  isSpeechRecognitionSupported,
  startRecognition,
  stopRecognition,
  createTurnRecorder,
  uploadTurnAudio,
  type RecognitionHandle,
  type TurnRecorder,
} from "@/lib/speech/webSpeech"
import { startVoiceSession, endVoiceSession, fetchScorecard, type MissionBriefing } from "./api"
import { WebSocketTransport, type Transport } from "./transport"

export type Turn = {
  userText: string
  reply: string
  followUp: string | null
  audioBlob: Blob | null
}

export type SessionStatus = "idle" | "starting" | "ready" | "ending" | "ended" | "error"

export function useVoiceSession(createTransport: () => Transport = () => new WebSocketTransport()) {
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [briefing, setBriefing] = useState<MissionBriefing | null>(null)
  const [status, setStatus] = useState<SessionStatus>("idle")
  const [error, setError] = useState<string | null>(null)
  const [interim, setInterim] = useState("")
  const [turns, setTurns] = useState<Turn[]>([])
  const [followUp, setFollowUp] = useState<string | null>(null)
  const [listening, setListening] = useState(false)
  const [scorecard, setScorecard] = useState<unknown>(null)
  const [audioUrl, setAudioUrl] = useState<string | null>(null)

  const recognitionRef = useRef<RecognitionHandle | null>(null)
  const transportRef = useRef<Transport | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const recorderRef = useRef<TurnRecorder | null>(null)
  const currentTurnAudioRef = useRef<Blob | null>(null)

  const start = useCallback(
    async (userId: string, topicId: string) => {
      setError(null)
      setStatus("starting")
      setScorecard(null)
      setTurns([])
      setFollowUp(null)
      try {
        const result = await startVoiceSession({ user_id: userId, topic_id: topicId })
        setSessionId(result.session_id)
        setBriefing(result.briefing)
        setStatus("ready")

        const transport = createTransport()
        transport.onMessage = (msg) => {
          setTurns((prev) => {
            const last = prev[prev.length - 1]
            if (last && !last.reply) {
              const next = [...prev]
              next[next.length - 1] = { ...last, reply: msg.reply, followUp: msg.followUp }
              return next
            }
            return [...prev, { userText: "", reply: msg.reply, followUp: msg.followUp, audioBlob: null }]
          })
          setFollowUp(msg.followUp)
        }
        transport.connect(result.session_id)
        transportRef.current = transport
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Failed to start session")
        setStatus("error")
      }
    },
    [createTransport],
  )

  const sendTurn = useCallback(
    (text: string, audioBlob: Blob | null) => {
      const sid = sessionId
      if (!sid) return
      setTurns((prev) => [...prev, { userText: text, reply: "", followUp: null, audioBlob }])
      setFollowUp(null)
      transportRef.current?.send(text)
      if (audioBlob) {
        const turnIndex = turns.length
        void uploadTurnAudio(sid, turnIndex, audioBlob).catch(() => {})
      }
    },
    [sessionId, turns.length],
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
      if (recorderRef.current) {
        try {
          currentTurnAudioRef.current = await recorderRef.current.stop()
        } catch {
          // ignore
        }
        recorderRef.current = null
      }
      setListening(false)
      return
    }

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

    recognitionRef.current = startRecognition("en-US", setInterim, handleFinal)
    setListening(true)
    setInterim("")
  }, [listening, handleFinal])

  const end = useCallback(async () => {
    const sid = sessionId
    if (!sid) return
    setStatus("ending")
    try {
      transportRef.current?.disconnect()
      transportRef.current = null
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
          streamRef.current.getTracks?.().forEach((t) => t.stop())
        } catch {
          // ignore
        }
        streamRef.current = null
      }

      await endVoiceSession(sid)
      setScorecard(await fetchScorecard(sid))
      setStatus("ended")
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to end session")
      setStatus("error")
    }
  }, [sessionId, listening])

  const replayAudio = useCallback(
    (blob: Blob | null) => {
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
      setTimeout(() => {
        const el = document.getElementById("voice-replay-audio") as HTMLAudioElement | null
        el?.play?.().catch(() => {})
      }, 0)
    },
    [audioUrl],
  )

  useEffect(() => {
    return () => {
      try {
        transportRef.current?.disconnect()
      } catch {
        // ignore
      }
      if (recognitionRef.current) stopRecognition(recognitionRef.current)
      if (audioUrl) {
        try {
          URL.revokeObjectURL(audioUrl)
        } catch {
          // ignore
        }
      }
    }
  }, [audioUrl])

  return {
    sessionId,
    briefing,
    status,
    error,
    interim,
    turns,
    followUp,
    listening,
    scorecard,
    audioUrl,
    supported: isSpeechRecognitionSupported(),
    start,
    sendTurn,
    toggleListening,
    end,
    replayAudio,
  }
}
