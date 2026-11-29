import { afterEach, describe, expect, it, vi } from "vitest"
import {
  createAuthenticatedReviewGateway,
  createFixtureReviewGateway,
  createReviewSubmission,
  unavailableReviewGateway,
} from "./review"

const AGENDA = "s04-b1-agenda"
const KEY = "00000000-0000-4000-8000-000000000001"

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

const receipt = {
  saved: true,
  idempotency_key: KEY,
  word_id: AGENDA,
  rating: "got_it",
  reviewed_at: "2026-11-29T01:06:00Z",
  due_at: "2026-12-02T01:06:00Z",
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe("review submission shape", () => {
  it("generates an idempotency key and never includes a caller-supplied owner id", () => {
    const submission = createReviewSubmission(AGENDA, "again", () => KEY)

    expect(submission).toEqual({
      wordId: AGENDA,
      rating: "again",
      idempotencyKey: KEY,
    })
    expect(Object.keys(submission)).not.toContain("userId")
    expect(Object.keys(submission)).not.toContain("ownerId")
  })

  it("generates a fresh UUID per submission", () => {
    const first = createReviewSubmission(AGENDA, "got_it")
    const second = createReviewSubmission(AGENDA, "got_it")
    expect(first.idempotencyKey).not.toBe(second.idempotencyKey)
  })
})

describe("default and fixture gateways", () => {
  it("does not claim progress was saved when no review service is connected", async () => {
    expect(
      await unavailableReviewGateway.submit(createReviewSubmission(AGENDA, "got_it")),
    ).toEqual({ saved: false, reason: "unavailable" })
    expect(await unavailableReviewGateway.loadProgress([AGENDA])).toEqual([])
    expect(unavailableReviewGateway.mode).toBe("off")
  })

  it("records fixture submissions in memory only and marks them as not persisted", async () => {
    const gateway = createFixtureReviewGateway()
    const result = await gateway.submit(createReviewSubmission(AGENDA, "got_it", () => KEY))

    expect(result).toMatchObject({
      saved: true,
      wordId: AGENDA,
      rating: "got_it",
      idempotencyKey: KEY,
      fixture: true,
    })
    expect(gateway.submissions).toEqual([
      { wordId: AGENDA, rating: "got_it", idempotencyKey: KEY },
    ])
    expect(gateway.mode).toBe("fixture")
    expect(await gateway.loadProgress([AGENDA])).toEqual([])
  })

  it("honours an abort signal without reporting a saved review", async () => {
    const gateway = createFixtureReviewGateway()
    const controller = new AbortController()
    controller.abort()

    expect(
      await gateway.submit(createReviewSubmission(AGENDA, "got_it"), {
        signal: controller.signal,
      }),
    ).toEqual({ saved: false, reason: "cancelled" })
    expect(gateway.submissions).toHaveLength(0)
  })
})

describe("authenticated review gateway", () => {
  it("posts only the contract fields with same-origin credentials and keeps server dates", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(receipt, 201))
    vi.stubGlobal("fetch", fetchMock)

    const result = await createAuthenticatedReviewGateway().submit(
      createReviewSubmission(AGENDA, "got_it", () => KEY),
    )

    expect(result).toEqual({
      saved: true,
      wordId: AGENDA,
      rating: "got_it",
      reviewedAt: receipt.reviewed_at,
      dueAt: receipt.due_at,
      idempotencyKey: KEY,
      fixture: false,
    })
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe("/api/v1/vocabulary/review")
    expect(init.method).toBe("POST")
    expect(init.credentials).toBe("same-origin")
    expect(JSON.parse(String(init.body))).toEqual({
      word_id: AGENDA,
      rating: "got_it",
      idempotency_key: KEY,
    })
    expect(String(init.body)).not.toMatch(/user|owner|subject|account/i)
  })

  it("treats a 200 replay as the same successful receipt", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(receipt, 200)))
    const result = await createAuthenticatedReviewGateway().submit(
      createReviewSubmission(AGENDA, "got_it", () => KEY),
    )
    expect(result.saved).toBe(true)
  })

  it.each([
    [401, "unauthenticated"],
    [409, "conflict"],
    [422, "error"],
    [404, "error"],
    [503, "error"],
  ] as const)("maps HTTP %i to %s without claiming a save", async (status, reason) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "no" }, status)))
    expect(
      await createAuthenticatedReviewGateway().submit(
        createReviewSubmission(AGENDA, "got_it", () => KEY),
      ),
    ).toEqual({ saved: false, reason })
  })

  it("maps network failure and abort distinctly", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")))
    expect(
      await createAuthenticatedReviewGateway().submit(
        createReviewSubmission(AGENDA, "got_it", () => KEY),
      ),
    ).toEqual({ saved: false, reason: "error" })

    const controller = new AbortController()
    controller.abort()
    expect(
      await createAuthenticatedReviewGateway().submit(
        createReviewSubmission(AGENDA, "got_it", () => KEY),
        { signal: controller.signal },
      ),
    ).toEqual({ saved: false, reason: "cancelled" })
  })

  it("refuses a successful-looking response that lacks a server word id or due date", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ saved: true, word_id: AGENDA }, 201)),
    )
    expect(
      await createAuthenticatedReviewGateway().submit(
        createReviewSubmission(AGENDA, "got_it", () => KEY),
      ),
    ).toEqual({ saved: false, reason: "error" })
  })

  it("reads owner-scoped progress and preserves the server word id and due date", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        items: [
          {
            word_id: AGENDA,
            rating: "got_it",
            reviewed_at: receipt.reviewed_at,
            due_at: receipt.due_at,
          },
          { word_id: "s04-b1-confirm", rating: "bad" },
        ],
        total: 2,
      }),
    )
    vi.stubGlobal("fetch", fetchMock)

    const records = await createAuthenticatedReviewGateway().loadProgress([AGENDA, "s04-b1-confirm"])

    expect(records).toEqual([
      {
        wordId: AGENDA,
        rating: "got_it",
        reviewedAt: receipt.reviewed_at,
        dueAt: receipt.due_at,
      },
    ])
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toContain("/api/v1/vocabulary/review?")
    expect(url).toContain("word_ids=s04-b1-agenda%2Cs04-b1-confirm")
    expect(init.credentials).toBe("same-origin")
  })

  it.each([401, 404, 500])("returns no progress for HTTP %i", async (status) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "no" }, status)))
    expect(await createAuthenticatedReviewGateway().loadProgress([AGENDA])).toEqual([])
  })

  it("never writes review data or credentials to browser storage", async () => {
    const setItem = vi.fn()
    vi.stubGlobal("localStorage", { setItem })
    vi.stubGlobal("sessionStorage", { setItem })
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(receipt, 201)))

    await createAuthenticatedReviewGateway().submit(
      createReviewSubmission(AGENDA, "got_it", () => KEY),
    )
    await createAuthenticatedReviewGateway().loadProgress([AGENDA])

    expect(setItem).not.toHaveBeenCalled()
  })
})
