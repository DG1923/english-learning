import { buildCatalogQuery, type CatalogFilters } from "./filters"
import type { CatalogPage } from "./types"

export class CatalogApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = "CatalogApiError"
    this.status = status
  }
}

export interface FetchCatalogPageInput {
  filters: CatalogFilters
  offset: number
  limit: number
  signal?: AbortSignal
}

export async function fetchCatalogPage({
  filters,
  offset,
  limit,
  signal,
}: FetchCatalogPageInput): Promise<CatalogPage> {
  const query = buildCatalogQuery(filters, { offset, limit })
  let response: Response

  try {
    response = await fetch(`/api/v1/vocabulary/catalog?${query.toString()}`, {
      signal,
      headers: { Accept: "application/json" },
    })
  } catch (error: unknown) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error
    }
    throw new CatalogApiError(
      0,
      "Could not load vocabulary cards. Check your connection and try again.",
    )
  }

  if (!response.ok) {
    throw new CatalogApiError(
      response.status,
      (await readDetail(response)) ??
        `Could not load vocabulary cards (HTTP ${response.status}).`,
    )
  }

  return (await response.json()) as CatalogPage
}

async function readDetail(response: Response): Promise<string | null> {
  try {
    const body: unknown = await response.json()
    if (
      typeof body === "object" &&
      body !== null &&
      "detail" in body &&
      typeof body.detail === "string" &&
      body.detail.trim().length > 0
    ) {
      return body.detail
    }
  } catch {
    return null
  }
  return null
}
