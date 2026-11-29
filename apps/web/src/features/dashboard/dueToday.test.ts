/// <reference types="node" />
import { afterEach, describe, expect, it, vi } from "vitest"
import {
  DUE_MAX_WORDS,
  DUE_PAGE_SIZE,
  DashboardDataError,
  collectCatalogWordIds,
  isDueAt,
  loadDueToday,
} from "./dueToday"

const NOW = Date.parse("2026-11-29T12:00:00Z")

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function catalogPage(
  wordIds: string[],
  options: {
    total?: number
    offset?: number
    hasMore?: boolean
    nextOffset?: number | null
  } = {},
) {
  return {
    items: wordIds.map((word_id) => ({ word_id })),
    total: options.total ?? wordIds.length,
    limit: DUE_PAGE_SIZE,
    offset: options.offset ?? 0,
    returned: wordIds.length,
    has_more: options.hasMore ?? false,
    next_offset: options.nextOffset ?? null,
    is_empty: wordIds.length === 0,
    empty_reason: null,
    applied_filters: { exam: null, cefr: null, topic: null, q: null },
    sort_by: "word",
    max_limit: DUE_PAGE_SIZE,
    tag_policy: "curated",
  }
}

function progress(wordId: string, dueAt: string) {
  return {
    word_id: wordId,
    rating: "got_it",
    reviewed_at: "2026-11-26T12:00:00Z",
    due_at: dueAt,
  }
}

function stubFetch(handler: (url: string, init?: RequestInit) => Response) {
  const calls: Array<{ url: string; init?: RequestInit }> = []
  vi.stubGlobal("fetch", (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    calls.push({ url, init })
    return Promise.resolve(handler(url, init))
  })
  return calls
}

function query(url: string): URLSearchParams {
  return new URL(url, "https://local.test").searchParams
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe("due-at instant handling", () => {
  it("counts an elapsed due instant and not a future one", () => {
    expect(isDueAt("2026-11-29T11:59:59Z", NOW)).toBe(true)
    expect(isDueAt("2026-11-29T12:00:00Z", NOW)).toBe(true)
    expect(isDueAt("2026-11-29T12:00:01Z", NOW)).toBe(false)
  })

  it("is an absolute-instant comparison, independent of the browser calendar", () => {
    // 19:00 in UTC+7 is 12:00 UTC: the same instant must get the same answer.
    expect(isDueAt("2026-11-29T19:00:00+07:00", NOW)).toBe(true)
    expect(isDueAt("2026-11-29T05:00:00-07:00", NOW)).toBe(true)
    expect(isDueAt("not-a-date", NOW)).toBe(false)
  })
})

describe("bounded catalog enumeration", () => {
  it("reads a single bounded page and reports a complete result", async () => {
    stubFetch(() => jsonResponse(catalogPage(["a", "b", "c"], { total: 3 })))
    const result = await collectCatalogWordIds()
    expect(result).toEqual({ wordIds: ["a", "b", "c"], complete: true, total: 3 })
  })

  it("follows next_offset across pages", async () => {
    const calls = stubFetch((url) => {
      const offset = Number(query(url).get("offset") ?? 0)
      if (offset === 0) {
        return jsonResponse(
          catalogPage(["a", "b"], { total: 4, offset: 0, hasMore: true, nextOffset: 2 }),
        )
      }
      return jsonResponse(catalogPage(["c", "d"], { total: 4, offset: 2 }))
    })
    const result = await collectCatalogWordIds()
    expect(result.wordIds).toEqual(["a", "b", "c", "d"])
    expect(result.complete).toBe(true)
    expect(calls).toHaveLength(2)
    for (const call of calls) {
      expect(query(call.url).get("limit")).toBe(String(DUE_PAGE_SIZE))
    }
  })

  it("marks an over-cap catalog incomplete instead of returning a partial count", async () => {
    stubFetch((url) => {
      const offset = Number(query(url).get("offset") ?? 0)
      const ids = Array.from({ length: DUE_PAGE_SIZE }, (_, i) => `w-${offset + i}`)
      return jsonResponse(
        catalogPage(ids, {
          total: DUE_MAX_WORDS + 1,
          offset,
          hasMore: true,
          nextOffset: offset + DUE_PAGE_SIZE,
        }),
      )
    })
    const result = await collectCatalogWordIds()
    expect(result.complete).toBe(false)
    expect(result.wordIds).toHaveLength(DUE_MAX_WORDS)
  })

  it("translates a failed catalog response into a typed error", async () => {
    stubFetch(() => jsonResponse({ detail: "down" }, 503))
    await expect(collectCatalogWordIds()).rejects.toBeInstanceOf(DashboardDataError)
  })
})

describe("due-today summary", () => {
  it("counts only elapsed due instants from this owner's review response", async () => {
    const calls = stubFetch((url) => {
      if (url.includes("/vocabulary/catalog")) {
        return jsonResponse(catalogPage(["a", "b", "c"], { total: 3 }))
      }
      return jsonResponse({
        items: [
          progress("a", "2026-11-29T09:00:00Z"),
          progress("b", "2026-12-02T12:00:00Z"),
        ],
        total: 2,
      })
    })

    const summary = await loadDueToday(NOW)
    expect(summary).toEqual({ catalogTotal: 3, reviewed: 2, due: 1 })

    const reviewCall = calls.find((call) => call.url.includes("/vocabulary/review"))
    expect(reviewCall).toBeDefined()
    const params = query(reviewCall!.url)
    expect(params.get("word_ids")).toBe("a,b,c")
    expect(params.get("limit")).toBe("3")
    expect(reviewCall!.init?.credentials).toBe("same-origin")
    for (const forbidden of ["user_id", "owner", "subject", "account_id"]) {
      expect(params.has(forbidden)).toBe(false)
    }
  })

  it("chunks review lookups at the documented 50-id ceiling", async () => {
    const ids = Array.from({ length: 120 }, (_, i) => `w${i}`)
    const calls = stubFetch((url) => {
      if (url.includes("/vocabulary/catalog")) {
        const offset = Number(query(url).get("offset") ?? 0)
        if (offset === 0) {
          return jsonResponse(catalogPage(ids.slice(0, 50), { total: 120, hasMore: true, nextOffset: 50 }))
        }
        if (offset === 50) {
          return jsonResponse(
            catalogPage(ids.slice(50, 100), { total: 120, offset: 50, hasMore: true, nextOffset: 100 }),
          )
        }
        return jsonResponse(catalogPage(ids.slice(100), { total: 120, offset: 100 }))
      }
      return jsonResponse({ items: [], total: 0 })
    })

    await loadDueToday(NOW)
    const reviewCalls = calls.filter((call) => call.url.includes("/vocabulary/review"))
    expect(reviewCalls).toHaveLength(3)
    expect(reviewCalls.map((call) => query(call.url).get("limit"))).toEqual(["50", "50", "20"])
  })

  it("returns a real zero count for an empty catalog", async () => {
    stubFetch(() => jsonResponse(catalogPage([], { total: 0 })))
    await expect(loadDueToday(NOW)).resolves.toEqual({
      catalogTotal: 0,
      reviewed: 0,
      due: 0,
    })
  })

  it("refuses to guess when review data is malformed or unauthorized", async () => {
    stubFetch((url) => {
      if (url.includes("/vocabulary/catalog")) {
        return jsonResponse(catalogPage(["a"], { total: 1 }))
      }
      return jsonResponse({ detail: "no" }, 401)
    })
    await expect(loadDueToday(NOW)).rejects.toBeInstanceOf(DashboardDataError)

    stubFetch((url) => {
      if (url.includes("/vocabulary/catalog")) {
        return jsonResponse(catalogPage(["a"], { total: 1 }))
      }
      return jsonResponse({ items: [{ word_id: "a", due_at: "broken" }], total: 1 })
    })
    await expect(loadDueToday(NOW)).rejects.toBeInstanceOf(DashboardDataError)
  })
})
