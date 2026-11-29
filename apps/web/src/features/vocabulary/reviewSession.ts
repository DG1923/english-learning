import {
  createReviewSubmission,
  type IdFactory,
  type ReviewProgress,
  type ReviewRating,
  type ReviewSubmission,
} from "./review"

export interface PendingReview {
  submission: ReviewSubmission
  ownerId: string
  status: "in-flight" | "retryable-error"
}

export interface ReviewSessionSnapshot {
  progress: Record<string, ReviewProgress>
  pending: Record<string, PendingReview>
}

export interface ReviewSession {
  readonly ownerId: string | null
  readonly generation: number
  snapshot: () => ReviewSessionSnapshot
  /** Change the verified account. Any change discards all owner-scoped state. */
  setOwner: (ownerId: string | null) => void
  /** Invalidate in-flight work without changing the owner (e.g. sign-out). */
  reset: () => void
  /** Start (or retry the same) command; never reuses a key for a different payload. */
  begin: (wordId: string, rating: ReviewRating) => ReviewSubmission
  /** Commit succeeded: the idempotency key is consumed. */
  settle: (wordId: string) => void
  /** Commit failed: keep the key only for a retryable failure of the same command. */
  fail: (wordId: string, retryable: boolean) => void
  recordProgress: (record: ReviewProgress) => void
  recordProgressList: (records: ReviewProgress[]) => void
}

/**
 * All mutable review state lives in memory and is scoped to one verified
 * owner. A sign-out or account switch clears progress and pending commands and
 * bumps the generation so late responses from the old account are ignored.
 * Nothing here touches browser storage.
 */
export function createReviewSession(createId?: IdFactory): ReviewSession {
  let ownerId: string | null = null
  let generation = 0
  let progress = new Map<string, ReviewProgress>()
  let pending = new Map<string, PendingReview>()

  function resetState() {
    progress = new Map()
    pending = new Map()
    generation += 1
  }

  return {
    get ownerId() {
      return ownerId
    },
    get generation() {
      return generation
    },

    snapshot() {
      return {
        progress: Object.fromEntries(progress),
        pending: Object.fromEntries(pending),
      }
    },

    setOwner(nextOwner) {
      if (nextOwner === ownerId) return
      ownerId = nextOwner
      resetState()
    },

    reset() {
      resetState()
    },

    begin(wordId, rating) {
      const existing = pending.get(wordId)
      if (
        existing &&
        ownerId !== null &&
        existing.ownerId === ownerId &&
        existing.status === "retryable-error" &&
        existing.submission.wordId === wordId &&
        existing.submission.rating === rating
      ) {
        existing.status = "in-flight"
        return existing.submission
      }

      const submission = createReviewSubmission(wordId, rating, createId)
      pending.set(wordId, {
        submission,
        ownerId: ownerId ?? "fixture",
        status: "in-flight",
      })
      return submission
    },

    settle(wordId) {
      pending.delete(wordId)
    },

    fail(wordId, retryable) {
      const entry = pending.get(wordId)
      if (!entry) return
      if (retryable) {
        entry.status = "retryable-error"
        return
      }
      // 401/409/422 cannot be retried with the same key (conflict) or the same
      // account (unauthenticated): drop it so the next attempt gets a fresh key.
      pending.delete(wordId)
    },

    recordProgress(record) {
      progress.set(record.wordId, record)
    },

    recordProgressList(records) {
      for (const record of records) {
        progress.set(record.wordId, record)
      }
    },
  }
}
