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
