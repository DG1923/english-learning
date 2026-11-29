import type { CatalogCard } from "./types"

/**
 * Optional enrichment fields. The current S04 catalog contract does not emit
 * them, so the UI never renders collocations or morphology until a real catalog
 * response contains them.
 */
type CatalogCardWithOptionalExtras = CatalogCard & {
  collocations?: unknown
  morphology?: unknown
}

/**
 * The catalog audio source is the only authority for an accent claim. A US
 * label is shown only when that source names an en-US voice.
 */
export function hasConfirmedUsPronunciation(audioSource: string): boolean {
  return /(?:^|[^a-z])en[-_]us(?:$|[^a-z])/i.test(audioSource)
}

export function getOptionalCollocations(card: CatalogCard): string[] {
  const value = (card as CatalogCardWithOptionalExtras).collocations
  if (!Array.isArray(value)) {
    return []
  }
  return value.filter(
    (item): item is string =>
      typeof item === "string" && item.trim().length > 0,
  )
}

export function getOptionalMorphology(card: CatalogCard): string | null {
  const value = (card as CatalogCardWithOptionalExtras).morphology
  return typeof value === "string" && value.trim().length > 0 ? value : null
}
