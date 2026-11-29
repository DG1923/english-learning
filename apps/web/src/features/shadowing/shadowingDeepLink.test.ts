import { describe, expect, it } from "vitest"
import { parseShadowingDeepLink, shadowingHref } from "./shadowingDeepLink"

describe("Studio deep links", () => {
  it("normalizes a real video id and a 1-based line", () => {
    expect(parseShadowingDeepLink("?video=6C-xmYnZ_Rc&line=5")).toEqual({
      videoId: "6C-xmYnZ_Rc",
      lineId: "5",
    })
  })

  it("accepts a canonical watch URL in the video parameter", () => {
    expect(
      parseShadowingDeepLink(
        "?video=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DdQw4w9WgXcQ",
      ).videoId,
    ).toBe("dQw4w9WgXcQ")
  })

  it("drops invalid or absent parameters instead of inventing values", () => {
    expect(parseShadowingDeepLink("")).toEqual({ videoId: null, lineId: null })
    expect(parseShadowingDeepLink("?video=short&line=0")).toEqual({
      videoId: null,
      lineId: null,
    })
    expect(parseShadowingDeepLink("?video=6C-xmYnZ_Rc&line=abc")).toEqual({
      videoId: "6C-xmYnZ_Rc",
      lineId: null,
    })
  })

  it("builds a stable resume target", () => {
    expect(shadowingHref("6C-xmYnZ_Rc", "3")).toBe("/shadowing?video=6C-xmYnZ_Rc&line=3")
    expect(shadowingHref("6C-xmYnZ_Rc", null)).toBe("/shadowing?video=6C-xmYnZ_Rc")
  })
})
