export type ReviewRating = "again" | "got_it"

export interface ReviewSubmission {
  wordId: string
  rating: ReviewRating
  idempotencyKey: string
}

/** Server-owned values. The client never computes a due date itself. */
export interface ReviewProgress {
  wordId: string
  rating: ReviewRating
  reviewedAt: string
  dueAt: string
}

export type ReviewFailureReason =
  | "unavailable"
  | "unauthenticated"
  | "cancelled"
  | "error"
  | "conflict"

export interface ReviewReceipt extends ReviewProgress {
  saved: true
  idempotencyKey: string
  /** True only for the explicit dev fixture; never shown as a persisted save. */
  fixture: boolean
}

export type ReviewResult = ReviewReceipt | { saved: false; reason: ReviewFailureReason }

export interface ReviewGateway {
  /** "live" = real same-origin API, "fixture" = dev-only, "off" = default. */
  readonly mode: "live" | "fixture" | "off"
  submit: (
    submission: ReviewSubmission,
    options?: { signal?: AbortSignal },
  ) => Promise<ReviewResult>
  loadProgress: (
    wordIds: string[],
    options?: { signal?: AbortSignal },
  ) => Promise<ReviewProgress[]>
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
 * Product default until an operator enables the review runtime. It never
 * invents a saved review and never touches browser storage.
 */
export const unavailableReviewGateway: ReviewGateway = {
  mode: "off",
  async submit() {
    return { saved: false, reason: "unavailable" }
  },
  async loadProgress() {
    return []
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
    mode: "fixture",
    submissions,
    async submit(submission, options) {
      if (options?.signal?.aborted) {
        return { saved: false, reason: "cancelled" }
      }
      submissions.push(submission)
      return {
        saved: true,
        wordId: submission.wordId,
        rating: submission.rating,
        reviewedAt: new Date().toISOString(),
        dueAt: new Date().toISOString(),
        idempotencyKey: submission.idempotencyKey,
        fixture: true,
      }
    },
    async loadProgress() {
      return []
    },
  }
}

interface ReviewApiReceipt {
  saved?: unknown
  idempotency_key?: unknown
  word_id?: unknown
  rating?: unknown
  reviewed_at?: unknown
  due_at?: unknown
}

interface ProgressApiItem {
  word_id?: unknown
  rating?: unknown
  reviewed_at?: unknown
  due_at?: unknown
}

function isRating(value: unknown): value is ReviewRating {
  return value === "again" || value === "got_it"
}

function isProgress(value: unknown): value is ReviewProgress {
  if (typeof value !== "object" || value === null) return false
  const item = value as ProgressApiItem
  return (
    typeof item.word_id === "string" &&
    isRating(item.rating) &&
    typeof item.reviewed_at === "string" &&
    typeof item.due_at === "string"
  )
}

function toProgress(item: ProgressApiItem): ReviewProgress {
  return {
    wordId: item.word_id as string,
    rating: item.rating as ReviewRating,
    reviewedAt: item.reviewed_at as string,
    dueAt: item.due_at as string,
  }
}

/**
 * Real, same-origin authenticated adapter for the #35/#62 review API.
 * The verified owner comes from the browser's session cookie; no caller-supplied
 * identity field is ever sent, and nothing is persisted in browser storage.
 */
export function createAuthenticatedReviewGateway(): ReviewGateway {
  return {
    mode: "live",

    async submit(submission, options) {
      if (options?.signal?.aborted) {
        return { saved: false, reason: "cancelled" }
      }

      let response: Response
      try {
        response = await fetch("/api/v1/vocabulary/review", {
          method: "POST",
          credentials: "same-origin",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            word_id: submission.wordId,
            rating: submission.rating,
            idempotency_key: submission.idempotencyKey,
          }),
          signal: options?.signal,
        })
      } catch (error: unknown) {
        if (isAbort(error)) return { saved: false, reason: "cancelled" }
        return { saved: false, reason: "error" }
      }

      if (response.status === 401) {
        return { saved: false, reason: "unauthenticated" }
      }
      if (response.status === 409) {
        return { saved: false, reason: "conflict" }
      }
      if (!response.ok) {
        return { saved: false, reason: "error" }
      }

      const body = (await response.json().catch(() => null)) as ReviewApiReceipt | null
      if (
        !body ||
        body.saved !== true ||
        typeof body.word_id !== "string" ||
        !isRating(body.rating) ||
        typeof body.reviewed_at !== "string" ||
        typeof body.due_at !== "string" ||
        typeof body.idempotency_key !== "string"
      ) {
        return { saved: false, reason: "error" }
      }

      return {
        saved: true,
        wordId: body.word_id,
        rating: body.rating,
        reviewedAt: body.reviewed_at,
        dueAt: body.due_at,
        idempotencyKey: body.idempotency_key,
        fixture: false,
      }
    },

    async loadProgress(wordIds, options) {
      if (wordIds.length === 0) return []
      if (options?.signal?.aborted) return []

      const query = new URLSearchParams({
        word_ids: wordIds.join(","),
        limit: String(Math.min(wordIds.length, 50)),
      })
      let response: Response
      try {
        response = await fetch(`/api/v1/vocabulary/review?${query.toString()}`, {
          credentials: "same-origin",
          headers: { Accept: "application/json" },
          signal: options?.signal,
        })
      } catch {
        return []
      }
      if (!response.ok) return []

      const body = (await response.json().catch(() => null)) as
        | { items?: unknown }
        | null
      if (!body || !Array.isArray(body.items)) return []
      return body.items.filter(isProgress).map(toProgress)
    },
  }
}

/**
 * The fixture stays strictly dev/test-only behind an explicit opt-in flag.
 * All production paths use the real adapter; callers decide when to submit
 * based on the verified identity, so a signed-out browser makes no request.
 */
export function resolveReviewGateway(): ReviewGateway {
  if (
    import.meta.env.DEV &&
    import.meta.env.VITE_VOCABULARY_REVIEW_FIXTURE === "true"
  ) {
    return createFixtureReviewGateway()
  }
  return createAuthenticatedReviewGateway()
}

function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError"
}

function defaultIdFactory(): string {
  return crypto.randomUUID()
}
