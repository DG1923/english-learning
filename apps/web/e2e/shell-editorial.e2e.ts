import { expect, type Page, test } from "@playwright/test"

// Shell regression coverage for the Modern Editorial increment. The mock
// YouTube harness is copied from shadowing.e2e.ts (owned by the S03 stream)
// so this file does not edit that test or the feature code.

const VIDEO_A = "dQw4w9WgXcQ"
const SENTENCES = [
  {
    id: "1",
    en: "Welcome to the first sentence.",
    vi: "Chào mừng đến với câu đầu tiên.",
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
    vi: "Sau khoảng lặng là câu ba.",
    startMs: 12000,
    endMs: 16000,
  },
]

async function installMockYouTubePlayer(page: Page) {
  await page.addInitScript(() => {
    type MockPlayer = {
      currentTime: number
      state: number
      playbackRate: number
      destroyed: boolean
      seeks: Array<{ sec: number; allow: boolean }>
      plays: number
      events?: {
        onReady?: (e: { target: unknown }) => void
        onStateChange?: (e: { target: unknown; data: number }) => void
        onPlaybackRateChange?: (e: { target: unknown; data: number }) => void
      }
    }

    const players: MockPlayer[] = []
    let nextId = 1

    function pApi(record: MockPlayer) {
      return {
        seekTo: (sec: number, allow: boolean) => {
          record.seeks.push({ sec, allow })
          record.currentTime = sec
        },
        getCurrentTime: () => record.currentTime,
        playVideo: () => {
          record.plays += 1
          record.state = 1
          record.events?.onStateChange?.({ target: pApi(record), data: 1 })
        },
        pauseVideo: () => {
          record.state = 2
          record.events?.onStateChange?.({ target: pApi(record), data: 2 })
        },
        getPlayerState: () => record.state,
        setPlaybackRate: (rate: number) => {
          record.playbackRate = rate
          record.events?.onPlaybackRateChange?.({ target: pApi(record), data: rate })
        },
        getPlaybackRate: () => record.playbackRate,
        getAvailablePlaybackRates: () => [0.5, 0.75, 1, 1.25, 1.5, 2],
        destroy: () => {
          record.destroyed = true
        },
      }
    }

    ;(window as unknown as Record<string, unknown>).__YT_MOCK__ = {
      players,
      setTime: (sec: number) => {
        const p = players.at(-1)
        if (p) p.currentTime = sec
      },
    }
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
            plays: 0,
            events: options.events,
          }
          players.push(record)
          nextId += 1
          const api = pApi(record)
          element.setAttribute("data-mock-player", options.videoId)
          window.setTimeout(() => {
            if (!record.destroyed) options.events?.onReady?.({ target: api })
          }, 15)
          return api
        }
      },
    }
  })
}

async function mockTranscriptRoutes(page: Page) {
  await page.route("**/api/v1/videos/*/transcript", async (route) => {
    await route.fulfill({ json: { video_id: VIDEO_A, sentences: SENTENCES } })
  })
  await page.route("**/api/v1/translate", async (route) => {
    await route.fulfill({ json: { vi: "Đây là câu thứ hai để dịch." } })
  })
}

async function hitTargetIsLink(page: Page, testId: string): Promise<boolean> {
  const locator = page.getByTestId(testId)
  await locator.scrollIntoViewIfNeeded()
  const box = await locator.boundingBox()
  if (!box) return false
  return page.evaluate(
    ({ id, x, y }) => {
      const target = document.querySelector(`[data-testid="${id}"]`)
      const hit = document.elementFromPoint(x, y)
      return !!target && !!hit && (hit === target || target.contains(hit))
    },
    { id: testId, x: box.x + box.width / 2, y: box.y + box.height / 2 },
  )
}

test.describe("Modern Editorial shell regression", () => {
  test("shell keeps five nav links in order with one active state and real 390px hit targets", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto("/")

    const links = page.getByTestId("app-nav").locator("nav a")
    await expect(links).toHaveCount(5)
    expect(
      await links.evaluateAll((els) => els.map((el) => el.getAttribute("href"))),
    ).toEqual(["/dashboard", "/voice", "/shadowing", "/vocabulary", "/courses"])
    expect(await links.allTextContents()).toEqual([
      "Dashboard",
      "Voice",
      "Shadowing",
      "Vocabulary",
      "Courses",
    ])
    await expect(page.getByTestId("page-dashboard")).toBeVisible()
    await expect(page.getByTestId("nav-dashboard")).toHaveAttribute(
      "aria-current",
      "page",
    )
    expect(await page.locator('[aria-current="page"]').count()).toBe(1)

    const overflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth -
        document.documentElement.clientWidth,
    )
    expect(overflow).toBeLessThanOrEqual(0)
    expect(await page.locator("footer").count()).toBe(0)

    for (const key of ["dashboard", "voice", "shadowing", "vocabulary", "courses"]) {
      const box = await page.getByTestId(`nav-${key}`).boundingBox()
      expect(box, `${key} must have a layout box`).not.toBeNull()
      expect(box!.height, `${key} must be a 44px tap target`).toBeGreaterThanOrEqual(44)
      expect(await hitTargetIsLink(page, `nav-${key}`), `${key} center must be clickable`).toBe(
        true,
      )
    }

    // Keyboard focus is visible and Enter activates the destination.
    let reached = false
    for (let step = 0; step < 12; step += 1) {
      await page.keyboard.press("Tab")
      if (
        await page
          .getByTestId("nav-voice")
          .evaluate((el) => el === document.activeElement)
      ) {
        reached = true
        break
      }
    }
    expect(reached, "nav-voice must be reachable with Tab").toBe(true)
    await expect(page.getByTestId("nav-voice")).toBeFocused()
    const outlineWidth = await page
      .getByTestId("nav-voice")
      .evaluate((el) => parseFloat(getComputedStyle(el).outlineWidth))
    expect(outlineWidth).toBeGreaterThanOrEqual(2)
    await page.keyboard.press("Enter")
    await expect.poll(() => new URL(page.url()).pathname).toBe("/voice")
    await expect(page.getByTestId("nav-voice")).toHaveAttribute("aria-current", "page")
  })

  test("shell preserves S03 replay, loop and speed after the token-only restyle", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto("/shadowing")

    await page.getByLabel("YouTube URL").fill(VIDEO_A)
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()

    await page.getByRole("button", { name: /Here is the second sentence/ }).click()
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()

    await page.getByRole("button", { name: "Replay" }).click()
    expect(
      await page.evaluate(
        () =>
          (
            window as unknown as {
              __YT_MOCK__: { players: Array<{ seeks: Array<{ sec: number }> }> }
            }
          ).__YT_MOCK__.players.at(-1)?.seeks.at(-1)?.sec,
      ),
    ).toBe(4)

    await page.getByRole("button", { name: "Loop" }).click()
    await expect(page.getByRole("button", { name: "Stop loop" })).toHaveAttribute(
      "aria-pressed",
      "true",
    )

    await page.getByLabel("Playback speed").selectOption("1.25")
    expect(
      await page.evaluate(
        () =>
          (
            window as unknown as {
              __YT_MOCK__: { players: Array<{ playbackRate: number }> }
            }
          ).__YT_MOCK__.players.at(-1)?.playbackRate,
      ),
    ).toBe(1.25)
  })

  for (const destination of ["vocabulary", "shadowing"]) {
    test(`sign-in returns to ${destination} through the shared header`, async ({ page }) => {
      let authenticated = false
      await page.route("**/api/v1/auth/config", (route) =>
        route.fulfill({ json: { enabled: true, post_login_path: "/" } }),
      )
      await page.route("**/api/v1/auth/me", (route) =>
        authenticated
          ? route.fulfill({
              json: {
                enabled: true,
                authenticated: true,
                owner_id: "owner_shell",
                issuer: "synthetic",
                subject: "shell",
              },
            })
          : route.fulfill({ status: 401, json: {} }),
      )
      await page.route("**/api/v1/auth/login", (route) => {
        authenticated = true
        return route.fulfill({ status: 302, headers: { location: "/" }, body: "" })
      })

      await page.goto(`/${destination}`)
      await expect(page.getByTestId("identity-signin")).toBeVisible()
      await page.getByTestId("identity-signin").click()
      await expect.poll(() => new URL(page.url()).pathname).toBe(`/${destination}`)
      await expect(page.getByTestId(`nav-${destination}`)).toHaveAttribute(
        "aria-current",
        "page",
      )
    })
  }
})
