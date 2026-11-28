export type ReviewRating = "again" | "got_it"

export interface ReviewSubmission {
  wordId: string
  rating: ReviewRating
  idempotencyKey: string
}

export type ReviewResult =
  | { saved: true }
  | {
      saved: false
      reason: "unavailable" | "unauthenticated" | "cancelled" | "error"
    }

export interface ReviewGateway {
  submit: (
    submission: ReviewSubmission,
    options?: { signal?: AbortSignal },
  ) => Promise<ReviewResult>
}

export type IdFactory = () => string

export function createReviewSubmission(
  wordId: string,
  rating: ReviewRating,
  createId: IdFactory = defaultIdFactory,
): ReviewSubmission {
  return {
    wordId,
    rating,
    idempotencyKey: createId(),
  }
}

/**
 * Product default until #35 ships a verified authenticated review service.
 * It never invents a saved review and never touches browser storage.
 */
export const unavailableReviewGateway: ReviewGateway = {
  async submit() {
    return { saved: false, reason: "unavailable" }
  },
}

export interface FixtureReviewGateway extends ReviewGateway {
  submissions: ReviewSubmission[]
}

/**
 * Isolated fixture for tests and explicit dev demonstrations. It keeps
 * submissions in memory only and disappears when the page reloads.
 */
export function createFixtureReviewGateway(): FixtureReviewGateway {
  const submissions: ReviewSubmission[] = []

  return {
    submissions,
    async submit(submission, options) {
      if (options?.signal?.aborted) {
        return { saved: false, reason: "cancelled" }
      }
      submissions.push(submission)
      return { saved: true }
    },
  }
}

/**
 * The future authenticated adapter implements this same interface and attaches
 * its own credentials to the request. The UI never passes a caller-supplied id.
 */
export function resolveReviewGateway(): ReviewGateway {
  if (
    import.meta.env.DEV &&
    import.meta.env.VITE_VOCABULARY_REVIEW_FIXTURE === "true"
  ) {
    return createFixtureReviewGateway()
  }
  return unavailableReviewGateway
}

function defaultIdFactory(): string {
  return crypto.randomUUID()
}
