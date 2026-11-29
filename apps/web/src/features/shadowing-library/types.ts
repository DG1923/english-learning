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
