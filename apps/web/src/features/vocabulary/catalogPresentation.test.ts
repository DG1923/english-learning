import { describe, expect, it } from "vitest"
import {
  getOptionalCollocations,
  getOptionalMorphology,
  hasConfirmedUsPronunciation,
} from "./catalogPresentation"
import type { CatalogCard } from "./types"

const CARD: CatalogCard = {
  word_id: "s04-b1-agenda",
  word: "agenda",
  part_of_speech: "noun",
  phonetic: "/əˈdʒendə/",
  meaning: "A structured list of items to discuss during a meeting.",
  example: "Please check the agenda before our Monday team sync begins.",
  topic: "workplace",
  exam_tags: ["TOEIC"],
  cefr_level: "B1",
  tag_label: "curated_practice",
  audio_ref: "/api/v1/vocabulary/catalog/s04-b1-agenda/audio",
  audio: {
    url: "/api/v1/vocabulary/catalog/s04-b1-agenda/audio",
    mime_type: "audio/wav",
    duration_ms: 1900,
    source: "edge_tts:en-US-AriaNeural",
  },
  provenance: {
    source_id: "s04-curated-sample-v1",
    source_name: "English Learning S04 Curated Sample Catalog",
    source_type: "original_curated",
    license: "internal-authored-no-public-license",
    record_ref: "catalog:s04:v1:s04-b1-agenda",
    verified_by: "s04-catalog-maintainer",
  },
}

describe("catalog presentation from real catalog fields", () => {
  it("claims US pronunciation only when the catalog audio source confirms en-US", () => {
    expect(hasConfirmedUsPronunciation("edge_tts:en-US-AriaNeural")).toBe(true)
    expect(hasConfirmedUsPronunciation("edge_tts:en-GB-SoniaNeural")).toBe(false)
    expect(hasConfirmedUsPronunciation("unknown-source")).toBe(false)
  })

  it("omits collocations and morphology that the catalog does not provide", () => {
    expect(getOptionalCollocations(CARD)).toEqual([])
    expect(getOptionalMorphology(CARD)).toBeNull()
  })

  it("presents collocations and morphology when a catalog provides them", () => {
    const enriched = {
      ...CARD,
      collocations: ["ambiguous statement", "remain ambiguous"],
      morphology: "From Latin ambiguus, via ambigere.",
    } as CatalogCard

    expect(getOptionalCollocations(enriched)).toEqual([
      "ambiguous statement",
      "remain ambiguous",
    ])
    expect(getOptionalMorphology(enriched)).toBe(
      "From Latin ambiguus, via ambigere.",
    )
  })
})
