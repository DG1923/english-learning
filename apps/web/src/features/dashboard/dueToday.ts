import { fetchCatalogPage } from "@/features/vocabulary/api"
import { DEFAULT_FILTERS } from "@/features/vocabulary/filters"

/** The catalog API's bounded page size. */
export const DUE_PAGE_SIZE = 50
/** Hard ceiling on catalog pages walked for one dashboard render. */
export const DUE_MAX_PAGES = 10
export const DUE_MAX_WORDS = DUE_PAGE_SIZE * DUE_MAX_PAGES

/** A typed failure keeps "could not count" distinct from "nothing due". */
export class DashboardDataError extends Error {
  readonly status: number

  constructor(message: string, status = 0) {
    super(message)
    this.name = "DashboardDataError"
    this.status = status
  }
}

export interface DueTodaySummary {
  /** Catalog size, never used as a denominator for review progress. */
  catalogTotal: number
  /** Records this owner actually has, from the real review API. */
  reviewed: number
  /** Records whose server-assigned due instant has elapsed. */
  due: number
}

export interface WordIdCollection {
  wordIds: string[]
  complete: boolean
  total: number
}

/**
 * A card is due when the server-assigned `due_at` instant has passed. Both the
 * due instant and `nowMs` are absolute instants, so this holds in every timezone
 * and is independent of the browser's calendar day and DST. Comparing a due
 * timestamp's local date to "today" would misclassify cards near midnight.
 */
export function isDueAt(dueAt: string, nowMs: number): boolean {
  const due = Date.parse(dueAt)
  return Number.isFinite(due) && due <= nowMs
}

interface ProgressItem {
  wordId: string
  dueAt: string
}

function parseProgressItem(raw: unknown): ProgressItem | null {
  if (typeof raw !== "object" || raw === null) return null
  const item = raw as Record<string, unknown>
  if (
    typeof item.word_id !== "string" ||
    !item.word_id ||
    typeof item.rating !== "string" ||
    typeof item.reviewed_at !== "string" ||
    typeof item.due_at !== "string" ||
    !Number.isFinite(Date.parse(item.due_at))
  ) {
    return null
  }
  return { wordId: item.word_id, dueAt: item.due_at }
}

/**
 * Enumerate stable catalog word IDs with bounded pagination. If the catalog is
 * larger than the cap the result is marked incomplete and the caller must show
 * "unavailable" rather than a partial count.
 */
export async function collectCatalogWordIds(
  signal?: AbortSignal,
): Promise<WordIdCollection> {
  const wordIds: string[] = []
  let offset = 0
  let total = 0
  let hasMore = true

  for (let page = 0; page < DUE_MAX_PAGES && hasMore; page += 1) {
    let response
    try {
      response = await fetchCatalogPage({
        filters: DEFAULT_FILTERS,
        offset,
        limit: DUE_PAGE_SIZE,
        signal,
      })
    } catch (error: unknown) {
      if (error instanceof DOMException && error.name === "AbortError") throw error
      throw new DashboardDataError(
        error instanceof Error ? error.message : "Could not load the vocabulary catalog",
      )
    }
    if (!Array.isArray(response.items) || typeof response.total !== "number") {
      throw new DashboardDataError("Unexpected vocabulary catalog response")
    }
    total = response.total
    for (const card of response.items) {
      if (typeof card?.word_id === "string" && card.word_id) {
        wordIds.push(card.word_id)
      }
    }
    hasMore = response.has_more === true
    const next = response.next_offset
    if (!hasMore || typeof next !== "number" || next <= offset) break
    offset = next
  }

  const complete = !hasMore && total <= DUE_MAX_WORDS
  return { wordIds: wordIds.slice(0, DUE_MAX_WORDS), complete, total }
}

async function fetchProgressChunk(
  wordIds: string[],
  signal?: AbortSignal,
): Promise<unknown[]> {
  const query = new URLSearchParams({
    word_ids: wordIds.join(","),
    limit: String(Math.min(wordIds.length, DUE_PAGE_SIZE)),
  })
  let response: Response
  try {
    response = await fetch(`/api/v1/vocabulary/review?${query.toString()}`, {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
      signal,
    })
  } catch (error: unknown) {
    if (error instanceof DOMException && error.name === "AbortError") throw error
    throw new DashboardDataError("Could not load reviews. Check your connection.")
  }
  if (response.status === 401) {
    throw new DashboardDataError("Sign in to see your reviews", 401)
  }
  if (!response.ok) {
    throw new DashboardDataError(`Could not load reviews (HTTP ${response.status})`, response.status)
  }
  const body = (await response.json().catch(() => null)) as { items?: unknown } | null
  if (!body || !Array.isArray(body.items)) {
    throw new DashboardDataError("Unexpected review response")
  }
  return body.items
}

/**
 * Real "due today" count for the verified cookie owner: enumerate the bounded
 * catalog, read only that owner's review records in ≤50-id chunks, then count
 * the records whose due instant has elapsed. No owner field is ever sent by the
 * caller, and no total sentence/card denominator is invented.
 */
export async function loadDueToday(
  nowMs: number,
  signal?: AbortSignal,
): Promise<DueTodaySummary> {
  const { wordIds, complete, total } = await collectCatalogWordIds(signal)
  if (!complete) {
    throw new DashboardDataError(
      "The vocabulary catalog is too large to count due reviews accurately",
    )
  }

  let reviewed = 0
  let due = 0
  for (let index = 0; index < wordIds.length; index += DUE_PAGE_SIZE) {
    const chunk = wordIds.slice(index, index + DUE_PAGE_SIZE)
    const allowed = new Set(chunk)
    const items = await fetchProgressChunk(chunk, signal)
    for (const raw of items) {
      const parsed = parseProgressItem(raw)
      if (!parsed || !allowed.has(parsed.wordId)) {
        throw new DashboardDataError("Unexpected review record")
      }
      reviewed += 1
      if (isDueAt(parsed.dueAt, nowMs)) due += 1
    }
  }
  return { catalogTotal: total, reviewed, due }
}
