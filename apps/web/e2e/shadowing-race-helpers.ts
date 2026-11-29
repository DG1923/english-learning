import type { Page } from "@playwright/test"

// S09 #86 race verification doubles. The YouTube player and transcript are
// repo-owned stubs. The library stub mirrors the server's additive intent-token
// policy so the browser cases can prove both client sequencing and arrival
// inversion without reaching a shared demo port.

export const RACE_VIDEO = "6C-xmYnZ_Rc"
export const RACE_VIDEO_URL = `https://www.youtube.com/watch?v=${RACE_VIDEO}`

export const RACE_SENTENCES = [
  { id: "1", en: "The first sentence for the race test.", vi: null, startMs: 1000, endMs: 4000 },
  { id: "2", en: "The earlier clicked sentence.", vi: null, startMs: 4000, endMs: 8000 },
  { id: "9", en: "The later clicked sentence.", vi: null, startMs: 12000, endMs: 16000 },
]

interface Row {
  video_id: string
  saved_at: string
  lines_practiced: number
  last_line_id: string | null
  line_ids: string[]
  cursor_session: string | null
  cursor_sequence: number | null
  cursor_at: number
}

export interface RaceOptions {
  saveDelayMs?: number
  saveStatus?: number
  lineDelayMs?: (sentenceId: string) => number
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export async function installRaceStubs(page: Page, options: RaceOptions = {}) {
  await page.addInitScript(() => {
    const players: Array<{ currentTime: number; state: number; destroyed: boolean }> = []
    ;(window as unknown as Record<string, unknown>).__YT_MOCK__ = { players }
    ;(window as unknown as Record<string, unknown>).YT = {
      Player: class {
        constructor(
          element: HTMLElement,
          opts: { videoId: string; events?: { onReady?: (e: { target: unknown }) => void } },
        ) {
          const record = { currentTime: 0, state: -1, destroyed: false }
          players.push(record)
          element.setAttribute("data-mock-player", opts.videoId)
          window.setTimeout(() => {
            if (!record.destroyed) opts.events?.onReady?.({ target: api })
          }, 15)
          const api = {
            seekTo: (sec: number) => { record.currentTime = sec },
            getCurrentTime: () => record.currentTime,
            playVideo: () => { record.state = 1 },
            pauseVideo: () => { record.state = 2 },
            getPlayerState: () => record.state,
            setPlaybackRate: () => undefined,
            getAvailablePlaybackRates: () => [1],
            destroy: () => { record.destroyed = true },
          }
          return api
        }
      },
    }
  })

  await page.route("**/api/v1/videos/*/transcript", (route) =>
    route.fulfill({ json: { video_id: RACE_VIDEO, sentences: RACE_SENTENCES } }),
  )
  await page.route("**/api/v1/auth/config", (route) =>
    route.fulfill({ json: { enabled: true, post_login_path: "/" } }),
  )
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: {
        enabled: true,
        authenticated: true,
        owner_id: "own_race_synthetic",
        issuer: "synthetic",
        subject: "synthetic",
      },
    }),
  )

  const saved: Row[] = []
  const arrivals: string[] = []
  const calls: string[] = []
  let logicalNow = 0

  await page.route("**/api/v1/shadowing/saved-videos", (route) =>
    route.fulfill({
      json: {
        items: saved.map((row) => ({
          video_id: row.video_id,
          saved_at: row.saved_at,
          lines_practiced: row.lines_practiced,
          last_line_id: row.last_line_id,
        })),
        total: saved.length,
      },
    }),
  )
  await page.route(/\/api\/v1\/shadowing\/saved-videos\/.+/, async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    const match = /\/saved-videos\/([^/]+)(?:\/lines\/([^/]+))?$/.exec(url.pathname)
    if (!match || request.method() !== "PUT") {
      return route.fulfill({ status: 400, json: {} })
    }
    const videoId = decodeURIComponent(match[1])
    const sentenceId = match[2] ? decodeURIComponent(match[2]) : null

    if (!sentenceId) {
      calls.push("save")
      if (options.saveDelayMs) await sleep(options.saveDelayMs)
      if (options.saveStatus && options.saveStatus !== 201) {
        return route.fulfill({
          status: options.saveStatus,
          json: { detail: "save failed" },
        })
      }
      const existing = saved.find((row) => row.video_id === videoId)
      if (existing) return route.fulfill({ status: 200, json: { video_id: videoId, replayed: true } })
      saved.push({
        video_id: videoId,
        saved_at: new Date().toISOString(),
        lines_practiced: 0,
        last_line_id: null,
        line_ids: [],
        cursor_session: null,
        cursor_sequence: null,
        cursor_at: 0,
      })
      return route.fulfill({ status: 201, json: { video_id: videoId, saved: true } })
    }

    calls.push(`line:${sentenceId}`)
    if (options.lineDelayMs) await sleep(options.lineDelayMs(sentenceId))
    logicalNow += 1
    arrivals.push(sentenceId)
    const row = saved.find((item) => item.video_id === videoId)
    if (!row) return route.fulfill({ status: 404, json: { detail: "not saved" } })

    let body: { session_id?: string; sequence?: number } = {}
    try {
      body = (request.postDataJSON() ?? {}) as typeof body
    } catch {
      body = {}
    }
    const created = !row.line_ids.includes(sentenceId)
    if (created) {
      row.line_ids.push(sentenceId)
      row.lines_practiced = row.line_ids.length
    }
    const sequenced = typeof body.session_id === "string" && typeof body.sequence === "number"
    const sameSessionNewer =
      sequenced && row.cursor_session === body.session_id && body.sequence! > (row.cursor_sequence ?? -1)
    const arrivalOrdered =
      (!sequenced || row.cursor_session === null || row.cursor_session !== body.session_id) &&
      logicalNow >= row.cursor_at
    if (row.last_line_id === null || sameSessionNewer || arrivalOrdered) {
      row.last_line_id = sentenceId
      row.cursor_session = sequenced ? body.session_id! : null
      row.cursor_sequence = sequenced ? body.sequence! : null
      row.cursor_at = logicalNow
    }
    return route.fulfill({
      status: created ? 201 : 200,
      json: { video_id: videoId, sentence_id: sentenceId, replayed: !created },
    })
  })

  return { arrivals, calls, saved }
}
