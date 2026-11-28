import { afterEach, describe, expect, it, vi } from "vitest"
import { fetchTranscript, translateSentence } from "./api"

describe("shadowing API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("requests /api/v1/videos/:id/transcript and returns transcript payload", async () => {
    const payload = {
      video_id: "dQw4w9WgXcQ",
      sentences: [
        { id: "1", en: "Hello.", vi: null, startMs: 0, endMs: 1200 },
      ],
    }
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(payload), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    )
    vi.stubGlobal("fetch", fetchMock)

    const result = await fetchTranscript("dQw4w9WgXcQ")
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/videos/dQw4w9WgXcQ/transcript",
    )
    expect(result).toEqual(payload)
  })

  it.each([
    {
      status: 404,
      body: {
        detail: "This YouTube video is unavailable or inaccessible.",
        code: "VIDEO_UNAVAILABLE",
      },
    },
    {
      status: 404,
      body: {
        detail: "No usable English captions were found for this video.",
        code: "NO_ENGLISH_CAPTIONS",
      },
    },
    {
      status: 502,
      body: {
        detail:
          "Could not fetch captions from YouTube right now. Please try again later.",
        code: "TRANSCRIPT_PROVIDER_ERROR",
      },
    },
  ])("surfaces detail message for HTTP $status ($body.code)", async ({ status, body }) => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(body), {
          status,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    )

    await expect(fetchTranscript("00000000000")).rejects.toThrow(body.detail)
  })

  it("posts translations to /api/v1/translate", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ vi: "Xin chào." }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    )
    vi.stubGlobal("fetch", fetchMock)

    const result = await translateSentence({
      text: "Hello.",
      videoId: "dQw4w9WgXcQ",
      sentenceId: "1",
    })
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/translate",
      expect.objectContaining({ method: "POST" }),
    )
    expect(result).toEqual({ vi: "Xin chào." })
  })
})
