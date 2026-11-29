import { parseYouTubeId } from "@/lib/youtube"

export type ShadowingDeepLink = {
  videoId: string | null
  lineId: string | null
}

const LINE_ID_RE = /^[1-9]\d{0,5}$/

/**
 * Read a Studio deep link without inventing a video or line. The video half
 * reuses the same validated parser as the Studio's URL field.
 */
export function parseShadowingDeepLink(search: string | undefined): ShadowingDeepLink {
  const params = new URLSearchParams(search ?? "")
  const videoId = parseYouTubeId(params.get("video") ?? "")
  const rawLine = params.get("line") ?? ""
  return { videoId, lineId: LINE_ID_RE.test(rawLine) ? rawLine : null }
}

/** Canonical Studio URL used by Library start and resume actions. */
export function shadowingHref(videoId: string, lineId?: string | null): string {
  const params = new URLSearchParams({ video: videoId })
  if (lineId && LINE_ID_RE.test(lineId)) {
    params.set("line", lineId)
  }
  return `/shadowing?${params.toString()}`
}
