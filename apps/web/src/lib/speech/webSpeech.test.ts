import { afterEach, describe, expect, it, vi } from "vitest"
import {
  isSpeechRecognitionSupported,
  startRecognition,
} from "./webSpeech"

describe("webSpeech capability", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("returns false on Firefox", () => {
    vi.stubGlobal("navigator", { userAgent: "Mozilla/5.0 Firefox/120.0" })
    // no SpeechRecognition constructor present
    expect(isSpeechRecognitionSupported()).toBe(false)
  })

  it("returns true when constructor present on Chrome", () => {
    const ctor = vi.fn()
    vi.stubGlobal("window", { SpeechRecognition: ctor })
    vi.stubGlobal("navigator", {
      userAgent: "Mozilla/5.0 Chrome/120.0",
    })
    expect(isSpeechRecognitionSupported()).toBe(true)
  })

  it("startRecognition calls start and sets lang", () => {
    const instance = {
      start: vi.fn(),
      stop: vi.fn(),
      abort: vi.fn(),
      lang: "",
      interimResults: false,
      continuous: false,
    }
    const ctor = vi.fn(function () {
      return instance
    })
    vi.stubGlobal("window", { webkitSpeechRecognition: ctor })
    vi.stubGlobal("navigator", {
      userAgent: "Mozilla/5.0 Chrome/120.0",
    })
    const onInterim = vi.fn()
    const onFinal = vi.fn()
    const handle = startRecognition("vi-VN", onInterim, onFinal)
    expect(ctor).toHaveBeenCalled()
    expect(instance.start).toHaveBeenCalled()
    expect(instance.lang).toBe("vi-VN")
    expect(instance.interimResults).toBe(true)
    expect(handle).not.toBeNull()
  })
})