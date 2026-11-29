import { afterEach, describe, expect, it, vi } from "vitest"
import {
  beaconEndVoiceSession,
  clearVoiceOwnerToken,
  endVoiceSession,
  getVoiceDocumentLease,
  getVoiceOwnerToken,
  resumeVoiceSession,
  setVoiceDocumentLease,
  setVoiceOwnerToken,
  startVoiceSession,
  voiceSessionHeartbeat,
  watchVoiceTabOwnership,
} from "./api"

function installWindow() {
  const values = new Map<string, string>()
  vi.stubGlobal("window", {
    sessionStorage: {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => void values.set(key, value),
      removeItem: (key: string) => void values.delete(key),
    },
  })
  return values
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

describe("voice session #87 document lease", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    clearVoiceOwnerToken()
  })

  it("sends owner + memory-only doc lease and stores the server grant in memory", async () => {
    const storage = installWindow()
    setVoiceOwnerToken("tab-a")
    setVoiceDocumentLease("doc-a")
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        session_id: "s1",
        owner_token: "tab-a",
        doc_lease: "doc-granted",
        briefing: { topic: "travel" },
      }),
    )
    vi.stubGlobal("fetch", fetchMock)

    const result = await startVoiceSession({ user_id: "u", topic_id: "travel" })
    expect(result.session_id).toBe("s1")
    expect(result.doc_lease).toBe("doc-granted")
    expect(getVoiceDocumentLease()).toBe("doc-granted")
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toMatchObject({
      owner_token: "tab-a",
      doc_lease: "doc-a",
    })
    // A copied tab must never find the destructive lease in sessionStorage.
    expect([...storage.values()]).not.toContain("doc-granted")
    expect([...storage.values()]).not.toContain("doc-a")
  })

  it("end request and pagehide beacon both carry owner + document lease", async () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    setVoiceDocumentLease("doc-a")
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ended: true }))
    vi.stubGlobal("fetch", fetchMock)
    await endVoiceSession("s1")
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      owner_token: "tab-a",
      doc_lease: "doc-a",
    })

    const beacon = vi.fn()
    vi.stubGlobal("navigator", { sendBeacon: beacon })
    beaconEndVoiceSession("s1")
    expect(beacon.mock.calls[0][0]).toBe("/api/voice/sessions/s1/end")
    const payload = beacon.mock.calls[0][1] as Blob
    expect(payload.type).toBe("application/json")
    expect(await payload.text()).toBe('{"owner_token":"tab-a","doc_lease":"doc-a"}')
  })

  it("does not send a beacon when this document has no lease", () => {
    installWindow()
    setVoiceOwnerToken("copied-owner")
    clearVoiceOwnerToken() // also clears the memory-only lease
    const beacon = vi.fn()
    vi.stubGlobal("navigator", { sendBeacon: beacon })
    beaconEndVoiceSession("s1", "copied-owner")
    expect(beacon).not.toHaveBeenCalled()
  })

  it("resume sends only the owner token and installs the new document lease", async () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    setVoiceDocumentLease("")
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ session_id: "s1", owner_token: "tab-a", doc_lease: "doc-resumed" }),
    )
    vi.stubGlobal("fetch", fetchMock)

    const result = await resumeVoiceSession("tab-a")
    expect(result.session_id).toBe("s1")
    expect(result.doc_lease).toBe("doc-resumed")
    expect(getVoiceDocumentLease()).toBe("doc-resumed")
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ owner_token: "tab-a" })
  })

  it("heartbeat reports the authoritative active state", async () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    setVoiceDocumentLease("doc-a")
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ active: false })),
    )
    expect(await voiceSessionHeartbeat("s1")).toEqual({ active: false })
  })

  it("duplicate-tab feedback fires when another live document answers a claim", () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    setVoiceDocumentLease("") // duplicate: no memory lease
    class FakeChannel {
      onmessage: ((event: { data: any }) => void) | null = null
      postMessage() {
        this.onmessage?.({
          data: { type: "owner", owner: "tab-a", instance: "original-instance" },
        })
      }
      close() {}
    }
    vi.stubGlobal("BroadcastChannel", FakeChannel)
    const onDuplicate = vi.fn()
    const stop = watchVoiceTabOwnership("tab-a", onDuplicate)
    expect(onDuplicate).toHaveBeenCalledTimes(1)
    stop()
  })

  it("is inert when storage and BroadcastChannel are unavailable", () => {
    vi.stubGlobal("window", undefined)
    vi.stubGlobal("BroadcastChannel", undefined)
    expect(getVoiceOwnerToken()).toBe("")
    expect(() => setVoiceOwnerToken("tab-a")).not.toThrow()
    expect(watchVoiceTabOwnership("tab-a", () => {})()).toBeUndefined()
  })
})
