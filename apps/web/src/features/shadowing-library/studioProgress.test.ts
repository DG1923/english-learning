import { describe, expect, it } from "vitest"
import { createStudioPersistence, type SelectionOrder } from "./studioProgress"

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason?: unknown) => void
  const promise = new Promise<T>((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

describe("Studio library setup serialization", () => {
  it("persists the earliest click once a delayed save completes, in click order", async () => {
    const saveGate = deferred<void>()
    const events: string[] = []
    const orders: SelectionOrder[] = []
    const persistence = createStudioPersistence({
      save: async () => {
        events.push("save:start")
        await saveGate.promise
        events.push("save:done")
        return true
      },
      record: async (_videoId, sentenceId, order) => {
        events.push(`record:${sentenceId}`)
        orders.push(order)
        return true
      },
      sessionId: () => "fixed-session",
    })

    const setup = persistence.ensureSetup("vid")
    const first = persistence.recordProgress("vid", "2")
    const second = persistence.recordProgress("vid", "9")
    await Promise.resolve()
    // The 404 setup race is only avoided if no progress request starts early.
    expect(events).toEqual(["save:start"])

    saveGate.resolve()
    await Promise.all([setup, first, second])
    expect(events).toEqual([
      "save:start",
      "save:done",
      "record:2",
      "record:9",
    ])
    expect(orders).toEqual([
      { session_id: "fixed-session", sequence: 1 },
      { session_id: "fixed-session", sequence: 2 },
    ])
  })

  it("does not loop or fabricate progress after a genuine save failure", async () => {
    let saves = 0
    const records: string[] = []
    const persistence = createStudioPersistence({
      save: async () => {
        saves += 1
        throw new Error("save failed 500")
      },
      record: async (_videoId, sentenceId) => {
        records.push(sentenceId)
        return true
      },
      sessionId: () => "fixed-session",
    })

    await expect(persistence.ensureSetup("vid")).rejects.toThrow("save failed 500")
    await expect(persistence.recordProgress("vid", "2")).resolves.toBeUndefined()
    await persistence.recordProgress("vid", "9")

    expect(saves).toBe(1)
    expect(records).toEqual([])
  })

  it("re-arms setup for a different video", async () => {
    const saves: string[] = []
    const persistence = createStudioPersistence({
      save: async (videoId) => {
        saves.push(videoId)
        return true
      },
      record: async () => true,
      sessionId: () => "fixed-session",
    })

    await persistence.ensureSetup("a")
    await persistence.ensureSetup("a")
    await persistence.ensureSetup("b")
    expect(saves).toEqual(["a", "b"])
  })
})
