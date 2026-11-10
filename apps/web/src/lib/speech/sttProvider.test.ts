import { describe, expect, it, vi } from "vitest"
import {
  CHROME_WEB_SPEECH,
  ChromeWebSpeechProvider,
  type BrowserRecognizer,
} from "./sttProvider"

type ResultEvent = Parameters<NonNullable<BrowserRecognizer["onresult"]>>[0]

class FakeRecognizer implements BrowserRecognizer {
  lang = ""
  interimResults = false
  continuous = false
  maxAlternatives = 0
  onresult: BrowserRecognizer["onresult"] = null
  onerror: BrowserRecognizer["onerror"] = null
  onend: BrowserRecognizer["onend"] = null
  start = vi.fn()
  stop = vi.fn()
  abort = vi.fn()

  emit(items: { text: string; final: boolean }[], startIndex = 0) {
    const results = items.map(({ text, final }) =>
      Object.assign([{ transcript: text }], { isFinal: final }),
    )
    this.onresult?.({ results, resultIndex: startIndex } as ResultEvent)
  }
}

describe("ChromeWebSpeechProvider (FC-02)", () => {
  it("starts one native recognizer in English and emits a single final", () => {
    const native = new FakeRecognizer()
    const provider = new ChromeWebSpeechProvider(() => native)
    const onFinal = vi.fn()
    const started = provider.start({ onFinal })
    expect(started).toEqual({ ok: true, epoch: 1 })
    expect(native.start).toHaveBeenCalledOnce()
    expect(native.lang).toBe("en-US")
    expect(native.continuous).toBe(true)
    expect(native.interimResults).toBe(true)
    native.emit([{ text: "  I visited London. ", final: true }])
    expect(onFinal).toHaveBeenCalledWith({
      source: CHROME_WEB_SPEECH,
      epoch: 1,
      turnId: "chrome:1:0",
      text: "I visited London.",
    })
  })

  it("does not commit interim and does not duplicate repeated final at the same result index", () => {
    const native = new FakeRecognizer()
    const provider = new ChromeWebSpeechProvider(() => native)
    const onFinal = vi.fn()
    const onInterim = vi.fn()
    provider.start({ onFinal, onInterim })
    native.emit([{ text: "I am...", final: false }])
    expect(onFinal).not.toHaveBeenCalled()
    expect(onInterim).toHaveBeenCalledOnce()

    native.emit([{ text: "I am working.", final: true }])
    native.emit([{ text: "I am working.", final: true }])
    expect(onFinal).toHaveBeenCalledTimes(1)

    native.emit([
      { text: "I am working.", final: true },
      { text: "I like my job.", final: true },
    ], 1)
    expect(onFinal).toHaveBeenCalledTimes(2)
    expect(onFinal.mock.calls[1][0].turnId).toBe("chrome:1:1")
  })

  it("rejects old onresult/onend/onerror after aborted restart", () => {
    const first = new FakeRecognizer()
    const second = new FakeRecognizer()
    const recognizers = [first, second]
    const provider = new ChromeWebSpeechProvider(() => recognizers.shift()!)
    const onFinal = vi.fn()
    const onEnd = vi.fn()
    const onError = vi.fn()
    const earlier = provider.start({ onFinal, onEnd, onError })
    const newer = provider.start({ onFinal, onEnd, onError })
    expect(earlier.ok && newer.ok && newer.epoch > earlier.epoch).toBe(true)
    expect(first.abort).toHaveBeenCalledOnce()

    first.emit([{ text: "stale final", final: true }])
    first.onerror?.({ error: "network" })
    first.onend?.()
    expect(onFinal).not.toHaveBeenCalled()
    expect(onError).not.toHaveBeenCalled()
    expect(onEnd).not.toHaveBeenCalled()

    second.emit([{ text: "new final", final: true }])
    expect(onFinal).toHaveBeenCalledOnce()
    expect(onFinal.mock.calls[0][0].epoch).toBe(newer.epoch)
  })

  it("suppresses synchronous stale events from abort", () => {
    const first = new FakeRecognizer()
    const second = new FakeRecognizer()
    first.abort.mockImplementation(() => {
      first.emit([{ text: "echo from aborted recognizer", final: true }])
      first.onend?.()
    })
    const provider = new ChromeWebSpeechProvider(() => first.start.mock.calls.length ? second : first)
    const onFinal = vi.fn()
    const onEnd = vi.fn()
    provider.start({ onFinal, onEnd })
    provider.start({ onFinal, onEnd })
    expect(onFinal).not.toHaveBeenCalled()
    expect(onEnd).not.toHaveBeenCalled()
  })

  it("does not treat unsupported browser as listening", () => {
    const provider = new ChromeWebSpeechProvider()
    // This test runs in Vitest's default Node environment without a DOM.
    expect(provider.isSupported()).toBe(false)
    expect(provider.start({ onFinal: vi.fn() }).ok).toBe(false)
  })

  it("returns start-failed instead of falsely reporting ready", () => {
    const native = new FakeRecognizer()
    native.start.mockImplementation(() => { throw new Error("permission denied") })
    const provider = new ChromeWebSpeechProvider(() => native)
    const result = provider.start({ onFinal: vi.fn() })
    expect(result.ok).toBe(false)
    if (!result.ok) expect(result.error).toBe("start-failed")
    expect(native.abort).toHaveBeenCalledOnce()
  })

  it("reports genuine browser error and end from active epoch", () => {
    const native = new FakeRecognizer()
    const provider = new ChromeWebSpeechProvider(() => native)
    const onError = vi.fn()
    const onEnd = vi.fn()
    provider.start({ onFinal: vi.fn(), onError, onEnd })
    native.onerror?.({ error: "not-allowed" })
    expect(onError).toHaveBeenCalledWith({
      source: CHROME_WEB_SPEECH, epoch: 1, code: "not-allowed",
    })
    native.onend?.()
    native.emit([{ text: "late final", final: true }])
    expect(onEnd).toHaveBeenCalledOnce()
  })

  it("stop does not fabricate a final or close an active epoch", () => {
    const native = new FakeRecognizer()
    const provider = new ChromeWebSpeechProvider(() => native)
    const onFinal = vi.fn()
    provider.start({ onFinal })
    provider.stop()
    expect(native.stop).toHaveBeenCalledOnce()
    native.emit([{ text: "recognized before end", final: true }])
    expect(onFinal).toHaveBeenCalledOnce()
  })

  it("aborting explicitly fences all old events", () => {
    const native = new FakeRecognizer()
    const provider = new ChromeWebSpeechProvider(() => native)
    const onFinal = vi.fn()
    provider.start({ onFinal })
    const previousEpoch = provider.epoch
    provider.abort()
    expect(provider.epoch).toBeGreaterThan(previousEpoch)
    native.emit([{ text: "not a learner turn", final: true }])
    expect(onFinal).not.toHaveBeenCalled()
  })

  it("never replays an old final from a newer index after callback-triggered abort", () => {
    const native = new FakeRecognizer()
    const provider = new ChromeWebSpeechProvider(() => native)
    const onFinal = vi.fn(() => provider.abort())
    provider.start({ onFinal })
    native.emit([
      { text: "first utterance", final: true },
      { text: "stale second utterance", final: true },
    ])
    expect(onFinal).toHaveBeenCalledTimes(1)
  })
})
