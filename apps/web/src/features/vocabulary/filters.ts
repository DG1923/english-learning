export type ExamFilter = "ALL" | "TOEIC" | "IELTS"
export type CefrFilter = "ALL" | "B1" | "B2"

export interface CatalogFilters {
  exam: ExamFilter
  cefr: CefrFilter
}

export interface CatalogPageRequest {
  offset: number
  limit: number
}

export const DEFAULT_FILTERS: CatalogFilters = {
  exam: "ALL",
  cefr: "ALL",
}

export function buildCatalogQuery(
  filters: CatalogFilters,
  page: CatalogPageRequest,
): URLSearchParams {
  const query = new URLSearchParams()

  if (filters.exam !== "ALL") {
    query.set("exam", filters.exam)
  }
  if (filters.cefr !== "ALL") {
    query.set("cefr", filters.cefr)
  }

  query.set("offset", String(clamp(Math.trunc(page.offset), 0, 10_000)))
  query.set("limit", String(clamp(Math.trunc(page.limit), 1, 50)))

  return query
}

export function hasActiveFilters(filters: CatalogFilters): boolean {
  return filters.exam !== "ALL" || filters.cefr !== "ALL"
}

function clamp(value: number, min: number, max: number): number {
  if (Number.isNaN(value)) {
    return min
  }
  return Math.min(max, Math.max(min, value))
}
