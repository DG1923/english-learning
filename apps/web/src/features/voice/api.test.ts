import { afterEach, describe, expect, it, vi } from "vitest"
import {
  beaconEndVoiceSession,
  endVoiceSession,
  getVoiceOwnerToken,
  setVoiceOwnerToken,
  startVoiceSession,
} from "./api"

function installWindow() {
  const values = new Map<string, string>()
  vi.stubGlobal("window", {
    sessionStorage: {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => void values.set(key, value),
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

describe("legacy voice session owner capability (#87)", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("start presents the tab capability and stores the server-granted one", async () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ session_id: "s1", owner_token: "server-a", briefing: { topic: "travel" } }),
    )
    vi.stubGlobal("fetch", fetchMock)

    const result = await startVoiceSession({ user_id: "u", topic_id: "travel" })
    expect(result.session_id).toBe("s1")
    expect(result.owner_token).toBe("server-a")
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toMatchObject({
      user_id: "u",
      topic_id: "travel",
      owner_token: "tab-a",
    })
    expect(getVoiceOwnerToken()).toBe("server-a")
  })

  it("end request and pagehide beacon both carry the capability", async () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ended: true }))
    vi.stubGlobal("fetch", fetchMock)
    await endVoiceSession("s1")
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ owner_token: "tab-a" })

    const beacon = vi.fn()
    vi.stubGlobal("navigator", { sendBeacon: beacon })
    beaconEndVoiceSession("s1")
    expect(beacon.mock.calls[0][0]).toBe("/api/voice/sessions/s1/end")
    const payload = beacon.mock.calls[0][1] as Blob
    expect(payload.type).toBe("application/json")
    expect(await payload.text()).toBe('{"owner_token":"tab-a"}')
  })

  it("keeps the presented token when a legacy response omits one", async () => {
    installWindow()
    setVoiceOwnerToken("tab-a")
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ session_id: "s1" })))

    const result = await startVoiceSession({ user_id: "u" })
    expect(result.owner_token).toBe("tab-a")
    expect(getVoiceOwnerToken()).toBe("tab-a")
  })

  it("is inert when storage is unavailable", () => {
    vi.stubGlobal("window", undefined)
    expect(getVoiceOwnerToken()).toBe("")
    expect(() => setVoiceOwnerToken("tab-a")).not.toThrow()
  })
})
