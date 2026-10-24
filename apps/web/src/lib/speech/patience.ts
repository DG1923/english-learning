// Client-side patience/timing helpers for the voice coach (Feature 2).
// Server owns the policy (connector words, thresholds, rescue phrases);
// this module implements the mechanical timing decisions.

const CONNECTOR_WORDS = new Set<string>([
  "and",
  "but",
  "so",
  "because",
  "or",
  "if",
  "when",
  "while",
  "although",
  "though",
  "then",
  "also",
  "plus",
  "since",
  "unless",
  "until",
  "as",
  "that",
  "which",
  "who",
  "where",
  "after",
  "before",
  "however",
  "therefore",
  "moreover",
  "furthermore",
  "yet",
  "nor",
  "either",
  "neither",
  "both",
  "to",
  "of",
  "for",
  "with",
  "about",
  "into",
  "onto",
  "from",
  "at",
  "by",
  "in",
  "on",
])

function normalizeWord(word: string): string {
  return word.trim().toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "")
}

export function computePatience(
  lastWord: string,
  interimAgeMs: number,
): "short" | "long" {
  const word = normalizeWord(lastWord)
  if (word.length > 0 && CONNECTOR_WORDS.has(word)) {
    return "long"
  }
  // A trailing connector (handled above) is the primary "long" signal.
  // A very fresh interim result means the speaker is still mid-thought.
  if (interimAgeMs < 800) {
    return "long"
  }
  return "short"
}

// Barge-in: the user started speaking over the coach. We treat a growing
// interim transcript as evidence of barge-in. Supports both a stateful
// single-argument form and an explicit (previous, current) form.
let previousInterim = ""

export function resetBargeIn(): void {
  previousInterim = ""
}

export function isBargeIn(
  interimText: string,
  previousText?: string,
): boolean {
  const current = interimText.trim()
  if (previousText !== undefined) {
    return current.length > previousText.trim().length
  }
  const grew = current.length > previousInterim.length
  previousInterim = current
  return grew
}

export const TRAILING_CONNECTORS = Array.from(CONNECTOR_WORDS)

const patienceModule = {
  computePatience,
  isBargeIn,
  resetBargeIn,
  TRAILING_CONNECTORS,
}

export default patienceModule