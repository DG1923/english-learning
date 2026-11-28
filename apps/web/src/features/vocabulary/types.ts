export interface CatalogProvenance {
  source_id: string
  source_name: string
  source_type: string
  license: string
  record_ref: string
  verified_by: string
}

export interface CatalogAudio {
  url: string
  mime_type: string
  duration_ms: number
  source: string
}

export interface CatalogCard {
  word_id: string
  word: string
  part_of_speech: string
  phonetic: string
  meaning: string
  example: string
  topic: string
  exam_tags: string[]
  cefr_level: string
  tag_label: string
  audio_ref: string
  audio: CatalogAudio
  provenance: CatalogProvenance
}

export interface CatalogPage {
  items: CatalogCard[]
  total: number
  limit: number
  offset: number
  returned: number
  has_more: boolean
  next_offset: number | null
  is_empty: boolean
  empty_reason: string | null
  applied_filters: {
    exam: string | null
    cefr: string | null
    topic: string | null
    q: string | null
  }
  sort_by: string
  max_limit: number
  tag_policy: string
}
