import { describe, expect, it, vi } from "vitest"
import { createReviewSession } from "./reviewSession"

const AGENDA = "s04-b1-agenda"
const CONFIRM = "s04-b1-confirm"
const KEY_A = "00000000-0000-4000-8000-000000000001"

function stubKeys(...keys: string[]) {
  let index = 0
  return () => keys[index++] ?? `generated-${index}`
}

describe("account-scoped review session", () => {
  it("starts empty and clears progress and pending commands on sign-out", () => {
    const session = createReviewSession(stubKeys(KEY_A))
    session.setOwner("own_a")
    const submission = session.begin(AGENDA, "got_it")
    session.recordProgress({
      wordId: AGENDA,
      rating: "got_it",
      reviewedAt: "2026-11-29T01:06:00Z",
      dueAt: "2026-12-02T01:06:00Z",
    })
    expect(session.snapshot().progress[AGENDA]).toBeDefined()
    expect(session.snapshot().pending[AGENDA].submission).toEqual(submission)

    const generation = session.generation
    session.setOwner(null)

    expect(session.ownerId).toBeNull()
    expect(session.generation).toBeGreaterThan(generation)
    expect(session.snapshot()).toEqual({ progress: {}, pending: {} })
  })

  it("discards the previous account's state when the verified account switches", () => {
    const session = createReviewSession(stubKeys(KEY_A))
    session.setOwner("own_a")
    session.begin(AGENDA, "got_it")
    session.recordProgress({
      wordId: AGENDA,
      rating: "got_it",
      reviewedAt: "2026-11-29T01:06:00Z",
      dueAt: "2026-12-02T01:06:00Z",
    })

    session.setOwner("own_b")

    expect(session.ownerId).toBe("own_b")
    expect(session.snapshot()).toEqual({ progress: {}, pending: {} })
  })

  it("reuses the idempotency key only when retrying the same pending command", () => {
    const session = createReviewSession(stubKeys(KEY_A, "second-key", "third-key"))
    session.setOwner("own_a")

    const first = session.begin(AGENDA, "got_it")
    expect(first.idempotencyKey).toBe(KEY_A)
    session.fail(AGENDA, true)
    expect(session.begin(AGENDA, "got_it")).toEqual(first)

    // A different rating for the same word is a different command: fresh key.
    const changed = session.begin(AGENDA, "again")
    expect(changed.idempotencyKey).toBe("second-key")
    session.fail(AGENDA, true)
    expect(session.begin(AGENDA, "again").idempotencyKey).toBe("second-key")

    session.settle(AGENDA)
    expect(session.snapshot().pending[AGENDA]).toBeUndefined()
    expect(session.begin(AGENDA, "again").idempotencyKey).toBe("third-key")
  })

  it("drops a pending key on a non-retryable failure so a conflict cannot reuse it", () => {
    const session = createReviewSession(stubKeys(KEY_A, "fresh-key"))
    session.setOwner("own_a")
    expect(session.begin(AGENDA, "got_it").idempotencyKey).toBe(KEY_A)
    session.fail(AGENDA, false)
    expect(session.snapshot().pending[AGENDA]).toBeUndefined()
    expect(session.begin(AGENDA, "got_it").idempotencyKey).toBe("fresh-key")
  })

  it("stores progress keyed by the server word id, not the clicked card", () => {
    const session = createReviewSession()
    session.setOwner("own_a")
    session.recordProgressList([
      {
        wordId: AGENDA,
        rating: "got_it",
        reviewedAt: "2026-11-29T01:06:00Z",
        dueAt: "2026-12-02T01:06:00Z",
      },
      {
        wordId: CONFIRM,
        rating: "again",
        reviewedAt: "2026-11-29T01:16:00Z",
        dueAt: "2026-11-29T01:26:00Z",
      },
    ])
    expect(Object.keys(session.snapshot().progress).sort()).toEqual([AGENDA, CONFIRM])
    expect(session.snapshot().progress[AGENDA].dueAt).toBe("2026-12-02T01:06:00Z")
  })

  it("never writes to browser storage", () => {
    const setItem = vi.fn()
    vi.stubGlobal("localStorage", { setItem })
    vi.stubGlobal("sessionStorage", { setItem })
    const session = createReviewSession()
    session.setOwner("own_a")
    session.recordProgress({
      wordId: AGENDA,
      rating: "got_it",
      reviewedAt: "2026-11-29T01:06:00Z",
      dueAt: "2026-12-02T01:06:00Z",
    })
    expect(setItem).not.toHaveBeenCalled()
    vi.unstubAllGlobals()
  })
})
