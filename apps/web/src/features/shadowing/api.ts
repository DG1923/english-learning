import type { TranscriptResponse } from "./types"

export async function fetchTranscript(
  videoId: string,
): Promise<TranscriptResponse> {
  const response = await fetch(
    `/api/v1/videos/${encodeURIComponent(videoId)}/transcript`,
  )
  if (!response.ok) {
    let detail = `Failed to load transcript (${response.status})`
    try {
      const body = (await response.json()) as { detail?: string }
      if (body.detail) {
        detail = body.detail
      }
    } catch {
      // keep default
    }
    throw new Error(detail)
  }
  return (await response.json()) as TranscriptResponse
}

export async function translateSentence(input: {
  text: string
  videoId: string
  sentenceId: string
}): Promise<{ vi: string }> {
  const response = await fetch("/api/v1/translate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text: input.text,
      source: "en",
      target: "vi",
      video_id: input.videoId,
      sentence_id: input.sentenceId,
    }),
  })
  if (!response.ok) {
    let detail = `Translate failed (${response.status})`
    try {
      const body = (await response.json()) as { detail?: string }
      if (body.detail) {
        detail = body.detail
      }
    } catch {
      // keep default
    }
    throw new Error(detail)
  }
  return (await response.json()) as { vi: string }
}
