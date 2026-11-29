import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { consumeReturnTarget, rememberReturnTarget } from "./returnTarget"

class MemoryStorage {
  private data = new Map<string, string>()

  getItem(key: string): string | null {
    return this.data.get(key) ?? null
  }

  setItem(key: string, value: string): void {
    this.data.set(key, value)
  }

  removeItem(key: string): void {
    this.data.delete(key)
  }
}

describe("post-login return marker", () => {
  let storage: MemoryStorage

  beforeEach(() => {
    storage = new MemoryStorage()
    vi.stubGlobal("window", { sessionStorage: storage })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("remembers only exact allowlisted local paths", () => {
    rememberReturnTarget("/vocabulary")
    expect(storage.getItem("el_post_login_return")).toBe("/vocabulary")
    rememberReturnTarget("/voice")
    expect(storage.getItem("el_post_login_return")).toBe("/voice")
  })

  it.each(["/shadowing", "/shadowing/library", "/vocabulary/study"])("returns to %s after sign-in", (path) => {
    rememberReturnTarget(path)
    expect(storage.getItem("el_post_login_return")).toBe(path)
    expect(consumeReturnTarget()).toBe(path)
    expect(consumeReturnTarget()).toBeNull()
  })

  it("keeps the fixed safe default and rejects open redirects", () => {
    for (const path of [
      "/",
      "//evil.test",
      "https://evil.test",
      "/vocabulary?next=https://evil.test",
      "/voice#fragment",
      "/admin",
      "//shadowing/library",
      "/shadowing?next=https://evil.test",
      "/shadowing/library?next=https://evil.test",
      "/shadowing/library/extra",
    ]) {
      rememberReturnTarget(path)
      expect(storage.getItem("el_post_login_return")).toBeNull()
    }
  })

  it("is one-time: reading the marker clears it", () => {
    rememberReturnTarget("/vocabulary")
    expect(consumeReturnTarget()).toBe("/vocabulary")
    expect(consumeReturnTarget()).toBeNull()
    expect(storage.getItem("el_post_login_return")).toBeNull()
  })

  it("falls back to the fixed default when storage is unavailable", () => {
    vi.stubGlobal("window", {
      get sessionStorage() {
        throw new Error("storage blocked")
      },
    })
    rememberReturnTarget("/vocabulary")
    expect(consumeReturnTarget()).toBeNull()
  })
})
