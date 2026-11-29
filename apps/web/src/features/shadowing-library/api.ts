import type { SavedVideoPage, SelectionOrder } from "./types"

const BASE = "/api/v1/shadowing/saved-videos"

export class LibraryApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = "LibraryApiError"
    this.status = status
  }
}

async function errorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string }
    if (body.detail) return body.detail
  } catch {
    // keep the default
  }
  return fallback
}

export async function fetchSavedVideos(signal?: AbortSignal): Promise<SavedVideoPage> {
  const response = await fetch(BASE, { credentials: "same-origin", signal })
  if (!response.ok) {
    throw new LibraryApiError(
      await errorMessage(response, `Could not load saved videos (${response.status})`),
      response.status,
    )
  }
  return (await response.json()) as SavedVideoPage
}

export async function saveSavedVideo(
  videoId: string,
  signal?: AbortSignal,
): Promise<boolean> {
  const response = await fetch(`${BASE}/${encodeURIComponent(videoId)}`, {
    method: "PUT",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: "{}",
    signal,
  })
  if (!response.ok) {
    throw new LibraryApiError(
      await errorMessage(response, `Could not save video (${response.status})`),
      response.status,
    )
  }
  return response.status === 201
}

export async function recordLineProgress(
  videoId: string,
  sentenceId: string,
  order?: SelectionOrder,
  signal?: AbortSignal,
): Promise<boolean> {
  const response = await fetch(
    `${BASE}/${encodeURIComponent(videoId)}/lines/${encodeURIComponent(sentenceId)}`,
    {
      method: "PUT",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      // Additive intent token; `{}` keeps legacy clients fully compatible.
      body: order ? JSON.stringify(order) : "{}",
      signal,
    },
  )
  if (!response.ok) {
    throw new LibraryApiError(
      await errorMessage(response, `Could not save line progress (${response.status})`),
      response.status,
    )
  }
  return response.status === 201
}
