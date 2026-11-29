import { afterEach, describe, expect, it, vi } from "vitest"
import { isShadowingLibraryEnabled, isVocabularyEnabled } from "./features"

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

describe("shadowing library feature flag", () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it("is additive and off by default", () => {
    vi.stubEnv("VITE_ENABLE_SHADOWING_LIBRARY", "")
    expect(isShadowingLibraryEnabled()).toBe(false)
  })

  it("turns on only for an explicit true value", () => {
    vi.stubEnv("VITE_ENABLE_SHADOWING_LIBRARY", "true")
    expect(isShadowingLibraryEnabled()).toBe(true)
    vi.stubEnv("VITE_ENABLE_SHADOWING_LIBRARY", "1")
    expect(isShadowingLibraryEnabled()).toBe(true)
    vi.stubEnv("VITE_ENABLE_SHADOWING_LIBRARY", "false")
    expect(isShadowingLibraryEnabled()).toBe(false)
  })
})
