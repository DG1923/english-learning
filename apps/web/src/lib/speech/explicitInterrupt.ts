/** FC-03 learner-explicit interrupt. This is NOT hands-free acoustic detection. */
export const EXPLICIT_INTERRUPT_TOPIC = "voice.interrupt.v1"
export const EXPLICIT_INTERRUPT_ACK_TOPIC = "voice.interrupt.ack.v1"

export type InterruptAckStatus =
  | "accepted"
  | "processing"
  | "processed"
  | "no_active_speech"
  | "failed"
  | "busy"
  | "invalid"
  | "rejected_session"
  | "quota_exceeded"

export type InterruptAck = {
  type: "interrupt_ack"
  status: InterruptAckStatus
  session_id: string
  interrupt_id: string
}

const NONCE_PATTERN = /^[A-Za-z0-9_-]{8,80}$/
const ALLOWED = new Set<InterruptAckStatus>([
  "accepted", "processing", "processed", "no_active_speech",
  "failed", "busy", "invalid", "rejected_session", "quota_exceeded",
])

export function buildExplicitInterrupt(
  sessionId: string,
  interruptId: string,
): Uint8Array | null {
  if (!sessionId || !NONCE_PATTERN.test(interruptId)) return null
  return new TextEncoder().encode(JSON.stringify({
    type: "interrupt_requested",
    session_id: sessionId,
    interrupt_id: interruptId,
    source: "explicit_control",
  }))
}

/** Never trust an ACK from a learner or an unrelated room/request. */
export function parseExplicitInterruptAck(
  payload: Uint8Array,
  senderIsAgent: boolean,
  expectedSessionId: string,
  expectedInterruptId: string,
): InterruptAck | null {
  if (
    !senderIsAgent || !expectedSessionId ||
    !NONCE_PATTERN.test(expectedInterruptId) ||
    !payload.length || payload.length > 1024
  ) return null
  try {
    const data: unknown = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(payload))
    if (!data || typeof data !== "object") return null
    const d = data as Record<string, unknown>
    if (
      d.type !== "interrupt_ack" ||
      d.session_id !== expectedSessionId ||
      d.interrupt_id !== expectedInterruptId ||
      typeof d.status !== "string" ||
      !ALLOWED.has(d.status as InterruptAckStatus)
    ) return null
    // No "physical_audio_stopped" state: local mute and server interrupt ACK
    // are distinct from physical acoustic validation (Gate V).
    return {
      type: "interrupt_ack",
      status: d.status as InterruptAckStatus,
      session_id: expectedSessionId,
      interrupt_id: expectedInterruptId,
    }
  } catch {
    return null
  }
}
