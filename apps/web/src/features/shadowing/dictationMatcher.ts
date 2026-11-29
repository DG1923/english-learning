import { normalizeCaptionText } from "./playbackSync"

export const MAX_DICTATION_LENGTH = 2_000
const MAX_WORDS = 120

type WordFeedback =
  | { kind: "matched" | "extra"; text: string }
  | { kind: "missing"; mask: string; hint: string }
  | { kind: "incorrect"; text: string; hint: string; nearMatch: boolean }

export type DictationResult =
  | { kind: "too_long" | "no_reference" }
  | { kind: "checked"; correct: boolean; words: WordFeedback[] }

const EXPANSIONS: Readonly<Record<string, string>> = {
  "don't": "do not", dont: "do not", "i'm": "i am", im: "i am",
  "can't": "can not", cannot: "can not", cant: "can not",
  "you're": "you are", "we're": "we are", "didn't": "did not",
  "won't": "will not", gonna: "going to", "8": "eight", "20": "twenty",
}

function wordsOf(value: string): string[] {
  const words = normalizeCaptionText(value).normalize("NFKC").toLowerCase().replace(/[‘’]/g, "'")
    .match(/[\p{L}\p{N}]+(?:'[\p{L}\p{N}]+)*/gu) ?? []
  return words.flatMap((word) => Object.hasOwn(EXPANSIONS, word) ? EXPANSIONS[word].split(" ") : [word])
}

function nearMatch(expected: string, actual: string): boolean {
  const limit = expected.length >= 8 ? 2 : expected.length >= 4 ? 1 : 0
  if (!limit || Math.abs(expected.length - actual.length) > limit || expected.length > 40) return false
  let previous = Array.from({ length: actual.length + 1 }, (_, index) => index)
  for (let i = 1; i <= expected.length; i += 1) {
    const current = [i]
    for (let j = 1; j <= actual.length; j += 1) {
      current[j] = Math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + Number(expected[i - 1] !== actual[j - 1]))
    }
    previous = current
  }
  return previous[actual.length] <= limit
}

export function matchDictation(reference: string, input: string): DictationResult {
  if (Math.max(reference.length, input.length) > MAX_DICTATION_LENGTH) return { kind: "too_long" }
  const expected = wordsOf(reference)
  const actual = wordsOf(input)
  if (!expected.length) return { kind: "no_reference" }
  if (Math.max(expected.length, actual.length) > MAX_WORDS) return { kind: "too_long" }

  // Cost 1 for an edit, with ties favoring an exact word before a substitution.
  const costs = Array.from({ length: expected.length + 1 }, () => new Uint16Array(actual.length + 1))
  for (let i = 0; i <= expected.length; i += 1) costs[i][0] = i
  for (let j = 0; j <= actual.length; j += 1) costs[0][j] = j
  for (let i = 1; i <= expected.length; i += 1) {
    for (let j = 1; j <= actual.length; j += 1) {
      costs[i][j] = Math.min(costs[i - 1][j] + 1, costs[i][j - 1] + 1, costs[i - 1][j - 1] + Number(expected[i - 1] !== actual[j - 1]))
    }
  }

  const words: WordFeedback[] = []
  let i = expected.length
  let j = actual.length
  while (i > 0 || j > 0) {
    const target = expected[i - 1]
    const answer = actual[j - 1]
    if (i && j && target === answer) {
      words.push({ kind: "matched", text: answer })
      i -= 1
      j -= 1
    } else if (i && j && costs[i][j] === costs[i - 1][j - 1] + 1) {
      words.push({ kind: "incorrect", text: answer, hint: `${target[0]}…`, nearMatch: nearMatch(target, answer) })
      i -= 1
      j -= 1
    } else if (i && costs[i][j] === costs[i - 1][j] + 1) {
      words.push({ kind: "missing", mask: "***", hint: `${target[0]}…` })
      i -= 1
    } else {
      words.push({ kind: "extra", text: answer })
      j -= 1
    }
  }
  return { kind: "checked", correct: costs[expected.length][actual.length] === 0, words: words.reverse() }
}
