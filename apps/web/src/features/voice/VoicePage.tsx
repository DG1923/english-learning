import { useCallback, useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import {
  isSpeechRecognitionSupported,
  shouldDropFinalTranscript,
  startRecognition,
} from "@/lib/speech/webSpeech"
import {
  startVoiceSession,
  endVoiceSession,
  beaconEndVoiceSession,
  fetchScorecard,
  fetchLivekitToken,
  getVoiceOwnerToken,
  setVoiceOwnerToken,
  clearVoiceOwnerToken,
  getVoiceDocumentLease,
  resumeVoiceSession,
  voiceSessionHeartbeat,
  watchVoiceTabOwnership,
} from "./api"
import { MissionBriefing } from "./MissionBriefing"
import { XRayScorecard } from "./XRayScorecard"

// The server WebSocket path supports the demo's per-turn model selector.
const isLivekitTransport = () => (import.meta as any).env?.VITE_VOICE_TRANSPORT !== "ws"

// R1: drop final transcripts heard while the agent is speaking (+ grace after it stops).
const AGENT_SPEAK_GRACE_MS = 300
const STT_RESTART_MS = 100
const LIVEKIT_TURN_TIMEOUT_MS = 15_000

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
  const [scorecard, setScorecard] = useState<any>(
    props?.scorecard ?? props?.data?.scorecard ?? props?.result ?? props?.xray ?? null,
  )
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const [livekitStatus, setLivekitStatus] = useState<string | null>(null)
  const [sttError, setSttError] = useState<string | null>(null)
  const [agentSpeaking, setAgentSpeaking] = useState(false)
  const [micMuted, setMicMuted] = useState(false)
  const [model, setModel] = useState("qwen2.5:0.5b")
  const [confirmedModel, setConfirmedModel] = useState<string | null>(null)
  const [turnPending, setTurnPending] = useState(false)
  // #87: a 409 means someone else owns the single demo lease. Keep a distinct
  // state so the recovery action is explicit instead of a dead error screen.
  const [sessionBlocked, setSessionBlocked] = useState(false)
  const [duplicateTab, setDuplicateTab] = useState(false)
  const [resumePending, setResumePending] = useState(false)
  const [ownerTokenState, setOwnerTokenState] = useState(getVoiceOwnerToken())

  const ownerTokenRef = useRef(getVoiceOwnerToken())
  const startingRef = useRef(false)
  const socketRef = useRef<any>(null)
  const sendViaWsRef = useRef<(text: string) => void>(() => {})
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
  const turnTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const turnIdRef = useRef(0)
  const sessionIdRef = useRef(session?.sessionId ?? "")

  // A duplicated tab inherits sessionStorage but not the memory-only document
  // lease. The server refuses its destructive actions; this only gives feedback.
  useEffect(() => {
    let active = true
    const owner = ownerTokenRef.current
    if (!owner) return
    if (!getVoiceDocumentLease()) {
      void resumeVoiceSession(owner)
        .then((res) => {
          if (!active || !res.session_id) return
          sessionIdRef.current = res.session_id
          ownerTokenRef.current = res.owner_token
          setSession({ sessionId: res.session_id, briefing: res.briefing })
          setStatus("ready")
        })
        .catch((error: unknown) => {
          if (!active) return
          if (/open document/i.test(error instanceof Error ? error.message : "")) {
            // The previous document is still marked live; keep the owner token
            // and offer explicit takeover (also retried after its liveness TTL).
            setResumePending(true)
            setStatus("idle")
            return
          }
          clearVoiceOwnerToken()
          setOwnerTokenState("")
          setStatus("idle")
        })
    }
    return () => {
      active = false
    }
  }, [])

  // Register duplicate-tab feedback once a document owns a capability. The
  // original tab learns its token only after Start, so mount-only registration
  // would miss a tab duplicated from that original.
  useEffect(() => {
    if (!ownerTokenState) return
    return watchVoiceTabOwnership(ownerTokenState, () => {
      setDuplicateTab(true)
      sessionIdRef.current = ""
      ownerTokenRef.current = ""
      setSession(null)
      clearVoiceOwnerToken()
      setOwnerTokenState("")
      setStatus("ended")
    })
  }, [ownerTokenState])

  const recoverSession = useCallback(async () => {
    const ownerToken = ownerTokenRef.current
    if (!ownerToken) return
    setError(null)
    try {
      const res = await resumeVoiceSession(ownerToken)
      if (!res.session_id) return
      sessionIdRef.current = res.session_id
      ownerTokenRef.current = res.owner_token
      setOwnerTokenState(res.owner_token)
      setSession({ sessionId: res.session_id, briefing: res.briefing })
      setResumePending(false)
      setDuplicateTab(false)
      setStatus("ready")
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not resume your lesson")
    }
  }, [])

  // Retry takeover once the previous document's liveness window has elapsed.
  useEffect(() => {
    if (!resumePending) return
    const timer = window.setTimeout(() => void recoverSession(), 5500)
    return () => window.clearTimeout(timer)
  }, [resumePending, recoverSession])

  // Server terminal outcome is authoritative: clear a stale session action.
  useEffect(() => {
    if (status !== "ready" || !session?.sessionId) return
    let active = true
    const sid = session.sessionId
    const tick = () => {
      void voiceSessionHeartbeat(sid, ownerTokenRef.current, getVoiceDocumentLease())
        .then((result) => {
          if (!active || result.active) return
          sessionIdRef.current = ""
          clearVoiceOwnerToken()
          setOwnerTokenState("")
          setSession(null)
          setStatus("ended")
          setError("Your session has ended. Start a new lesson to continue.")
        })
        .catch(() => {
          // An unsupported/mocked heartbeat is not a terminal outcome.
        })
    }
    const timer = window.setInterval(tick, 3000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [status, session?.sessionId])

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

  const clearLivekitTurnTimeout = useCallback(() => {
    if (turnTimeoutRef.current !== null) {
      clearTimeout(turnTimeoutRef.current)
      turnTimeoutRef.current = null
    }
  }, [])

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
      clearLivekitTurnTimeout()
      turnPendingRef.current = false
      setTurnPending(false)
      if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
    }, AGENT_SPEAK_GRACE_MS)
  }, [clearLivekitTurnTimeout, scheduleRecognitionRestart, suspendRecognition])

  const handleLivekitFinal = useCallback((text: string) => {
    const transcript = text.trim()
    if (
      !transcript ||
      turnPendingRef.current ||
      shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
    ) return
    const room = roomRef.current
    if (!room?.localParticipant?.sendText && !sessionIdRef.current) return

    clearLivekitTurnTimeout()
    const turnId = ++turnIdRef.current
    turnPendingRef.current = true
    setTurnPending(true)
    setError(null)
    setTurns((prev) => [...prev, { userText: transcript, reply: "", followUp: null, audioBlob: null }])
    setFollowUp(null)
    suspendRecognition()

    turnTimeoutRef.current = setTimeout(() => {
      turnTimeoutRef.current = null
      if (
        !turnPendingRef.current ||
        turnIdRef.current !== turnId ||
        roomRef.current !== room
      ) return
      turnPendingRef.current = false
      setTurnPending(false)
      setError("Coach did not respond. Please try again.")
      if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
    }, LIVEKIT_TURN_TIMEOUT_MS)

    const failed = () => {
      if (!turnPendingRef.current || turnIdRef.current !== turnId) return
      clearLivekitTurnTimeout()
      turnPendingRef.current = false
      setTurnPending(false)
      setError("Could not send voice turn")
      if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
    }
    try {
      if (room?.localParticipant?.sendText) {
        void room.localParticipant.sendText(transcript, { topic: "lk.chat" }).catch(failed)
      } else {
        sendViaWsRef.current(transcript)
      }
    } catch {
      failed()
    }
  }, [clearLivekitTurnTimeout, scheduleRecognitionRestart, suspendRecognition])

  const startLivekitRecognition = useCallback(() => {
    if (roomRef.current && import.meta.env.VITE_VOICE_SERVER_STT === "true") {
      setListening(true)
      return
    }
    if (
      !recognitionEnabledRef.current ||
      recognitionRef.current ||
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
      setSttError(null)
      let room: any = null
      try {
        const { token, url } = await fetchLivekitToken(sessionId, userId)
        const { Room } = await import("livekit-client")
        room = new Room()
        const publishSelectedModel = () => {
          void room.localParticipant.publishData(
            new TextEncoder().encode(JSON.stringify({ type: "model_select", model: modelRef.current })),
            { reliable: true },
          ).catch(() => setError("Could not switch tutor model"))
        }
        room.on("participantConnected", publishSelectedModel)
        room.on("dataReceived", (payload: Uint8Array, participant: any) => {
          if (roomRef.current !== room || !participant) return
          try {
            const message = JSON.parse(new TextDecoder().decode(payload))
            // Show the worker's configured model even if the client's initial
            // preference differs. This does not switch the model on the worker.
            if (
              (message.type === "model_selected" || message.type === "model_confirmed" || message.type === "model_rejected") &&
              typeof message.model === "string"
            ) {
              modelRef.current = message.model
              setModel(message.model)
              setConfirmedModel(message.model)
            }
          } catch {
            // Ignore non-JSON app data packets.
          }
        })
        room.registerTextStreamHandler("lk.transcription", async (reader: any, sender: any) => {
          if (roomRef.current !== room) return
          try {
            const text = (await reader.readAll()).trim()
            if (reader.info?.attributes?.["lk.transcription_final"] === "false") return
            if (!text) return
            const isUser = sender.identity === room.localParticipant.identity
            setTurns((prev) => {
              if (isUser) return [...prev, { userText: text, reply: "", followUp: null, audioBlob: null }]
              const next = [...prev]
              const last = next[next.length - 1]
              if (last && !last.reply) next[next.length - 1] = { ...last, reply: text }
              else next.push({ userText: "", reply: text, followUp: null, audioBlob: null })
              return next
            })
          } catch (e) {
            console.warn("[livekit] transcription stream failed", e)
          }
        })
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
          if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
        })
        roomRef.current = room
        await room.connect(url, token)
        // AUD-01: publish the real microphone track. Without this the server
        // never receives audio and full duplex is impossible.
        try {
          await room.localParticipant.setMicrophoneEnabled(true)
        } catch (e) {
          console.warn("[livekit] microphone publish failed", e)
          setError("Could not publish microphone. Check permission and try again.")
        }
        setLivekitStatus("connected")
        if (room.remoteParticipants.size > 0) publishSelectedModel()
        setMicMuted(false)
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
    [userId, markAgentSpeaking, scheduleRecognitionRestart, suspendRecognition],
  )

  const toggleMicrophone = useCallback(() => {
    const muted = !micMuted
    setMicMuted(muted)
    recognitionEnabledRef.current = !muted
    // Keep the published mic track in sync with the mute control (AUD-05):
    // muted must stop actual inbound audio, not just local recognition.
    try {
      void roomRef.current?.localParticipant?.setMicrophoneEnabled?.(!muted)
    } catch {
      // Recognition gating below still applies; track state reconciles on rejoin.
    }
    if (muted) suspendRecognition()
    else startRecognitionRef.current()
  }, [micMuted, suspendRecognition])

  const handleWsMessage = useCallback((event: any) => {
    try {
      const data = JSON.parse(event.data)
      if (data?.error) {
        turnPendingRef.current = false
        setTurnPending(false)
        setError(String(data.error))
        if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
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
        void audio.play().catch(() => {
          setError("Could not play coach audio")
          scheduleRecognitionRestart(0)
        })
      } else if (recognitionEnabledRef.current) {
        scheduleRecognitionRestart(0)
      }
    } catch {
      turnPendingRef.current = false
      setTurnPending(false)
      setError("Invalid response from voice server")
    }
  }, [markAgentSpeaking, scheduleRecognitionRestart])

  const startSession = useCallback(async () => {
    // A synchronous ref guard stops rapid double clicks before React can
    // disable the button; the server also makes same-owner starts idempotent.
    if (startingRef.current) return
    startingRef.current = true
    setError(null)
    setSessionBlocked(false)
    setStatus("starting")
    setScorecard(null)
    setTurns([])
    setFollowUp(null)
    try {
      const result: any = await startVoiceSession({
        user_id: userId,
        topic_id: topicId,
        owner_token: ownerTokenRef.current,
      })
      const sessionId = result?.session_id ?? result?.sessionId
      const briefing = result?.briefing ?? result
      if (result?.owner_token) {
        ownerTokenRef.current = result.owner_token
        setVoiceOwnerToken(result.owner_token)
        setOwnerTokenState(result.owner_token)
      }
      sessionIdRef.current = sessionId
      setSession({ sessionId, briefing })

      if (isLivekitTransport()) {
        // Token mint and room join stay invisible; room name is the session id.
        // Agent audio arrives on a subscribed track.
        await connectLivekit(sessionId)
      }
      recognitionEnabledRef.current = true
      startRecognitionRef.current()
      setStatus("ready")

    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : "Failed to start session"
      setError(message)
      setSessionBlocked(/already active/i.test(message))
      setStatus("error")
    } finally {
      startingRef.current = false
    }
  }, [userId, topicId, connectLivekit])

  const sendViaWs = useCallback(
    (text: string) => {
      const sid = sessionIdRef.current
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
          ws.send(JSON.stringify({ text, model: "qwen2.5:0.5b" }))
          return
        } catch {
          // fall through to re-open
        }
      }
      // Browser recognition sends text over the fallback socket when LiveKit is unavailable.
      try {
        const owner = ownerTokenRef.current
        const lease = getVoiceDocumentLease()
        const query =
          owner && lease
            ? `?owner_token=${encodeURIComponent(owner)}&doc_lease=${encodeURIComponent(lease)}`
            : ""
        const sock = new WebSocket(`/api/voice/sessions/${encodeURIComponent(sid)}${query}`)
        sock.onmessage = handleWsMessage
        sock.onopen = () => {
          try {
            sock.send(JSON.stringify({ text, model: "qwen2.5:0.5b" }))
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
    [handleWsMessage],
  )

  useEffect(() => {
    sendViaWsRef.current = sendViaWs
  }, [sendViaWs])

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
      setSttError(null)
      setAgentSpeaking(false)
      setListening(false)

      await endVoiceSession(sid, ownerTokenRef.current, getVoiceDocumentLease())
      sessionIdRef.current = ""
      clearVoiceOwnerToken()
      // The server has confirmed the end. A scorecard lookup is optional and
      // must not leave the UI offering to end a session that is already over.
      try {
        const sc = await fetchScorecard(sid)
        setScorecard(sc)
      } catch {
        // Keep the ended state; the conversation and scorecard stay as-is.
      }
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
    const endOnPageHide = () => {
      if (sessionIdRef.current) {
        beaconEndVoiceSession(
          sessionIdRef.current,
          ownerTokenRef.current,
          getVoiceDocumentLease(),
        )
      }
    }
    window.addEventListener("pagehide", endOnPageHide)
    return () => {
      window.removeEventListener("pagehide", endOnPageHide)
      endOnPageHide()
      recognitionEnabledRef.current = false
      recognitionRef.current?.abort()
      recognitionRef.current = null
      if (recognitionRestartRef.current !== null) clearTimeout(recognitionRestartRef.current)
      if (agentSpeechEndTimerRef.current !== null) clearTimeout(agentSpeechEndTimerRef.current)
      if (socketRef.current) try { socketRef.current.close() } catch {}
      if (roomRef.current) try { void roomRef.current.disconnect() } catch {}
      if (audioUrl) try { URL.revokeObjectURL(audioUrl) } catch {}
    }
  }, [])

  const livekitConnected = livekitStatus === "connected"
  const supported = isSpeechRecognitionSupported()
  // Single fixed tutor model (product decision 2026-11-07): no switching UI.
  // Runtime backend (llama.cpp) is declared in the server pipeline contract,
  // not probed from the browser — this label claims nothing about liveness.
  const modelName = model.toLowerCase().includes("gemma-4") ? "Gemma 4 E4B"
    : model === "qwen2.5:0.5b" ? "Qwen 2.5 · 0.5B" : model
  const voiceStatus = agentSpeaking
    ? "Tutor is speaking · You can interrupt"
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
        {status === "ready" || (session?.sessionId && status === "error") ? (
          <Button variant="outline" className="min-h-11" onClick={() => void endSession()}>End session</Button>
        ) : null}
      </header>

      <section aria-label="Lesson topic" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-card px-5 py-4">
        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <h2 className="font-medium">{topicId === "travel" ? "Travel in London" : topicId}</h2>
          <p className="text-sm text-muted-foreground">Practice a short conversation about your trip.</p>
        </div>
        <span className="rounded-md border bg-background px-3 py-1 text-xs text-muted-foreground">Single-topic lesson</span>
      </section>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <p className="text-sm">
          <span className="font-medium">Coach model:</span> {modelName} <span className="text-muted-foreground">(fixed)</span>
        </p>
        <p id="voice-model-help" className="text-xs text-muted-foreground">
          {livekitConnected
            ? confirmedModel === model
              ? "Server confirmed the tutor model."
              : "Confirming tutor model on server…"
            : "Fixed tutor model · applies to every turn."}
        </p>
      </div>

      {duplicateTab ? (
        <p className="rounded-lg border bg-muted p-4 text-sm leading-relaxed" role="status">
          This lesson is open in another tab. This tab cannot end or reset it. Leave Voice Practice
          there, then start again here.
        </p>
      ) : null}
      {resumePending && status !== "ready" ? (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border bg-muted p-4 text-sm">
          <p className="min-w-0 flex-1 leading-relaxed">
            Your previous lesson is still open. Resume to take it over here, or leave Voice Practice
            in the other tab first.
          </p>
          <Button className="min-h-11" onClick={() => void recoverSession()}>Resume lesson</Button>
        </div>
      ) : null}
      {error ? (
        <div className="space-y-3">
          <p className="rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive" role="alert">{error}</p>
          {sessionBlocked ? (
            <div className="flex flex-wrap items-center gap-3 rounded-lg border bg-muted p-4 text-sm">
              <p className="min-w-0 flex-1 leading-relaxed">
                Only the tab that started that lesson can end it. Leave Voice Practice there, then come back and retry.
                This tab will not end or reset another tab&apos;s session.
              </p>
              <Button className="min-h-11" onClick={() => void startSession()}>Retry start</Button>
            </div>
          ) : null}
        </div>
      ) : null}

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
                    ? "Speak when you are ready. Your tutor listens and replies automatically."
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
                        <div className="space-y-1 border-l-2 border-border pl-4">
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

          <div className="space-y-4 border-t bg-muted p-5 sm:p-6">
            {status === "ready" ? (
              <>
                <p className="text-sm font-medium" role="status" aria-live="polite">{voiceStatus}</p>
                {followUp ? <p className="text-base font-medium" data-testid="follow-up">{followUp}</p> : null}
                <div className="flex flex-wrap items-center gap-3">
                  <Button variant="outline" className="min-h-11" onClick={toggleMicrophone} disabled={!supported}>
                    {micMuted ? "Unmute microphone" : "Mute microphone"}
                  </Button>
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    {listening ? "Speak naturally; the tutor responds when you finish." : "Speech input is paused."}
                  </p>
                </div>
                {sttError ? <p className="text-sm text-destructive" data-testid="stt-error" role="alert">Voice input: {sttError}</p> : null}
                {!supported ? <p className="text-sm text-muted-foreground">Browser speech recognition is not supported here. Try Chrome or Edge.</p> : null}
                {isLivekitTransport() && livekitStatus ? (
                  <p className="text-sm text-muted-foreground" data-testid="livekit-status">
                    LiveKit: {livekitStatus}{agentSpeaking ? " · AI speaking" : ""}
                  </p>
                ) : null}
              </>
            ) : status === "ending" ? (
              <p role="status">Ending session…</p>
            ) : session?.sessionId && status === "error" ? (
              <p className="text-sm text-muted-foreground" role="status">
                Your lesson is still active. Use “End session” above to close only your own session.
              </p>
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
