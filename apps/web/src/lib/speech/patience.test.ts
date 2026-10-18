import { describe, expect, it } from "vitest"
import {
  computePatience,
  isBargeIn,
  resetBargeIn,
} from "./patience"

describe("computePatience", () => {
  it("returns long for trailing connector words", () => {
    expect(computePatience("and", 100)).toBe("long")
    expect(computePatience("but", 100)).toBe("long")
    expect(computePatience("so", 100)).toBe("long")
    expect(computePatience("because", 100)).toBe("long")
  })

  it("returns short for a completed thought", () => {
    expect(computePatience("done", 3000)).toBe("short")
  })
})

describe("isBargeIn", () => {
  it("is true when interim text grows", () => {
    resetBargeIn()
    expect(isBargeIn("hi")).toBe(true)
    expect(isBargeIn("hi there")).toBe(true)
    expect(isBargeIn("hi there")).toBe(false)
  })

  it("supports explicit previous argument", () => {
    expect(isBargeIn("hi there", "hi")).toBe(true)
    expect(isBargeIn("hi", "hi there")).toBe(false)
  })
})