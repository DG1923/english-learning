import type { Page } from "@playwright/test"

// Shared test doubles for the S09 #86 follow-up browser cases. The YouTube
// player and transcript are repo-owned stubs; no audio is captured and no
// fixture ships in product code.
export const VIDEO = "6C-xmYnZ_Rc"
export const VIDEO_URL = `https://www.youtube.com/watch?v=${VIDEO}`

export const SENTENCES = [
  { id: "1", en: "Welcome to the first sentence.", vi: null, startMs: 1000, endMs: 4000 },
  { id: "2", en: "Here is the second sentence for translation.", vi: null, startMs: 4000, endMs: 8000 },
  { id: "3", en: "After the gap comes sentence three.", vi: null, startMs: 12000, endMs: 16000 },
  { id: "4", en: "The fourth sentence is longer than the previous one.", vi: null, startMs: 16000, endMs: 20000 },
  { id: "5", en: "Here is the fifth sentence used for the revisit.", vi: null, startMs: 20000, endMs: 24000 },
]

type Saved = {
  video_id: string
  saved_at: string
  lines_practiced: number
  last_line_id: string | null
  line_ids: string[]
}

export async function installMockYouTubePlayer(page: Page) {
  await page.addInitScript(() => {
    type MockPlayer = {
      currentTime: number
      state: number
      playbackRate: number
      destroyed: boolean
      seeks: Array<{ sec: number; allow: boolean }>
      events?: {
        onReady?: (e: { target: unknown }) => void
        onStateChange?: (e: { target: unknown; data: number }) => void
        onPlaybackRateChange?: (e: { target: unknown; data: number }) => void
      }
    }
    const players: MockPlayer[] = []
    function api(record: MockPlayer) {
      return {
        seekTo: (sec: number, allow: boolean) => {
          record.seeks.push({ sec, allow })
          record.currentTime = sec
        },
        getCurrentTime: () => record.currentTime,
        playVideo: () => {
          record.state = 1
          record.events?.onStateChange?.({ target: api(record), data: 1 })
        },
        pauseVideo: () => {
          record.state = 2
          record.events?.onStateChange?.({ target: api(record), data: 2 })
        },
        getPlayerState: () => record.state,
        setPlaybackRate: (rate: number) => {
          record.playbackRate = rate
          record.events?.onPlaybackRateChange?.({ target: api(record), data: rate })
        },
        getAvailablePlaybackRates: () => [0.5, 0.75, 1, 1.25, 1.5, 2],
        destroy: () => {
          record.destroyed = true
        },
      }
    }
    ;(window as unknown as Record<string, unknown>).__YT_MOCK__ = { players }
    ;(window as unknown as Record<string, unknown>).YT = {
      Player: class {
        constructor(
          element: HTMLElement,
          options: { videoId: string; events?: MockPlayer["events"] },
        ) {
          const record: MockPlayer = {
            currentTime: 0,
            state: -1,
            playbackRate: 1,
            destroyed: false,
            seeks: [],
            events: options.events,
          }
          players.push(record)
          const player = api(record)
          element.setAttribute("data-mock-player", options.videoId)
          window.setTimeout(() => {
            if (!record.destroyed) options.events?.onReady?.({ target: player })
          }, 15)
          return player
        }
      },
    }
  })
}

export async function mockTranscript(page: Page) {
  await page.route("**/api/v1/videos/*/transcript", (route) =>
    route.fulfill({ json: { video_id: VIDEO, sentences: SENTENCES } }),
  )
  await page.route("**/api/v1/translate", (route) =>
    route.fulfill({ json: { vi: "Đây là câu thứ hai." } }),
  )
}

export async function mockIdentity(
  page: Page,
  authenticated: boolean | (() => boolean),
) {
  await page.route("**/api/v1/auth/config", (route) =>
    route.fulfill({ json: { enabled: true, post_login_path: "/" } }),
  )
  await page.route("**/api/v1/auth/me", (route) => {
    const signedIn = typeof authenticated === "function" ? authenticated() : authenticated
    return signedIn
      ? route.fulfill({
          json: {
            enabled: true,
            authenticated: true,
            owner_id: "own_synthetic_01",
            issuer: "synthetic",
            subject: "synthetic",
          },
        })
      : route.fulfill({ status: 401, json: {} })
  })
}

/** Behaves like the owner-scoped API: distinct lines once, cursor follows the latest PUT. */
export async function mockLibrary(page: Page) {
  const saved: Saved[] = []
  const writes: string[] = []
  await page.route("**/api/v1/shadowing/saved-videos", (route) =>
    route.fulfill({ json: { items: saved, total: saved.length } }),
  )
  await page.route(/\/api\/v1\/shadowing\/saved-videos\/.+/, async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    const match = /\/saved-videos\/([^/]+)(?:\/lines\/([^/]+))?$/.exec(url.pathname)
    if (!match) return route.fulfill({ status: 400, json: {} })
    const videoId = decodeURIComponent(match[1])
    const lineId = match[2] ? decodeURIComponent(match[2]) : null
    if (request.method() !== "PUT") {
      const row = saved.find((item) => item.video_id === videoId)
      return route.fulfill({
        json: {
          video_id: videoId,
          lines_practiced: row?.lines_practiced ?? 0,
          last_line_id: row?.last_line_id ?? null,
        },
      })
    }
    writes.push(url.pathname)
    let row = saved.find((item) => item.video_id === videoId)
    if (!lineId) {
      if (!row) {
        row = {
          video_id: videoId,
          saved_at: new Date().toISOString(),
          lines_practiced: 0,
          last_line_id: null,
          line_ids: [],
        }
        saved.push(row)
        return route.fulfill({ status: 201, json: { video_id: videoId, saved: true } })
      }
      return route.fulfill({ status: 200, json: { video_id: videoId, replayed: true } })
    }
    if (!row) return route.fulfill({ status: 404, json: { detail: "not saved" } })
    const created = !row.line_ids.includes(lineId)
    if (created) {
      row.line_ids.push(lineId)
      row.lines_practiced = row.line_ids.length
    }
    row.last_line_id = lineId
    return route.fulfill({
      status: created ? 201 : 200,
      json: { video_id: videoId, sentence_id: lineId, replayed: !created },
    })
  })
  return writes
}

/** Records every library request and answers it locally: nothing reaches the API proxy. */
export async function watchLibraryCalls(page: Page): Promise<string[]> {
  const calls: string[] = []
  await page.route("**/api/v1/shadowing/saved-videos**", (route) => {
    const request = route.request()
    calls.push(`${request.method()} ${new URL(request.url()).pathname}`)
    return route.fulfill({ status: 200, json: { items: [], total: 0 } })
  })
  return calls
}

export function atShadowing(page: Page): string {
  const url = new URL(page.url())
  return `${url.pathname}${url.search}`
}
