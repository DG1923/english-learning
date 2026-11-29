import { afterEach, describe, expect, it, vi } from "vitest"
import { CatalogApiError, fetchCatalogPage } from "./api"
import { DEFAULT_FILTERS } from "./filters"

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

describe("vocabulary catalog API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("requests the catalog with only the active filters and pagination", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        items: [],
        total: 0,
        limit: 10,
        offset: 0,
        returned: 0,
        has_more: false,
        next_offset: null,
        is_empty: true,
        empty_reason: "no_matching_cards",
        applied_filters: { exam: "TOEIC", cefr: null, topic: null, q: null },
        sort_by: "cefr_level,word,word_id",
        max_limit: 50,
        tag_policy: "curated only",
      }),
    )
    vi.stubGlobal("fetch", fetchMock)
    const controller = new AbortController()

    await fetchCatalogPage({
      filters: { exam: "TOEIC", cefr: "ALL" },
      offset: 0,
      limit: 10,
      signal: controller.signal,
    })

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe("/api/v1/vocabulary/catalog?exam=TOEIC&offset=0&limit=10")
    expect(init.signal).toBe(controller.signal)
  })

  it("omits both filter parameters when filters are cleared", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ items: [] }))
    vi.stubGlobal("fetch", fetchMock)

    await fetchCatalogPage({
      filters: DEFAULT_FILTERS,
      offset: 0,
      limit: 10,
    })

    const [url] = fetchMock.mock.calls[0] as [string]
    expect(url).toBe("/api/v1/vocabulary/catalog?offset=0&limit=10")
  })

  it("surfaces the backend detail message for a failed request", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          { detail: "Catalog is temporarily unavailable.", code: "CATALOG_DOWN" },
          503,
        ),
      ),
    )

    await expect(
      fetchCatalogPage({ filters: DEFAULT_FILTERS, offset: 0, limit: 10 }),
    ).rejects.toMatchObject({
      name: "CatalogApiError",
      status: 503,
      message: "Catalog is temporarily unavailable.",
    })
  })

  it("uses a readable fallback message when the error body is not JSON", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("upstream failed", { status: 502 })),
    )

    const error = await fetchCatalogPage({
      filters: DEFAULT_FILTERS,
      offset: 0,
      limit: 10,
    }).catch((caught: unknown) => caught)

    expect(error).toBeInstanceOf(CatalogApiError)
    expect((error as CatalogApiError).status).toBe(502)
    expect((error as Error).message).toMatch(/could not load vocabulary cards/i)
  })

  it("does not swallow an abort", async () => {
    const abortError = new DOMException("aborted", "AbortError")
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(abortError))

    await expect(
      fetchCatalogPage({ filters: DEFAULT_FILTERS, offset: 0, limit: 10 }),
    ).rejects.toBe(abortError)
  })
})
