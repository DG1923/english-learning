const YOUTUBE_ID_RE = /^[\w-]{11}$/

/**
 * Extract a YouTube video id from common URL shapes, or null if invalid.
 */
export function parseYouTubeId(input: string): string | null {
  const trimmed = input.trim()
  if (!trimmed) {
    return null
  }

  if (YOUTUBE_ID_RE.test(trimmed)) {
    return trimmed
  }

  try {
    const url = new URL(trimmed)
    const host = url.hostname.replace(/^www\./, "")

    if (host === "youtu.be") {
      const id = url.pathname.split("/").filter(Boolean)[0] ?? ""
      return YOUTUBE_ID_RE.test(id) ? id : null
    }

    if (host === "youtube.com" || host === "m.youtube.com" || host === "music.youtube.com") {
      if (url.pathname === "/watch") {
        const id = url.searchParams.get("v") ?? ""
        return YOUTUBE_ID_RE.test(id) ? id : null
      }

      const parts = url.pathname.split("/").filter(Boolean)
      if (
        (parts[0] === "embed" || parts[0] === "shorts" || parts[0] === "live") &&
        parts[1]
      ) {
        return YOUTUBE_ID_RE.test(parts[1]) ? parts[1] : null
      }
    }
  } catch {
    return null
  }

  return null
}
