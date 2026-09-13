import { describe, expect, it } from "vitest"
import { parseYouTubeId } from "./youtube"

describe("parseYouTubeId", () => {
  it("parses watch URL", () => {
    expect(parseYouTubeId("https://www.youtube.com/watch?v=dQw4w9WgXcQ")).toBe(
      "dQw4w9WgXcQ",
    )
  })

  it("parses youtu.be", () => {
    expect(parseYouTubeId("https://youtu.be/dQw4w9WgXcQ")).toBe("dQw4w9WgXcQ")
  })

  it("returns null for garbage", () => {
    expect(parseYouTubeId("not-a-url")).toBeNull()
  })
})
