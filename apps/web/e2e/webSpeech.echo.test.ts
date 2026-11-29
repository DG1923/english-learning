// Vitest unit coverage for the LiveKit echo guard. Playwright ignores *.test.ts.
import { afterEach, describe, expect, it, vi } from "vitest"
import {
  shouldDropFinalTranscript,
  startRecognition,
} from "../src/lib/speech/webSpeech"

describe("LiveKit recognition echo guard", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("drops final transcripts while the agent speaks and during the 300ms grace", () => {
    const now = 1_000
    expect(shouldDropFinalTranscript(true, now + 300, now)).toBe(true)
    expect(shouldDropFinalTranscript(false, now + 300, now + 299)).toBe(true)
    expect(shouldDropFinalTranscript(false, now + 300, now + 300)).toBe(false)
  })

  it("filters stale final results without dropping later user speech", () => {
    const instance: any = {
      start: vi.fn(),
      stop: vi.fn(),
      abort: vi.fn(),
    }
    vi.stubGlobal("window", { SpeechRecognition: vi.fn(function () { return instance }) })
    vi.stubGlobal("navigator", { userAgent: "Mozilla/5.0 Chrome/120.0" })
    const onFinal = vi.fn()
    let drop = true
    startRecognition("en-US", vi.fn(), onFinal, { shouldDropFinal: () => drop })
    const finalResult = (text: string) => Object.assign([{ transcript: text }], { isFinal: true })

    instance.onresult({ resultIndex: 0, results: [finalResult("coach echo")] })
    expect(onFinal).not.toHaveBeenCalled()

    drop = false
    instance.onresult({ resultIndex: 0, results: [finalResult("my answer")] })
    expect(onFinal).toHaveBeenCalledOnce()
    expect(onFinal).toHaveBeenCalledWith("my answer")
  })
})
