import { createElement } from "react"
import { renderToStaticMarkup } from "react-dom/server"
import { describe, expect, it, vi } from "vitest"
import { ShadowingControls } from "./ShadowingControls"
import { ShadowingPage } from "./ShadowingPage"
import { TranscriptPane } from "./TranscriptPane"

describe("TranscriptPane", () => {
  it("renders sentence select button and Dich translate button as siblings without nested buttons", () => {
    const html = renderToStaticMarkup(
      createElement(TranscriptPane, {
        sentences: [
          {
            id: "1",
            en: "Hello world.",
            vi: null,
            startMs: 0,
            endMs: 2500,
          },
          {
            id: "2",
            en: "\u200b \u200b",
            vi: "Cảm ơn bạn đã xem!",
            startMs: 2500,
            endMs: 4000,
          },
        ],
        activeId: "1",
        onSelect: vi.fn(),
        onTranslate: vi.fn(),
        status: "ready",
      }),
    )

    // Ensure no <button> tag opens before the previous <button> closes
    const buttonTokens = [...html.matchAll(/<\/?button\b/g)].map((m) => m[0])
    let depth = 0
    for (const token of buttonTokens) {
      if (token === "<button") {
        depth += 1
        expect(depth).toBeLessThanOrEqual(1)
      } else {
        depth -= 1
      }
    }
    expect(depth).toBe(0)
    expect(html).toContain("Hello world.")
    expect(html).toContain("Dịch")
    expect(html).toContain("Instrumental / non-speech caption")
  })

  it("marks the active sentence with the indigo tint and accent left border", () => {
    const html = renderToStaticMarkup(
      createElement(TranscriptPane, {
        sentences: [
          {
            id: "1",
            en: "Sure thing, would you like that with our house blend?",
            vi: null,
            startMs: 81_000,
            endMs: 88_000,
          },
          {
            id: "2",
            en: "Let's go with the Ethiopian.",
            vi: null,
            startMs: 88_000,
            endMs: 94_000,
          },
        ],
        activeId: "1",
        onSelect: vi.fn(),
        status: "ready",
      }),
    )

    expect(html).toContain('data-active-sentence="true"')
    expect(html).toContain("bg-active-tint")
    expect(html).toContain("border-l-4 border-active")
    // The timestamp is read from the real sentence data, not a design fixture.
    expect(html).toContain("1:21")
  })

  it("renders usable empty-transcript and error states", () => {
    const emptyHtml = renderToStaticMarkup(
      createElement(TranscriptPane, {
        sentences: [],
        activeId: null,
        onSelect: vi.fn(),
        status: "ready",
      }),
    )
    expect(emptyHtml).toContain("No timed sentences available for this video.")

    const errHtml = renderToStaticMarkup(
      createElement(TranscriptPane, {
        sentences: [],
        activeId: null,
        onSelect: vi.fn(),
        onRetry: vi.fn(),
        status: "error",
        errorMessage: "This YouTube video is unavailable or inaccessible.",
      }),
    )
    expect(errHtml).toContain("This YouTube video is unavailable or inaccessible.")
    expect(errHtml).toContain("Retry transcript")
  })
})

describe("ShadowingControls & ShadowingPage", () => {
  it("renders accessible controls and edge disabled states", () => {
    const html = renderToStaticMarkup(
      createElement(ShadowingControls, {
        activeSentence: {
          id: "1",
          en: "First sentence.",
          vi: null,
          startMs: 0,
          endMs: 2000,
        },
        activeIndex: 0,
        totalSentences: 2,
        hasPlayer: true,
        isPlaying: false,
        isLooping: true,
        inGap: false,
        playbackRate: 1.25,
        supportedRates: [0.5, 0.75, 1, 1.25, 1.5, 2],
        onPrevious: vi.fn(),
        onNext: vi.fn(),
        onReplay: vi.fn(),
        onTogglePlay: vi.fn(),
        onToggleLoop: vi.fn(),
        onPlaybackRateChange: vi.fn(),
      }),
    )
    expect(html).toContain("Sentence 1 of 2")
    expect(html).toContain("Stop loop")
    expect(html).toContain('aria-pressed="true"')
    expect(html).toContain("Playback speed")
  })

  it("renders ShadowingPage without crashing", () => {
    const html = renderToStaticMarkup(createElement(ShadowingPage))
    expect(html).toContain("Shadowing")
    expect(html).toContain("Load video")
  })

  it("does not render a fake Record or Hold Space control", () => {
    // Shadowing has no approved microphone/audio-capture scope. The Stitch
    // Record Shadow control is a design fixture and never becomes a live
    // button that pretends to capture audio.
    const html = renderToStaticMarkup(createElement(ShadowingPage))
    expect(html.toLowerCase()).not.toContain("hold space")
    expect(html).not.toContain("Record Shadow")
  })
})
