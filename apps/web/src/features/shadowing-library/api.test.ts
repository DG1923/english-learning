import { afterEach, describe, expect, it, vi } from "vitest"
import {
  LibraryApiError,
  fetchSavedVideos,
  recordLineProgress,
  saveSavedVideo,
} from "./api"

afterEach(() => {
  vi.unstubAllGlobals()
})

function fetchMock(response: Response) {
  const fetch = vi.fn().mockResolvedValue(response)
  vi.stubGlobal("fetch", fetch)
  return fetch
}

describe("shadowing library API", () => {
  it("lists saved videos from the owner-scoped endpoint", async () => {
    const body = {
      items: [
        {
          video_id: "6C-xmYnZ_Rc",
          saved_at: "2026-11-29T00:00:00Z",
          lines_practiced: 2,
          last_line_id: "5",
        },
      ],
      total: 1,
    }
    const fetch = fetchMock(new Response(JSON.stringify(body), { status: 200 }))
    expect(await fetchSavedVideos()).toEqual(body)
    expect(fetch).toHaveBeenCalledWith("/api/v1/shadowing/saved-videos", {
      credentials: "same-origin",
      signal: undefined,
    })
  })

  it("reports retry status without losing the canonical id", async () => {
    const fetch = fetchMock(new Response("{}", { status: 200 }))
    expect(await saveSavedVideo("6C-xmYnZ_Rc")).toBe(false)
    expect(fetch.mock.calls[0][0]).toBe("/api/v1/shadowing/saved-videos/6C-xmYnZ_Rc")
    expect(fetch.mock.calls[0][1].method).toBe("PUT")

    fetchMock(new Response("{}", { status: 201 }))
    expect(await recordLineProgress("6C-xmYnZ_Rc", "5")).toBe(true)
  })

  it("sends an additive per-session intent token with line progress", async () => {
    const fetch = fetchMock(new Response("{}", { status: 201 }))
    expect(
      await recordLineProgress("6C-xmYnZ_Rc", "9", {
        session_id: "sess-1",
        sequence: 2,
      }),
    ).toBe(true)
    expect(fetch.mock.calls[0][1].body).toEqual(
      JSON.stringify({ session_id: "sess-1", sequence: 2 }),
    )
    expect(fetch.mock.calls[0][1].credentials).toBe("same-origin")
  })

  it("keeps the legacy empty body when no intent token is supplied", async () => {
    const fetch = fetchMock(new Response("{}", { status: 200 }))
    expect(await recordLineProgress("6C-xmYnZ_Rc", "2")).toBe(false)
    expect(fetch.mock.calls[0][1].body).toBe("{}")
  })

  it("maps failures to a typed error", async () => {
    fetchMock(
      new Response(JSON.stringify({ detail: "video is not saved for this account" }), {
        status: 404,
      }),
    )
    await expect(recordLineProgress("6C-xmYnZ_Rc", "1")).rejects.toMatchObject({
      name: "LibraryApiError",
      status: 404,
      message: "video is not saved for this account",
    })
    expect(LibraryApiError).toBeDefined()
  })
})
