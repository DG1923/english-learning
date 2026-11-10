/** FC-02 application-level LiveKit turn admission protocol. */
import type { SttTranscriptEvent } from "./sttProvider"

export const VOICE_TURN_TOPIC = "voice.turn.v1"
export const VOICE_ACK_TOPIC = "voice.ack.v1"

export type TurnPending = {
  turnId: string
  sttEpoch: number
  text: string
  accepted: boolean
  responseEpoch: number | null
}

export type TurnWireEvent = {
  type: "turn_ack" | "turn_complete" | "turn_failed"
  status?: string
  session_id: string
  turn_id: string
  stt_epoch: number
  response_epoch: number | null
}

const MAX_TRANSCRIPT_CHARS = 2000
const TURN_ID_PATTERN = /^[A-Za-z0-9_.:-]{1,80}$/

export function buildTurnProposal(
  sessionId: string,
  event: SttTranscriptEvent,
): Uint8Array | null {
  const text = event.text.trim()
  if (
    !sessionId ||
    event.source !== "chrome_web_speech" ||
    !TURN_ID_PATTERN.test(event.turnId) ||
    !Number.isSafeInteger(event.epoch) ||
    event.epoch < 1 ||
    !text ||
    text.length > MAX_TRANSCRIPT_CHARS
  ) return null

  return new TextEncoder().encode(JSON.stringify({
    type: "turn_proposed",
    session_id: sessionId,
    turn_id: event.turnId,
    stt_epoch: event.epoch,
    source: event.source,
    text,
  }))
}

/** An ACK is not trustworthy merely because a JSON packet says "accepted". */
export function readTurnWireEvent(
  payload: Uint8Array,
  senderIsAgent: boolean,
  expectedSessionId: string,
): TurnWireEvent | null {
  if (!senderIsAgent || !expectedSessionId || payload.length > 8192) return null
  try {
    const data: unknown = JSON.parse(new TextDecoder().decode(payload))
    if (!data || typeof data !== "object") return null
    const msg = data as Record<string, unknown>
    if (
      (msg.type !== "turn_ack" && msg.type !== "turn_complete" && msg.type !== "turn_failed") ||
      msg.session_id !== expectedSessionId ||
      typeof msg.turn_id !== "string" ||
      !TURN_ID_PATTERN.test(msg.turn_id) ||
      typeof msg.stt_epoch !== "number" ||
      !Number.isSafeInteger(msg.stt_epoch) ||
      msg.stt_epoch < 1 ||
      (msg.response_epoch !== null && msg.response_epoch !== undefined &&
        (!Number.isSafeInteger(msg.response_epoch) || Number(msg.response_epoch) < 1))
    ) return null
    if (
      msg.type === "turn_ack" &&
      !["accepted", "duplicate", "ack_pending", "invalid", "busy",
        "stale_epoch", "replay_conflict", "echo_unverified",
        "quota_exceeded", "rejected_session"].includes(String(msg.status))
    ) return null
    return {
      type: msg.type,
      status: typeof msg.status === "string" ? msg.status : undefined,
      session_id: expectedSessionId,
      turn_id: msg.turn_id,
      stt_epoch: msg.stt_epoch,
      response_epoch: typeof msg.response_epoch === "number" ? msg.response_epoch : null,
    }
  } catch {
    return null
  }
}

export function matchesPendingTurn(message: TurnWireEvent, pending: TurnPending | null): boolean {
  if (!pending) return false
  if (message.turn_id !== pending.turnId || message.stt_epoch !== pending.sttEpoch) {
    return false
  }
  if (message.type === "turn_ack") return true
  return pending.accepted && message.response_epoch === pending.responseEpoch
}
