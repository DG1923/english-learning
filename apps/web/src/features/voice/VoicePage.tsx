import { useCallback, useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import {
  isSpeechRecognitionSupported,
  shouldDropFinalTranscript,
} from "@/lib/speech/webSpeech"
import { createChromeSttProvider, type SttProvider, type SttTranscriptEvent } from "@/lib/speech/sttProvider"
import { EXPLICIT_INTERRUPT_TOPIC, EXPLICIT_INTERRUPT_ACK_TOPIC,
  buildExplicitInterrupt, parseExplicitInterruptAck } from "@/lib/speech/explicitInterrupt"
import {
  buildTurnProposal, matchesPendingTurn, readTurnWireEvent,
  VOICE_ACK_TOPIC, VOICE_TURN_TOPIC, type TurnPending,
} from "@/lib/speech/turnProtocol"
import { startVoiceSession, endVoiceSession, beaconEndVoiceSession, fetchScorecard, fetchLivekitToken } from "./api"
import { MissionBriefing } from "./MissionBriefing"
import { XRayScorecard } from "./XRayScorecard"

// The server WebSocket path supports the demo's per-turn model selector.
const isLivekitTransport = () => (import.meta as any).env?.VITE_VOICE_TRANSPORT !== "ws"

// R1: drop final transcripts heard while the agent is speaking (+ grace after it stops).
const AGENT_SPEAK_GRACE_MS = 300
const STT_RESTART_MS = 100
const LIVEKIT_ACK_TIMEOUT_MS = 5_000
const LIVEKIT_TURN_TIMEOUT_MS = 45_000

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
  const [interimText, setInterimText] = useState("")
  const [agentSpeaking, setAgentSpeaking] = useState(false)
  const [micMuted, setMicMuted] = useState(false)
  const [model, setModel] = useState("qwen2.5:0.5b")
  const [confirmedModel, setConfirmedModel] = useState<string | null>(null)
  const [turnPending, setTurnPending] = useState(false)
  const [interruptStatus, setInterruptStatus] = useState<
    "idle" | "requesting" | "processed" | "unconfirmed"
  >("idle")

  const socketRef = useRef<any>(null)
  const sendViaWsRef = useRef<(text: string) => void>(() => {})
  const turnPendingRef = useRef(false)
  const pendingAckRef = useRef<TurnPending | null>(null)
  const interruptRequestRef = useRef<{ id: string; room: any } | null>(null)
  const interruptTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const coachAudioLocallyMutedRef = useRef(false)
  const modelRef = useRef(model)
  const roomRef = useRef<any>(null)
  // Persistent provider instance means STT epochs survive browser restarts.
  // An app-level TurnAccepted from the server is still a separate integration task.
  const sttProviderRef = useRef<SttProvider | null>(null)
  const recognitionRef = useRef<SttProvider | null>(null)
  const recognitionEnabledRef = useRef(false)
  const recognitionRestartRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const startRecognitionRef = useRef<() => void>(() => {})
  const agentSpeakingRef = useRef(false)
  const agentSpeakingUntilRef = useRef<number>(0)
  const agentSpeechEndTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const turnTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const turnIdRef = useRef(0)
  const sessionIdRef = useRef(session?.sessionId ?? "")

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

  const clearInterruptTimeout = useCallback(() => {
    if (interruptTimeoutRef.current !== null) {
      clearTimeout(interruptTimeoutRef.current)
      interruptTimeoutRef.current = null
    }
  }, [])

  const muteCoachAudioLocally = useCallback(() => {
    coachAudioLocallyMutedRef.current = true
    document.getElementById("livekit-agent-audio")?.querySelectorAll("audio").forEach((el) => {
      el.muted = true
      el.pause()
    })
  }, [])

  const resumeCoachAudioForNewReply = useCallback(() => {
    if (!coachAudioLocallyMutedRef.current) return
    coachAudioLocallyMutedRef.current = false
    document.getElementById("livekit-agent-audio")?.querySelectorAll("audio").forEach((el) => {
      el.muted = false
      void el.play().catch(() => setError("Could not resume tutor audio."))
    })
  }, [])

  const suspendRecognition = useCallback(() => {
    cancelRecognitionRestart()
    const recognition = recognitionRef.current
    recognitionRef.current = null
    recognition?.abort()
    setListening(false)
    setInterimText("")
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
      // LiveKit turn completion must be acknowledged by the app-level server
      // protocol. Quiet speaker events alone cannot complete a logical turn.
      if (!isLivekitTransport()) {
        clearLivekitTurnTimeout()
        turnPendingRef.current = false
        setTurnPending(false)
      }
      if (!turnPendingRef.current && recognitionEnabledRef.current) scheduleRecognitionRestart(0)
    }, AGENT_SPEAK_GRACE_MS)
  }, [clearLivekitTurnTimeout, scheduleRecognitionRestart, suspendRecognition])

  const handleLivekitFinal = useCallback((finalEvent: SttTranscriptEvent) => {
    const transcript = finalEvent.text.trim()
    if (
      !transcript || turnPendingRef.current ||
      shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
    ) return

    const room = roomRef.current
    const sessionId = sessionIdRef.current
    const viaLiveKit = isLivekitTransport()
    const proposal = viaLiveKit ? buildTurnProposal(sessionId, finalEvent) : null
    if (!sessionId || (viaLiveKit && (!room?.localParticipant?.publishData || !proposal))) {
      setError("Voice transport is not ready to accept a learner turn.")
      return
    }

    clearLivekitTurnTimeout()
    const localTimeoutToken = ++turnIdRef.current
    turnPendingRef.current = true
    setTurnPending(true)
    setError(null)
    setFollowUp(null)
    pendingAckRef.current = viaLiveKit
      ? { turnId: finalEvent.turnId, sttEpoch: finalEvent.epoch,
          text: transcript, accepted: false, responseEpoch: null }
      : null

    // Interim/transport send is never an app-level accepted learner turn.
    if (!viaLiveKit) {
      setTurns((prev) => [...prev, { userText: transcript, reply: "", followUp: null, audioBlob: null }])
    }
    suspendRecognition()

    const failed = (message: string) => {
      if (!turnPendingRef.current || turnIdRef.current !== localTimeoutToken) return
      clearLivekitTurnTimeout()
      pendingAckRef.current = null
      turnPendingRef.current = false
      setTurnPending(false)
      setError(message)
      if (recognitionEnabledRef.current && roomRef.current === room) scheduleRecognitionRestart(0)
    }
    // LiveKit reliable packets are best-effort across disconnections.
    // Retry the EXACT SAME turn ID once; the server's idempotent gate must
    // return a duplicate ACK without generating a second coach response.
    let retried = false
    const publishProposal = () => {
      if (!room || !proposal || roomRef.current !== room) {
        failed("Voice room disconnected before acknowledgment.")
        return
      }
      void room.localParticipant.publishData(proposal, {
        reliable: true, topic: VOICE_TURN_TOPIC,
      }).catch(() => failed("Could not submit voice turn to LiveKit."))
    }
    const scheduleAckTimeout = () => {
      turnTimeoutRef.current = setTimeout(() => {
        if (turnIdRef.current !== localTimeoutToken || !turnPendingRef.current) return
        if (viaLiveKit && pendingAckRef.current && !pendingAckRef.current.accepted && !retried) {
          retried = true
          publishProposal()
          scheduleAckTimeout()
          return
        }
        failed("No application acknowledgment or completed response was received.")
      }, viaLiveKit ? LIVEKIT_ACK_TIMEOUT_MS : LIVEKIT_TURN_TIMEOUT_MS)
    }
    scheduleAckTimeout()
    try {
      if (viaLiveKit) publishProposal()
      else sendViaWsRef.current(transcript)
    } catch {
      failed("Could not send voice turn.")
    }
  }, [clearLivekitTurnTimeout, scheduleRecognitionRestart, suspendRecognition])

  const stopCoachAndSpeak = useCallback(() => {
    const room = roomRef.current
    const sessionId = sessionIdRef.current
    if (!isLivekitTransport() || !room || !sessionId ||
        !agentSpeakingRef.current || interruptRequestRef.current) return
    // A real button gesture is explicit intent; not proof of voice barge-in.
    const interruptId = "manual_" + crypto.randomUUID().replaceAll("-", "")
    const packet = buildExplicitInterrupt(sessionId, interruptId)
    if (!packet) return
    interruptRequestRef.current = { id: interruptId, room }
    setInterruptStatus("requesting")
    setError(null)
    muteCoachAudioLocally()
    suspendRecognition()
    clearInterruptTimeout()
    interruptTimeoutRef.current = setTimeout(() => {
      if (interruptRequestRef.current?.id !== interruptId) return
      interruptRequestRef.current = null
      setInterruptStatus("unconfirmed")
      setError("Coach audio was muted locally, but server interruption was not confirmed.")
    }, LIVEKIT_ACK_TIMEOUT_MS)
    void room.localParticipant.publishData(packet, {
      reliable: true, topic: EXPLICIT_INTERRUPT_TOPIC,
    }).catch(() => {
      if (interruptRequestRef.current?.id !== interruptId) return
      clearInterruptTimeout()
      interruptRequestRef.current = null
      setInterruptStatus("unconfirmed")
      setError("Could not request tutor interruption. Audio remains muted locally.")
    })
  }, [clearInterruptTimeout, muteCoachAudioLocally, suspendRecognition])

  const startLivekitRecognition = useCallback(() => {
    if (
      !recognitionEnabledRef.current || recognitionRef.current ||
      turnPendingRef.current ||
      shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
    ) return

    const provider = sttProviderRef.current ?? createChromeSttProvider()
    sttProviderRef.current = provider
    if (!provider.isSupported()) {
      setListening(false)
      setSttError("Speech recognition is not supported in this browser")
      return
    }

    setSttError(null)
    // Install the active handle before start(), which may invoke callbacks
    // synchronously in browser mocks or exceptional native implementations.
    recognitionRef.current = provider
    const started = provider.start({
      onInterim: (event) => {
        // Provisional caption only; it must never trigger a model turn.
        if (recognitionRef.current === provider) setInterimText(event.text)
      },
      onFinal: (event) => {
        if (recognitionRef.current !== provider) return
        setInterimText("")
        // This legacy demo still suppresses overlap while echo detection and
        // confirmed barge-in are awaiting Gate R. Do not claim full duplex.
        handleLivekitFinal(event)
      },
      onError: ({ code }) => {
        if (code !== "aborted" && code !== "no-speech") {
          recognitionEnabledRef.current = false
          setListening(false)
          setSttError(code || "Speech recognition failed")
        }
      },
      onEnd: (epoch) => {
        if (recognitionRef.current !== provider || provider.epoch !== epoch) return
        recognitionRef.current = null
        setListening(false)
        setInterimText("")
        if (
          recognitionEnabledRef.current && !turnPendingRef.current &&
          !shouldDropFinalTranscript(agentSpeakingRef.current, agentSpeakingUntilRef.current)
        ) scheduleRecognitionRestart()
      },
    })
    if (!started.ok) {
      if (recognitionRef.current === provider) recognitionRef.current = null
      setListening(false)
      setSttError(started.error === "unsupported"
        ? "Speech recognition is not supported in this browser"
        : "Could not start speech recognition (" + started.error + ")")
      return
    }
    // A synchronous final can abort this very generation during start().
    if (recognitionRef.current === provider && provider.epoch === started.epoch) {
      setListening(true)
    }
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
        room.on("dataReceived", (payload: Uint8Array, participant: any, _kind: any, topic?: string) => {
          if (roomRef.current !== room || !participant) return
          if (topic === EXPLICIT_INTERRUPT_ACK_TOPIC) {
            const request = interruptRequestRef.current
            if (!request || request.room !== room) return
            const ack = parseExplicitInterruptAck(
              payload, participant.isAgent === true, sessionIdRef.current, request.id,
            )
            if (!ack) return
            if (ack.status === "accepted" || ack.status === "processing") return
            clearInterruptTimeout()
            interruptRequestRef.current = null
            if (ack.status === "processed" || ack.status === "no_active_speech") {
              // Agent processed the cancel, not a physical-audio measurement.
              ++turnIdRef.current
              clearLivekitTurnTimeout()
              pendingAckRef.current = null
              turnPendingRef.current = false
              setTurnPending(false)
              agentSpeakingRef.current = false
              agentSpeakingUntilRef.current = 0
              if (agentSpeechEndTimerRef.current !== null) {
                clearTimeout(agentSpeechEndTimerRef.current)
                agentSpeechEndTimerRef.current = null
              }
              setAgentSpeaking(false)
              setInterruptStatus("processed")
              if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
            } else {
              setInterruptStatus("unconfirmed")
              setError("Tutor interruption was not confirmed: " + ack.status)
            }
            return
          }
          if (topic === VOICE_ACK_TOPIC) {
            const event = readTurnWireEvent(payload, participant.isAgent === true, sessionIdRef.current)
            const pending = pendingAckRef.current
            if (!event || !matchesPendingTurn(event, pending) || !pending) return
            if (event.type === "turn_ack") {
              if ((event.status === "accepted" || event.status === "duplicate") &&
                  event.response_epoch !== null) {
                if (!pending.accepted) {
                  pending.accepted = true
                  pending.responseEpoch = event.response_epoch
                  // This unmute belongs to the new admitted reply, not the old.
                  // PCM drain still requires independent physical verification.
                  resumeCoachAudioForNewReply()
                  clearLivekitTurnTimeout()
                  // ACK is prompt; a complete spoken response can take longer.
                  turnTimeoutRef.current = setTimeout(() => {
                    if (pendingAckRef.current !== pending) return
                    pendingAckRef.current = null
                    turnPendingRef.current = false
                    setTurnPending(false)
                    setError("Tutor did not complete the acknowledged response.")
                    if (recognitionEnabledRef.current && !agentSpeakingRef.current)
                      scheduleRecognitionRestart(0)
                  }, LIVEKIT_TURN_TIMEOUT_MS)
                  setTurns((prev) => [...prev, {
                    userText: pending.text, reply: "", followUp: null, audioBlob: null,
                  }])
                }
              } else if (event.status !== "ack_pending") {
                pendingAckRef.current = null
                clearLivekitTurnTimeout()
                turnPendingRef.current = false
                setTurnPending(false)
                setError("Voice turn not accepted: " + event.status)
                if (recognitionEnabledRef.current) scheduleRecognitionRestart(0)
              }
              return
            }
            // Completion is trusted only for the same acknowledged response epoch.
            pendingAckRef.current = null
            clearLivekitTurnTimeout()
            turnPendingRef.current = false
            setTurnPending(false)
            if (event.type === "turn_failed") setError("Tutor could not complete this turn.")
            if (recognitionEnabledRef.current && !agentSpeakingRef.current)
              scheduleRecognitionRestart(0)
            return
          }
          if (!participant.isAgent) return
          try {
            const message = JSON.parse(new TextDecoder().decode(payload))
            // Server ack for the fixed tutor model: `model_confirmed` (current)
            // or legacy `model_selected`. Anything else is never applied.
            if (
              (message.type === "model_selected" || message.type === "model_confirmed") &&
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
            // A canceled old tutor stream must not create stale captions.
            // Correlation to an actual response epoch remains future L2 work.
            if (coachAudioLocallyMutedRef.current) return
            // Learner text is added only after a server TurnAccepted ACK.
            // Untrusted/self text streams cannot create another learner turn.
            if (!sender?.isAgent) return
            setTurns((prev) => {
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
            if (coachAudioLocallyMutedRef.current) {
              el.muted = true
              el.pause()
            }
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
          // Once the learner explicitly silences the tutor, stale agent
          // speaker indications cannot re-suppress microphone capture.
          if (coachAudioLocallyMutedRef.current) return
          const agentIsSpeaking = speakers.some((speaker) =>
            !speaker?.isLocal && speaker?.identity !== room.localParticipant.identity,
          )
          markAgentSpeaking(agentIsSpeaking)
        })
        room.on("disconnected", () => {
          if (roomRef.current !== room) return
          roomRef.current = null
          suspendRecognition()
          clearInterruptTimeout()
          interruptRequestRef.current = null
          setInterruptStatus("idle")
          coachAudioLocallyMutedRef.current = false
          pendingAckRef.current = null
          clearLivekitTurnTimeout()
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
          // Do not silently resume STT against a disconnected room.
          recognitionEnabledRef.current = false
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
    [userId, markAgentSpeaking, scheduleRecognitionRestart, suspendRecognition,
      clearInterruptTimeout, clearLivekitTurnTimeout, resumeCoachAudioForNewReply],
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
    setError(null)
    setStatus("starting")
    setScorecard(null)
    setTurns([])
    setFollowUp(null)
    try {
      const result: any = await startVoiceSession({ user_id: userId, topic_id: topicId })
      const sessionId = result?.session_id ?? result?.sessionId
      const briefing = result?.briefing ?? result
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
      setError(e instanceof Error ? e.message : "Failed to start session")
      setStatus("error")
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
          ws.send(JSON.stringify({ text, model: modelRef.current }))
          return
        } catch {
          // fall through to re-open
        }
      }
      // Browser recognition sends text over the fallback socket when LiveKit is unavailable.
      try {
        const sock = new WebSocket(`/api/voice/sessions/${encodeURIComponent(sid)}`)
        sock.onmessage = handleWsMessage
        sock.onopen = () => {
          try {
            sock.send(JSON.stringify({ text, model: modelRef.current }))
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
    clearInterruptTimeout()
    interruptRequestRef.current = null
    setInterruptStatus("idle")
    coachAudioLocallyMutedRef.current = false
    if (agentSpeechEndTimerRef.current !== null) {
      clearTimeout(agentSpeechEndTimerRef.current)
      agentSpeechEndTimerRef.current = null
    }
    agentSpeakingRef.current = false
    agentSpeakingUntilRef.current = 0
    pendingAckRef.current = null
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

      await endVoiceSession(sid)
      sessionIdRef.current = ""
      const sc = await fetchScorecard(sid)
      setScorecard(sc)
      setStatus("ended")
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to end session")
      setStatus("error")
    }
  }, [session, suspendRecognition, cancelRecognitionRestart, clearInterruptTimeout])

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
      if (sessionIdRef.current) beaconEndVoiceSession(sessionIdRef.current)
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
      if (interruptTimeoutRef.current !== null) clearTimeout(interruptTimeoutRef.current)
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
  const modelName = "Qwen 2.5 · 0.5B"
  const voiceStatus = interruptStatus === "requesting"
    ? "Stopping tutor speech · awaiting server acknowledgment"
    : interruptStatus === "unconfirmed"
      ? "Tutor audio muted locally · server cancellation unconfirmed"
      : agentSpeaking
        ? "Tutor is speaking · use Stop coach & speak to interrupt"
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
                  {isLivekitTransport() && livekitConnected ? (
                    <Button variant="outline" className="min-h-11" data-testid="interrupt-coach-button"
                      onClick={stopCoachAndSpeak}
                      disabled={!agentSpeaking || interruptStatus === "requesting" || !supported}>
                      Stop coach &amp; speak
                    </Button>
                  ) : null}
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    {listening ? "Speak naturally; the tutor responds when you finish." : "Speech input is paused."}
                  </p>
                </div>
                {interimText ? <p className="text-sm text-muted-foreground" data-testid="stt-interim" aria-live="polite">Hearing: {interimText}</p> : null}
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
