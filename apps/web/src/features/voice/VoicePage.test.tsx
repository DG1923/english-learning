import { describe, expect, it, vi } from "vitest"
import { renderToStaticMarkup } from "react-dom/server"
import { createElement } from "react"
import { VoicePage } from "./VoicePage"
import { MissionBriefing } from "./MissionBriefing"
import { XRayScorecard } from "./XRayScorecard"

describe("MissionBriefing", () => {
  it("renders 3 phrases", () => {
    const html = renderToStaticMarkup(
      createElement(MissionBriefing, {
        briefing: {
          topic: "travel",
          target_phrases: ["hello", "how are you", "nice to meet you"],
        },
      }),
    )
    expect(html).toContain("hello")
    expect(html).toContain("how are you")
    expect(html).toContain("nice to meet you")
  })
})

describe("XRayScorecard", () => {
  it("renders scorecard sections", () => {
    const html = renderToStaticMarkup(
      createElement(XRayScorecard, {
        scorecard: {
          session_id: "s1",
          sentence_upgrades: [{ original: "good", upgraded: "excellent" }],
          grammar_habits: [{ pattern: "x", count: 2, example: "ex" }],
          pronunciation_redflags: [{ word: "good", user_ipa: "gʊd", target_ipa: "ɡʊd" }],
          fluency: { wpm: 120, hesitations: 1, speaking_seconds: 10 },
          target_phrase_hit_rate: 0.5,
        },
      }),
    )
    expect(html).toContain("Sentence upgrades")
    expect(html).toContain("Grammar habits")
    expect(html).toContain("Pronunciation red flags")
    expect(html).toContain("Fluency")
    expect(html).toContain("Target phrase hit rate")
  })
})

describe("VoicePage", () => {
  it("renders without crashing", () => {
    vi.stubGlobal("window", { location: { pathname: "/" }, addEventListener: vi.fn(), removeEventListener: vi.fn() })
    const html = renderToStaticMarkup(createElement(VoicePage))
    expect(html).toContain("Voice Practice")
  })
})

describe("voice contract", () => {
  it("exposes one name per operation", async () => {
    const api = await import("./api")
    expect((api as any).startSession).toBeUndefined()
    expect((api as any).fetchXray).toBeUndefined()
    expect((api as any).endSession).toBeUndefined()
    expect(typeof api.startVoiceSession).toBe("function")
    expect(typeof api.endVoiceSession).toBe("function")
    expect(typeof api.fetchScorecard).toBe("function")
  })
  it("session hook owns transport", async () => {
    const mod = await import("./useVoiceSession")
    expect(typeof mod.useVoiceSession).toBe("function")
    const t = await import("./transport")
    expect(typeof t.WebSocketTransport).toBe("function")
  })
})