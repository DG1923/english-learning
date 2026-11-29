export type SavedVideoItem = {
  video_id: string
  saved_at: string
  lines_practiced: number
  last_line_id: string | null
}

export type SavedVideoPage = {
  items: SavedVideoItem[]
  total: number
}

/** Additive per-page-load click intent; a relative sequence, never a wall clock. */
export type SelectionOrder = {
  session_id: string
  sequence: number
}
