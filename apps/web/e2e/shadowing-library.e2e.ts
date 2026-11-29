import { expect, type Page, test } from "@playwright/test"

// Real-browser S09 path. The YouTube player and transcript are the repo's
// existing test doubles; no audio is captured and no fixture is shipped in
// product code. The video ID is the user-provided real video; its captions
// cannot be fetched from this host, so the transcript is mocked here.
const VIDEO = "6C-xmYnZ_Rc"
const SENTENCES = [
  {
    id: "1",
    en: "Welcome to the first sentence.",
    vi: null,
    startMs: 1000,
    endMs: 4000,
  },
  {
    id: "2",
    en: "Here is the second sentence for translation.",
    vi: null,
    startMs: 4000,
    endMs: 8000,
  },
  {
    id: "3",
    en: "After the gap comes sentence three.",
    vi: null,
    startMs: 12000,
    endMs: 16000,
  },
]

type Saved = {
  video_id: string
  saved_at: string
  lines_practiced: number
  last_line_id: string | null
  line_ids: string[]
}

async function installMockYouTubePlayer(page: Page) {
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

async function mockTranscript(page: Page) {
  await page.route("**/api/v1/videos/*/transcript", (route) =>
    route.fulfill({ json: { video_id: VIDEO, sentences: SENTENCES } }),
  )
  await page.route("**/api/v1/translate", (route) =>
    route.fulfill({ json: { vi: "Đây là câu thứ hai." } }),
  )
}

async function mockIdentity(page: Page, authenticated: boolean) {
  await page.route("**/api/v1/auth/config", (route) =>
    route.fulfill({ json: { enabled: true, post_login_path: "/" } }),
  )
  await page.route("**/api/v1/auth/me", (route) =>
    authenticated
      ? route.fulfill({
          json: {
            enabled: true,
            authenticated: true,
            owner_id: "own_synthetic_01",
            issuer: "synthetic",
            subject: "synthetic",
          },
        })
      : route.fulfill({ status: 401, json: {} }),
  )
}

async function mockLibrary(page: Page) {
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
        json: { video_id: videoId, lines_practiced: row?.lines_practiced ?? 0,
          last_line_id: row?.last_line_id ?? null },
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

async function atShadowing(page: Page) {
  const url = new URL(page.url())
  return `${url.pathname}${url.search}`
}

test.describe("S09 shadowing library", () => {
  test("empty signed-in state at 390px keeps the five-link shell and real tap targets", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await mockIdentity(page, true)
    await mockLibrary(page)
    await page.goto("/shadowing/library")

    await expect(page.getByTestId("page-shadowing-library")).toBeVisible()
    await expect(page.getByTestId("library-empty")).toHaveText("No saved videos yet")
    await expect(page.getByTestId("library-url-input")).toBeFocused()

    const links = page.getByTestId("app-nav").locator("nav a")
    await expect(links).toHaveCount(5)
    expect(
      await links.evaluateAll((els) => els.map((el) => el.getAttribute("href"))),
    ).toEqual(["/dashboard", "/voice", "/shadowing", "/vocabulary", "/courses"])
    await expect(page.getByTestId("nav-shadowing")).toHaveAttribute("aria-current", "page")
    expect(await page.locator('[aria-current="page"]').count()).toBe(1)
    expect(await page.locator("footer").count()).toBe(0)
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    ).toBeLessThanOrEqual(0)

    for (const testId of [
      "nav-dashboard", "nav-voice", "nav-shadowing", "nav-vocabulary", "nav-courses",
      "library-start", "library-url-input",
    ]) {
      const box = await page.getByTestId(testId).boundingBox()
      expect(box, testId).not.toBeNull()
      expect(box!.height, testId).toBeGreaterThanOrEqual(44)
    }
  })

  test("start saves a real video and resume returns to the practiced line", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, true)
    await mockLibrary(page)
    await page.goto("/shadowing/library")

    await page.getByTestId("library-url-input").fill(
      `https://www.youtube.com/watch?v=${VIDEO}`,
    )
    await page.getByTestId("library-start").click()
    await expect.poll(() => atShadowing(page)).toBe(`/shadowing?video=${VIDEO}`)
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()

    await page.getByRole("button", { name: /Here is the second sentence/ }).click()
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("saved-video-row")).toHaveCount(1)
    await expect(page.getByTestId("saved-video-row")).toContainText(VIDEO)
    await expect(page.getByTestId("saved-video-row")).toContainText("1 line practiced")
    await expect(page.getByTestId("saved-video-row")).not.toContainText("CEFR")
    await expect(page.getByTestId("library-resume")).toHaveAttribute(
      "href",
      `/shadowing?video=${VIDEO}&line=2`,
    )

    await page.getByTestId("library-resume").click()
    await expect.poll(() => atShadowing(page)).toBe(`/shadowing?video=${VIDEO}&line=2`)
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()
    const seek = await page.evaluate(
      () =>
        (
          window as unknown as {
            __YT_MOCK__: { players: Array<{ seeks: Array<{ sec: number }> }> }
          }
        ).__YT_MOCK__.players.at(-1)?.seeks.at(-1)?.sec,
    )
    expect(seek).toBe(4)
  })

  test("signed-out learners get an honest state and can still start the Studio", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, false)
    const writes = await mockLibrary(page)
    await page.goto("/shadowing/library")

    await expect(page.getByTestId("library-signed-out")).toBeVisible()
    await expect(page.getByTestId("library-empty")).toHaveCount(0)
    await expect(page.getByTestId("library-list")).toHaveCount(0)

    await page.getByTestId("library-url-input").fill(VIDEO)
    await page.getByTestId("library-start").click()
    expect(await atShadowing(page)).toBe(`/shadowing?video=${VIDEO}`)
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()
    expect(writes).toEqual([])
  })
})
