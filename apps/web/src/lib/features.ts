const TRUE_VALUES = new Set(["true", "1"])

/**
 * Vocabulary is an independently releaseable S04 slice. It stays hidden until
 * the deployment explicitly sets VITE_ENABLE_VOCABULARY=true at build time.
 */
export function isVocabularyEnabled(): boolean {
  return TRUE_VALUES.has(import.meta.env.VITE_ENABLE_VOCABULARY ?? "")
}
