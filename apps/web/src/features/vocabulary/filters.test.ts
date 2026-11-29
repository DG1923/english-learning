import { describe, expect, it } from "vitest"
import {
  buildCatalogQuery,
  DEFAULT_FILTERS,
  hasActiveFilters,
  type CatalogFilters,
} from "./filters"

describe("catalog filters", () => {
  it("omits an unset CEFR filter so exam filtering stays independent", () => {
    const query = buildCatalogQuery(
      { exam: "TOEIC", cefr: "ALL" },
      { offset: 0, limit: 10 },
    )

    expect(query.get("exam")).toBe("TOEIC")
    expect(query.has("cefr")).toBe(false)
    expect(query.get("offset")).toBe("0")
    expect(query.get("limit")).toBe("10")
  })

  it("omits an unset exam filter so CEFR filtering stays independent", () => {
    const query = buildCatalogQuery(
      { exam: "ALL", cefr: "B1" },
      { offset: 0, limit: 10 },
    )

    expect(query.has("exam")).toBe(false)
    expect(query.get("cefr")).toBe("B1")
  })

  it("combines exam and CEFR without inventing a value", () => {
    const query = buildCatalogQuery(
      { exam: "IELTS", cefr: "B2" },
      { offset: 10, limit: 5 },
    )

    expect(query.get("exam")).toBe("IELTS")
    expect(query.get("cefr")).toBe("B2")
    expect(query.get("offset")).toBe("10")
    expect(query.get("limit")).toBe("5")
  })

  it("does not send filter parameters when both filters are unset", () => {
    const query = buildCatalogQuery(DEFAULT_FILTERS, { offset: 0, limit: 10 })

    expect(query.has("exam")).toBe(false)
    expect(query.has("cefr")).toBe(false)
  })

  it("reports whether any filter is active", () => {
    expect(hasActiveFilters(DEFAULT_FILTERS)).toBe(false)
    expect(hasActiveFilters({ exam: "TOEIC", cefr: "ALL" })).toBe(true)
    expect(hasActiveFilters({ exam: "ALL", cefr: "B2" })).toBe(true)
  })

  it("clamps pagination values into the contract bounds", () => {
    const query = buildCatalogQuery(DEFAULT_FILTERS as CatalogFilters, {
      offset: -4,
      limit: 500,
    })

    expect(query.get("offset")).toBe("0")
    expect(query.get("limit")).toBe("50")
  })
})
