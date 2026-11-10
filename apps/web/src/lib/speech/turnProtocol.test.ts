import { describe, expect, it } from "vitest"
import {
  buildTurnProposal, matchesPendingTurn, readTurnWireEvent,
  VOICE_ACK_TOPIC, VOICE_TURN_TOPIC,
} from "./turnProtocol"

const encode = (o: unknown) => new TextEncoder().encode(JSON.stringify(o))
const final = { source: "chrome_web_speech" as const, epoch: 2, turnId: "chrome:2:0", text: "Hi there" }
const accepted = {
  type: "turn_ack", status: "accepted", session_id: "room-1",
  turn_id: "chrome:2:0", stt_epoch: 2, response_epoch: 7,
}

describe("FC-02 LiveKit turn wire protocol", () => {
  it("encodes exactly one Chrome final proposal with an app-level topic", () => {
    expect(VOICE_TURN_TOPIC).toBe("voice.turn.v1")
    expect(VOICE_ACK_TOPIC).toBe("voice.ack.v1")
    const packet = buildTurnProposal("room-1", final)
    expect(packet).not.toBeNull()
    expect(JSON.parse(new TextDecoder().decode(packet!))).toEqual({
      type: "turn_proposed", session_id: "room-1",
      turn_id: "chrome:2:0", stt_epoch: 2,
      source: "chrome_web_speech", text: "Hi there",
    })
  })

  it("rejects empty, overlong and invalid browser proposals", () => {
    expect(buildTurnProposal("", final)).toBeNull()
    expect(buildTurnProposal("room-1", { ...final, text: " " })).toBeNull()
    expect(buildTurnProposal("room-1", { ...final, text: "x".repeat(2001) })).toBeNull()
    expect(buildTurnProposal("room-1", { ...final, turnId: "bad id" })).toBeNull()
    expect(buildTurnProposal("room-1", { ...final, epoch: 0 })).toBeNull()
  })

  it("does not trust packets from other participants or rooms", () => {
    expect(readTurnWireEvent(encode(accepted), false, "room-1")).toBeNull()
    expect(readTurnWireEvent(encode(accepted), true, "room-2")).toBeNull()
    expect(readTurnWireEvent(encode(accepted), true, "room-1")).toMatchObject(accepted)
  })

  it("rejects malformed, unauthorized kinds and invalid identifiers", () => {
    expect(readTurnWireEvent(new Uint8Array([255]), true, "room-1")).toBeNull()
    expect(readTurnWireEvent(encode({ ...accepted, type: "model_confirmed" }), true, "room-1")).toBeNull()
    expect(readTurnWireEvent(encode({ ...accepted, status: "made-up" }), true, "room-1")).toBeNull()
    expect(readTurnWireEvent(encode({ ...accepted, stt_epoch: -1 }), true, "room-1")).toBeNull()
    expect(readTurnWireEvent(encode({ ...accepted, turn_id: "" }), true, "room-1")).toBeNull()
  })

  it("only matches currently pending turn and epoch", () => {
    const pending = {
      turnId: "chrome:2:0", sttEpoch: 2,
      text: "Hi there", accepted: false, responseEpoch: null,
    }
    const ack = readTurnWireEvent(encode(accepted), true, "room-1")!
    expect(matchesPendingTurn(ack, pending)).toBe(true)
    expect(matchesPendingTurn(ack, null)).toBe(false)
    expect(matchesPendingTurn({ ...ack, turn_id: "chrome:2:1" }, pending)).toBe(false)
    expect(matchesPendingTurn({ ...ack, stt_epoch: 1 }, pending)).toBe(false)
  })

  it("does not accept completion before valid ACK or with stale response epoch", () => {
    const complete = readTurnWireEvent(encode({
      ...accepted, type: "turn_complete", status: undefined,
    }), true, "room-1")!
    expect(matchesPendingTurn(complete, {
      turnId: "chrome:2:0", sttEpoch: 2, text: "Hi there",
      accepted: false, responseEpoch: null,
    })).toBe(false)
    expect(matchesPendingTurn(complete, {
      turnId: "chrome:2:0", sttEpoch: 2, text: "Hi there",
      accepted: true, responseEpoch: 5,
    })).toBe(false)
    expect(matchesPendingTurn(complete, {
      turnId: "chrome:2:0", sttEpoch: 2, text: "Hi there",
      accepted: true, responseEpoch: 7,
    })).toBe(true)
  })

  it("rejects a packet larger than the contract boundary", () => {
    expect(readTurnWireEvent(new Uint8Array(8193), true, "room-1")).toBeNull()
  })
})
