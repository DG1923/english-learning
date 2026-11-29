const TRUE_VALUES = new Set(["true", "1"])

/**
 * Vocabulary is an independently releaseable S04 slice. It stays hidden until
 * the deployment explicitly sets VITE_ENABLE_VOCABULARY=true at build time.
 */
export function isVocabularyEnabled(): boolean {
  return TRUE_VALUES.has(import.meta.env.VITE_ENABLE_VOCABULARY ?? "")
}

/**
 * Additive S09 #86 flag. The Shadowing Library route is hidden until the
 * deployment sets VITE_ENABLE_SHADOWING_LIBRARY=true at build time; existing
 * Shadowing routes and flags keep their meaning.
 */
export function isShadowingLibraryEnabled(): boolean {
  return TRUE_VALUES.has(import.meta.env.VITE_ENABLE_SHADOWING_LIBRARY ?? "")
}
