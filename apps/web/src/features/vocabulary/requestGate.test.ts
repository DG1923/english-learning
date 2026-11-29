import { describe, expect, it } from "vitest"
import { createRequestGate } from "./requestGate"

describe("request gate", () => {
  it("aborts the previous request and marks it stale when a new one starts", () => {
    const gate = createRequestGate()
    const first = gate.begin()
    const second = gate.begin()

    expect(first.signal.aborted).toBe(true)
    expect(first.isCurrent()).toBe(false)
    expect(second.signal.aborted).toBe(false)
    expect(second.isCurrent()).toBe(true)
  })

  it("keeps only the newest request current even without an abort", () => {
    const gate = createRequestGate()
    const first = gate.begin()
    gate.cancel()
    const second = gate.begin()

    expect(first.isCurrent()).toBe(false)
    expect(second.isCurrent()).toBe(true)
  })

  it("invalidates and aborts the active request on cancel", () => {
    const gate = createRequestGate()
    const request = gate.begin()
    gate.cancel()

    expect(request.signal.aborted).toBe(true)
    expect(request.isCurrent()).toBe(false)
  })
})
