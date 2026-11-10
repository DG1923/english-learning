import { describe, expect, it } from "vitest"
import {
  buildExplicitInterrupt, parseExplicitInterruptAck,
  EXPLICIT_INTERRUPT_TOPIC, EXPLICIT_INTERRUPT_ACK_TOPIC,
} from "./explicitInterrupt"

const asBytes = (x: unknown) => new TextEncoder().encode(JSON.stringify(x))
const base = {
  type: "interrupt_ack", status: "processed",
  session_id: "room-a", interrupt_id: "manual_a123456",
}
const parse = (data: Uint8Array, isAgent = true, room = "room-a", id = "manual_a123456") =>
  parseExplicitInterruptAck(data, isAgent, room, id)

describe("FC-03 explicit interruption contract (synthetic L1)", () => {
  it("encodes only a learner control with no microphone/transcript claims", () => {
    expect(EXPLICIT_INTERRUPT_TOPIC).toBe("voice.interrupt.v1")
    expect(EXPLICIT_INTERRUPT_ACK_TOPIC).toBe("voice.interrupt.ack.v1")
    const payload = buildExplicitInterrupt("room-a", "manual_a123456")
    expect(payload).not.toBeNull()
    expect(JSON.parse(new TextDecoder().decode(payload!))).toEqual({
      type: "interrupt_requested", session_id: "room-a",
      interrupt_id: "manual_a123456", source: "explicit_control",
    })
  })

  it("rejects absent room or malformed nonce", () => {
    expect(buildExplicitInterrupt("", "manual_a123456")).toBeNull()
    expect(buildExplicitInterrupt("room-a", "short")).toBeNull()
    expect(buildExplicitInterrupt("room-a", "some bad nonce")).toBeNull()
  })

  it("accepts matched agent completion, not a physical audio success claim", () => {
    expect(parse(asBytes(base))).toEqual(base)
    expect(parse(asBytes({ ...base, status: "physical_audio_stopped" }))).toBeNull()
  })

  it("rejects forged participant, wrong room or nonce", () => {
    const bytes = asBytes(base)
    expect(parse(bytes, false)).toBeNull()
    expect(parse(bytes, true, "other-room")).toBeNull()
    expect(parse(bytes, true, "room-a", "manual_otherid")).toBeNull()
  })

  it("rejects invalid JSON, large packet and unsupported event types", () => {
    expect(parse(new Uint8Array([255]))).toBeNull()
    expect(parse(new Uint8Array(1025))).toBeNull()
    expect(parse(asBytes({ ...base, type: "turn_ack" }))).toBeNull()
    expect(parse(asBytes({ ...base, status: "user_verified" }))).toBeNull()
  })

  it("does not mistake pending admission for cancellation processed", () => {
    const event = parse(asBytes({ ...base, status: "processing" }))
    expect(event?.status).toBe("processing")
    expect(event?.status).not.toBe("processed")
  })
})
