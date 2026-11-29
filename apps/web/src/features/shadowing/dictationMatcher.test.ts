import { describe, expect, it } from "vitest"
import { matchDictation, MAX_DICTATION_LENGTH } from "./dictationMatcher"

describe("dictation matching", () => {
  it.each([
    ["I’m here. Don’t go!", "i am here do not go"],
    ["We're going to be ready at 8.", "we are gonna be ready at eight"],
    ["Jean-Luc called 20 people.", "jean luc called twenty people"],
    ["wel\u200bcome back\uFEFF", "welcome back"],
  ])("accepts equivalent words in %s", (expected, input) => {
    expect(matchDictation(expected, input)).toMatchObject({ kind: "checked", correct: true })
  })

  it("keeps ordinary past tense and possessives distinct from contractions", () => {
    expect(matchDictation("We're ready", "were ready")).toMatchObject({ correct: false })
    expect(matchDictation("It is late", "its late")).toMatchObject({ correct: false })
  })

  it("aligns later repeated words after a missing word", () => {
    expect(matchDictation("I think I can", "I I can")).toEqual({
      kind: "checked",
      correct: false,
      words: [{ kind: "matched", text: "i" }, { kind: "missing", mask: "***", hint: "t…" }, { kind: "matched", text: "i" }, { kind: "matched", text: "can" }],
    })
  })

  it("shows a typo hint without exposing the target and detects extra words", () => {
    expect(matchDictation("Definitely go", "definately go now")).toEqual({
      kind: "checked",
      correct: false,
      words: [{ kind: "incorrect", text: "definately", hint: "d…", nearMatch: true }, { kind: "matched", text: "go" }, { kind: "extra", text: "now" }],
    })
  })

  it("rejects empty reference and over-limit input", () => {
    expect(matchDictation("!", "")).toEqual({ kind: "no_reference" })
    expect(matchDictation("Go", "x".repeat(MAX_DICTATION_LENGTH + 1))).toEqual({ kind: "too_long" })
    expect(matchDictation("Go", "x ".repeat(121))).toEqual({ kind: "too_long" })
  })
})
