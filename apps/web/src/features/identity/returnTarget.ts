/**
 * One-time, non-sensitive post-login return marker.
 *
 * The backend owns a fixed, safe `post_login_path` (default "/"). This module
 * only remembers which allowlisted *local* page the user was on when they
 * started sign-in, so the callback's fixed landing page can hand them back.
 * Nothing sensitive is stored: no learner data, no credentials, no tokens,
 * and no caller-controlled URL (only an exact allowlisted path is accepted).
 */
const STORAGE_KEY = "el_post_login_return"
const ALLOWED_PATHS = new Set(["/voice", "/vocabulary", "/vocabulary/study", "/shadowing", "/shadowing/library"])

export function rememberReturnTarget(pathname: string): void {
  try {
    if (ALLOWED_PATHS.has(pathname)) {
      window.sessionStorage.setItem(STORAGE_KEY, pathname)
    } else {
      // Default pages (and anything unexpected) keep the fixed safe default.
      window.sessionStorage.removeItem(STORAGE_KEY)
    }
  } catch {
    // Storage blocked or unavailable: the fixed default still applies.
  }
}

export function consumeReturnTarget(): string | null {
  try {
    const value = window.sessionStorage.getItem(STORAGE_KEY)
    window.sessionStorage.removeItem(STORAGE_KEY)
    return value && ALLOWED_PATHS.has(value) ? value : null
  } catch {
    return null
  }
}
