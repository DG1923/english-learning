import { afterEach, describe, expect, it, vi } from "vitest"
import { isVocabularyEnabled } from "./features"

describe("vocabulary feature flag", () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it("is off by default", () => {
    vi.stubEnv("VITE_ENABLE_VOCABULARY", "")
    expect(isVocabularyEnabled()).toBe(false)
  })

  it("turns on only for an explicit true value", () => {
    vi.stubEnv("VITE_ENABLE_VOCABULARY", "true")
    expect(isVocabularyEnabled()).toBe(true)

    vi.stubEnv("VITE_ENABLE_VOCABULARY", "1")
    expect(isVocabularyEnabled()).toBe(true)

    vi.stubEnv("VITE_ENABLE_VOCABULARY", "false")
    expect(isVocabularyEnabled()).toBe(false)
  })
})
