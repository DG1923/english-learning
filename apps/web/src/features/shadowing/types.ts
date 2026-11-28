export type Sentence = {
  id: string
  en: string
  vi: string | null
  startMs: number
  endMs: number
}

export type TranscriptResponse = {
  video_id: string
  sentences: Sentence[]
}

export type TranscriptErrorCode =
  | "VIDEO_UNAVAILABLE"
  | "NO_ENGLISH_CAPTIONS"
  | "INVALID_VIDEO_ID"
  | "TRANSCRIPT_PROVIDER_ERROR"
