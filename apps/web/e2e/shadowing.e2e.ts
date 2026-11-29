import { expect, type Page, test } from "@playwright/test"

const VIDEO_A = "dQw4w9WgXcQ"
const VIDEO_B = "6C-xmYnZ_Rc"

const FIXTURE_SENTENCES = [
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

const VIDEO_B_SENTENCES = [
  {
    id: "1",
    en: "Second video opening sentence.",
    vi: "Câu mở đầu video hai.",
    startMs: 500,
    endMs: 3500,
  },
  {
    id: "2",
    en: "Second video closing sentence.",
    vi: "Câu kết video hai.",
    startMs: 3500,
    endMs: 6500,
  },
]

async function installMockYouTubePlayer(page: Page) {
  await page.addInitScript(() => {
    type MockPlayer = {
      id: number
      videoId: string
      currentTime: number
      state: number
      playbackRate: number
      destroyed: boolean
      seeks: Array<{ sec: number; allow: boolean }>
      plays: number
      pauses: number
      rates: number[]
      events?: {
        onReady?: (e: { target: unknown }) => void
        onStateChange?: (e: { target: unknown; data: number }) => void
        onPlaybackRateChange?: (e: { target: unknown; data: number }) => void
        onError?: (e: { target: unknown; data: number }) => void
      }
    }

    const originalSetInterval = window.setInterval.bind(window)
    const originalClearInterval = window.clearInterval.bind(window)
    const activeIntervals = new Map<number, number | undefined>()

    window.setInterval = ((handler: TimerHandler, timeout?: number, ...args: unknown[]) => {
      const id = originalSetInterval(handler, timeout, ...args)
      activeIntervals.set(id, timeout)
      return id
    }) as typeof window.setInterval

    window.clearInterval = ((id?: number) => {
      if (typeof id === "number") {
        activeIntervals.delete(id)
      }
      return originalClearInterval(id)
    }) as typeof window.clearInterval

    const players: MockPlayer[] = []
    let nextId = 1
    let delaySeekMs = 0

    const harness = {
      players,
      getActiveIntervalCount: () => activeIntervals.size,
      getPollingIntervalCount: () =>
        [...activeIntervals.values()].filter((ms) => ms === 100).length,
      getIntervalTimeouts: () => [...activeIntervals.values()],
      setDelaySeekMs: (ms: number) => {
        delaySeekMs = ms
      },
      setTime: (sec: number, idx = players.length - 1) => {
        const p = players[idx]
        if (p) p.currentTime = sec
      },
      emitEnded: (idx = players.length - 1) => {
        const p = players[idx]
        if (!p) return
        p.state = 0
        p.events?.onStateChange?.({ target: pApi(p), data: 0 })
      },
      emitError: (code: number, idx = players.length - 1) => {
        const p = players[idx]
        if (!p) return
        p.events?.onError?.({ target: pApi(p), data: code })
      },
    }

    function pApi(record: MockPlayer) {
      return {
        seekTo: (sec: number, allow: boolean) => {
          record.seeks.push({ sec, allow })
          if (delaySeekMs > 0) {
            window.setTimeout(() => {
              if (!record.destroyed) {
                record.currentTime = sec
              }
            }, delaySeekMs)
          } else {
            record.currentTime = sec
          }
        },
        getCurrentTime: () => record.currentTime,
        playVideo: () => {
          record.plays += 1
          record.state = 1
          record.events?.onStateChange?.({ target: pApi(record), data: 1 })
        },
        pauseVideo: () => {
          record.pauses += 1
          record.state = 2
          record.events?.onStateChange?.({ target: pApi(record), data: 2 })
        },
        getPlayerState: () => record.state,
        setPlaybackRate: (rate: number) => {
          record.playbackRate = rate
          record.rates.push(rate)
          record.events?.onPlaybackRateChange?.({ target: pApi(record), data: rate })
        },
        getPlaybackRate: () => record.playbackRate,
        getAvailablePlaybackRates: () => [0.5, 0.75, 1, 1.25, 1.5, 2],
        destroy: () => {
          record.destroyed = true
        },
      }
    }

    ;(window as unknown as Record<string, unknown>).__YT_MOCK__ = harness
    ;(window as unknown as Record<string, unknown>).YT = {
      Player: class {
        constructor(
          element: HTMLElement,
          options: {
            videoId: string
            events?: MockPlayer["events"]
          },
        ) {
          const record: MockPlayer = {
            id: nextId++,
            videoId: options.videoId,
            currentTime: 0,
            state: -1,
            playbackRate: 1,
            destroyed: false,
            seeks: [],
            plays: 0,
            pauses: 0,
            rates: [],
            events: options.events,
          }
          players.push(record)
          const api = pApi(record)
          element.setAttribute("data-mock-player", options.videoId)
          window.setTimeout(() => {
            if (!record.destroyed) {
              options.events?.onReady?.({ target: api })
            }
          }, 15)
          return api
        }
      },
    }
  })
}

async function mockTranscriptRoutes(page: Page) {
  await page.route("**/api/v1/videos/*/transcript", async (route) => {
    const url = route.request().url()
    if (url.includes(VIDEO_A)) {
      await route.fulfill({
        json: { video_id: VIDEO_A, sentences: FIXTURE_SENTENCES },
      })
      return
    }
    if (url.includes(VIDEO_B)) {
      await route.fulfill({
        json: { video_id: VIDEO_B, sentences: VIDEO_B_SENTENCES },
      })
      return
    }
    if (url.includes("empty000001")) {
      await route.fulfill({
        json: { video_id: "empty000001", sentences: [] },
      })
      return
    }
    if (url.includes("nocaps00001")) {
      await route.fulfill({
        status: 404,
        json: {
          detail: "No usable English captions were found for this video.",
          code: "NO_ENGLISH_CAPTIONS",
        },
      })
      return
    }
    if (url.includes("unavail0001")) {
      await route.fulfill({
        status: 404,
        json: {
          detail: "This YouTube video is unavailable or inaccessible.",
          code: "VIDEO_UNAVAILABLE",
        },
      })
      return
    }
    await route.fulfill({ status: 404, json: { detail: "Not found" } })
  })

  await page.route("**/api/v1/translate", async (route) => {
    await route.fulfill({
      json: { vi: "Đây là câu thứ hai để dịch." },
    })
  })
}

test.describe("Shadowing UI/FE fixture E2E", () => {
  test("Auto-pause stops at the selected cue and lets Loop take priority", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto(`/shadowing?video=${VIDEO_A}`)
    const autoPause = page.getByRole("button", { name: "Auto-pause" })
    await autoPause.click()
    await expect(autoPause).toHaveAttribute("aria-pressed", "true")
    await page.getByRole("button", { name: "Replay", exact: true }).click()

    const setTime = (seconds: number) => page.evaluate((time) => {
      const player = (window as unknown as { __YT_MOCK__: { setTime: (value: number) => void } }).__YT_MOCK__
      player.setTime(time)
    }, seconds)
    const state = () => page.evaluate(() => {
      const player = (window as unknown as { __YT_MOCK__: { players: Array<{ currentTime: number; state: number; pauses: number }> } }).__YT_MOCK__.players.at(-1)
      return [player?.currentTime, player?.state, player?.pauses]
    })

    for (const time of [2, 3, 4.02]) {
      await setTime(time)
      // The mock clock must advance at least one VideoPane polling tick.
      await page.waitForTimeout(125)
    }
    await expect.poll(state).toEqual([4.02, 2, 1])
    await page.getByRole("button", { name: "Loop", exact: true }).click()
    await expect(page.getByTestId("shadowing-status-live")).toContainText("Auto-pause waits while looping.")
    await setTime(4.02)
    await expect.poll(state).toEqual([1, 1, 1])
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  })

  test("dictation masks answers, shares the player clock and safely exits mode", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto(`/shadowing?video=${VIDEO_A}`)
    await page.getByRole("button", { name: "Dictation", exact: true }).click()
    const answer = page.getByLabel("Type what you hear")
    await expect(page.getByText(FIXTURE_SENTENCES[0].en, { exact: true })).toHaveCount(0)
    await page.getByRole("button", { name: /^Replay/ }).click()
    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__.setTime(4.05)
    })
    await expect.poll(() => page.evaluate(() => {
      const mock = (window as unknown as { __YT_MOCK__: { players: Array<{ state: number }>; getPollingIntervalCount: () => number } }).__YT_MOCK__
      return [mock.players.at(-1)?.state, mock.getPollingIntervalCount()]
    })).toEqual([2, 1])
    await answer.fill("Welcome to sentence")
    await answer.dispatchEvent("keydown", { key: "Enter", isComposing: true })
    await expect(page.getByRole("list", { name: "Word feedback" })).toHaveCount(0)
    await answer.press("Enter")
    await expect(page.getByLabel("Missing word").first()).toBeVisible()
    await page.getByRole("button", { name: "Hint" }).click()
    await expect(page.getByText(/first missing word starts with/)).toBeVisible()
    await answer.fill(FIXTURE_SENTENCES[0].en)
    await answer.press("Enter")
    await expect(page.getByText("Correct", { exact: true })).toBeVisible()
    await answer.press("Enter")
    await expect(page.getByRole("heading", { name: "Sentence 2 of 3" })).toBeVisible()
    await page.getByRole("button", { name: "Full transcript" }).click()
    await expect(page.getByText(FIXTURE_SENTENCES[0].en, { exact: true })).toBeVisible()
    await expect(page.getByText(FIXTURE_SENTENCES[1].en, { exact: true })).toHaveCount(0)
    await page.getByRole("button", { name: "Shadowing", exact: true }).click()
    await expect(page.getByRole("button", { name: "Loop", exact: true })).toBeVisible()
    await page.getByRole("button", { name: "Dictation", exact: true }).click()
    await expect(page.getByRole("heading", { name: "Sentence 2 of 3" })).toBeVisible()
    await expect(page.getByText(FIXTURE_SENTENCES[0].en, { exact: true })).toBeVisible()
    await page.getByRole("button", { name: "Dictation practice" }).click()
    await answer.fill("There is the second sentence for translation")
    await answer.press("Enter")
    await page.getByRole("button", { name: "Hint" }).click()
    await expect(page.getByText(/first incorrect word starts with/)).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  })

  test("dictation stops and reports when a seek jumps past a clip", async ({ page }) => {
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto(`/shadowing?video=${VIDEO_A}`)
    await page.getByRole("button", { name: "Dictation", exact: true }).click()
    const replay = page.getByRole("button", { name: /^Replay/ })
    await expect(replay).toBeEnabled()
    await page.evaluate(() => {
      const mock = (window as unknown as { __YT_MOCK__: { setDelaySeekMs: (ms: number) => void } }).__YT_MOCK__
      mock.setDelaySeekMs(600)
    })
    await replay.click()
    await page.evaluate(() => {
      const mock = (window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__
      mock.setTime(5)
    })
    await expect(page.getByText(/YouTube skipped past this short clip/)).toBeVisible()
    await expect.poll(() => page.evaluate(() => {
      const mock = (window as unknown as { __YT_MOCK__: { players: Array<{ state: number }> } }).__YT_MOCK__
      return mock.players.at(-1)?.state
    })).toBe(2)
  })

  test("a legacy homepage video bookmark opens the requested Studio line", async ({ page }) => {
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto(`/?video=${VIDEO_A}&line=2`)
    await expect(page.getByTestId("nav-shadowing")).toHaveAttribute("aria-current", "page")
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()
  })

  test("Easy & Medium: select, replay, prev/next edges, loop, stop loop, speed, keyboard & no nested buttons", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto("/shadowing")

    await page.getByLabel("YouTube URL").fill(`https://www.youtube.com/watch?v=${VIDEO_A}`)
    await page.getByRole("button", { name: "Load video" }).click()

    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()
    await expect(page.locator("button button")).toHaveCount(0)

    const prevBtn = page.getByRole("button", { name: "Previous" })
    const nextBtn = page.getByRole("button", { name: "Next" })
    const replayBtn = page.getByRole("button", { name: "Replay" })
    const loopBtn = page.getByRole("button", { name: "Loop" })

    // Edge: first sentence disables Previous
    await expect(prevBtn).toBeDisabled()
    await expect(nextBtn).toBeEnabled()

    // Select sentence 2 -> seeks to 4s and plays; Dich button translates without re-seeking
    await page.getByRole("button", { name: /Here is the second sentence/ }).click()
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()

    let latestPlayer = await page.evaluate(() => {
      const m = (window as unknown as { __YT_MOCK__: { players: Array<{ seeks: Array<{ sec: number }>; plays: number }> } }).__YT_MOCK__
      return m.players.at(-1)
    })
    expect(latestPlayer?.seeks.at(-1)?.sec).toBe(4)
    expect(latestPlayer?.plays).toBeGreaterThanOrEqual(1)

    const seeksBeforeDich = latestPlayer?.seeks.length ?? 0
    await page.getByRole("button", { name: "Dịch" }).click()
    await expect(page.getByText("Đây là câu thứ hai để dịch.")).toBeVisible()
    const seeksAfterDich = await page.evaluate(() => {
      const m = (window as unknown as { __YT_MOCK__: { players: Array<{ seeks: unknown[] }> } }).__YT_MOCK__
      return m.players.at(-1)?.seeks.length ?? 0
    })
    expect(seeksAfterDich).toBe(seeksBeforeDich)

    // Replay current sentence via keyboard (focus button + Enter)
    await replayBtn.focus()
    await page.keyboard.press("Enter")
    latestPlayer = await page.evaluate(() => {
      const m = (window as unknown as { __YT_MOCK__: { players: Array<{ seeks: Array<{ sec: number }>; plays: number }> } }).__YT_MOCK__
      return m.players.at(-1)
    })
    expect(latestPlayer?.seeks.at(-1)?.sec).toBe(4)

    // Speed control via keyboard
    const speedSelect = page.getByLabel("Playback speed")
    await speedSelect.focus()
    await speedSelect.selectOption("1.25")
    const rate = await page.evaluate(() => {
      const m = (window as unknown as { __YT_MOCK__: { players: Array<{ playbackRate: number }> } }).__YT_MOCK__
      return m.players.at(-1)?.playbackRate
    })
    expect(rate).toBe(1.25)

    // Medium: Loop sentence 2, cross endMs (8.05s) -> wraps back to 4s
    await loopBtn.click()
    await expect(page.getByRole("button", { name: "Stop loop" })).toHaveAttribute("aria-pressed", "true")
    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__.setTime(8.05)
    })
    await expect
      .poll(async () => {
        return page.evaluate(() => {
          const m = (window as unknown as { __YT_MOCK__: { players: Array<{ currentTime: number }> } }).__YT_MOCK__
          return m.players.at(-1)?.currentTime
        })
      })
      .toBe(4)

    // Stop loop -> advance past 8.05s and into sentence 3 (12.5s) -> transcript syncs to 3
    await page.getByRole("button", { name: "Stop loop" }).click()
    await expect(page.getByRole("button", { name: "Loop" })).toHaveAttribute("aria-pressed", "false")
    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__.setTime(12.5)
    })
    await expect(page.getByText("Sentence 3 of 3")).toBeVisible()
    // Edge: last sentence disables Next
    await expect(nextBtn).toBeDisabled()
    await expect(prevBtn).toBeEnabled()

    // Previous moves back to sentence 2
    await prevBtn.click()
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()
  })

  test("Hard: rapid reselect with delayed seek, external seek, replace video, and unmount clean up loops & timers", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto("/shadowing")

    await page.getByLabel("YouTube URL").fill(VIDEO_A)
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()

    // Simulate slow player seek (200ms) + active loop on sentence 1
    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { setDelaySeekMs: (ms: number) => void } }).__YT_MOCK__.setDelaySeekMs(200)
    })
    await page.getByRole("button", { name: "Loop" }).click()
    await expect(page.getByRole("button", { name: "Stop loop" })).toBeVisible()

    // Rapidly reselect sentence 2 then sentence 3 while seek is delayed
    await page.getByRole("button", { name: /Here is the second sentence/ }).click()
    await page.getByRole("button", { name: /After the gap comes sentence three/ }).click()

    await expect(page.getByText("Sentence 3 of 3")).toBeVisible()
    await page.waitForTimeout(350)
    // Old loop on sentence 1 must NOT resume or revert active sentence
    await expect(page.getByText("Sentence 3 of 3")).toBeVisible()
    await expect(page.getByRole("button", { name: "Loop" })).toHaveAttribute("aria-pressed", "false")

    // Re-enable instant seek, start loop on sentence 3, then simulate manual external seek back to 1.5s (sentence 1)
    await page.evaluate(() => {
      const m = (window as unknown as { __YT_MOCK__: { setDelaySeekMs: (ms: number) => void; setTime: (s: number) => void } }).__YT_MOCK__
      m.setDelaySeekMs(0)
    })
    await page.getByRole("button", { name: "Loop" }).click()
    await expect(page.getByRole("button", { name: "Stop loop" })).toBeVisible()

    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__.setTime(1.5)
    })
    // External seek cancels loop and resyncs transcript to sentence 1
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()
    await expect(page.getByRole("button", { name: "Loop" })).toHaveAttribute("aria-pressed", "false")

    // Start loop again, then replace video with VIDEO_B
    await page.getByRole("button", { name: "Loop" }).click()
    await page.getByLabel("YouTube URL").fill(VIDEO_B)
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(
      page.getByRole("list", { name: "Timed transcript sentences" }).getByText("Second video opening sentence."),
    ).toBeVisible()

    await expect
      .poll(async () => {
        return page.evaluate(() => {
          const m = (window as unknown as {
            __YT_MOCK__: {
              players: Array<{ destroyed: boolean; videoId: string }>
              getPollingIntervalCount: () => number
            }
          }).__YT_MOCK__
          return {
            firstDestroyed: m.players[0]?.destroyed,
            playerCount: m.players.length,
            pollingIntervals: m.getPollingIntervalCount(),
          }
        })
      })
      .toEqual({
        firstDestroyed: true,
        playerCount: 2,
        pollingIntervals: 1,
      })

    // Unmount ShadowingPage by navigating to /voice
    await page.evaluate(() => {
      history.pushState({}, "", "/voice")
      window.dispatchEvent(new PopStateEvent("popstate"))
    })
    await expect(page.getByRole("heading", { name: "Voice Practice" })).toBeVisible()

    const afterUnmount = await page.evaluate(() => {
      const m = (window as unknown as {
        __YT_MOCK__: {
          players: Array<{ destroyed: boolean }>
          getPollingIntervalCount: () => number
        }
      }).__YT_MOCK__
      return {
        allDestroyed: m.players.every((p) => p.destroyed),
        pollingIntervals: m.getPollingIntervalCount(),
      }
    })
    expect(afterUnmount.allDestroyed).toBe(true)
    expect(afterUnmount.pollingIntervals).toBe(0)
  })

  test("Edge: gaps, last sentence ENDED loop, unavailable video, no captions, and empty transcript", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscriptRoutes(page)
    await page.goto("/shadowing")

    // Load VIDEO_A and verify gap between sentence 2 (ends 8s) and 3 (starts 12s)
    await page.getByLabel("YouTube URL").fill(VIDEO_A)
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()

    await page.getByRole("button", { name: /Here is the second sentence/ }).click()
    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__.setTime(9.5)
    })
    // Exact text targets the visible gap chip, not the new sr-only live status
    // ("Looping off. In caption gap.") that carries the same phrase.
    await expect(page.getByText("In caption gap", { exact: true })).toBeVisible()
    // Must stay on sentence 2, NOT jump back to sentence 1
    await expect(page.getByText("Sentence 2 of 3")).toBeVisible()

    // Last sentence loop when player emits ENDED
    await page.getByRole("button", { name: /After the gap comes sentence three/ }).click()
    await page.getByRole("button", { name: "Loop" }).click()
    await page.evaluate(() => {
      ;(window as unknown as { __YT_MOCK__: { emitEnded: () => void } }).__YT_MOCK__.emitEnded()
    })
    await expect
      .poll(async () => {
        return page.evaluate(() => {
          const m = (window as unknown as { __YT_MOCK__: { players: Array<{ currentTime: number }> } }).__YT_MOCK__
          return m.players.at(-1)?.currentTime
        })
      })
      .toBe(12)

    // No captions
    await page.getByLabel("YouTube URL").fill("nocaps00001")
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("No usable English captions were found for this video.")).toBeVisible()
    await expect(page.getByRole("button", { name: "Replay" })).toBeDisabled()

    // Empty transcript
    await page.getByLabel("YouTube URL").fill("empty000001")
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("No timed sentences available for this video.")).toBeVisible()
    await expect(page.getByRole("button", { name: "Loop" })).toBeDisabled()

    // Unavailable video
    await page.getByLabel("YouTube URL").fill("unavail0001")
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("Video playback unavailable")).toBeVisible()
    await expect(page.getByRole("button", { name: "Replay" })).toBeDisabled()
  })

  test("1645-sentence transcript & 390px mobile layout have no horizontal overflow and fast selection", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    const bigSentences = Array.from({ length: 1645 }, (_, i) => ({
      id: String(i + 1),
      en: `Sentence number ${i + 1} in long transcript.`,
      vi: `Câu số ${i + 1}.`,
      startMs: i * 1800,
      endMs: (i + 1) * 1800 - 100,
    }))
    await page.route("**/api/v1/videos/*/transcript", async (route) => {
      await route.fulfill({
        json: { video_id: VIDEO_B, sentences: bigSentences },
      })
    })

    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto("/shadowing")

    await page.getByLabel("YouTube URL").fill(VIDEO_B)
    await page.getByRole("button", { name: "Load video" }).click()
    await expect(page.getByText("1645 lines")).toBeVisible()
    await expect(page.getByText("Sentence 1 of 1645")).toBeVisible()

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    )
    expect(overflow).toBe(false)

    // Jump to sentence 1645 via time sync and measure
    const startMs = await page.evaluate(async () => {
      const t0 = performance.now()
      ;(window as unknown as { __YT_MOCK__: { setTime: (s: number) => void } }).__YT_MOCK__.setTime(1644 * 1.8 + 0.2)
      return t0
    })
    await expect(page.getByText("Sentence 1645 of 1645")).toBeVisible()
    const elapsed = await page.evaluate((t0) => performance.now() - t0, startMs)
    expect(elapsed).toBeLessThan(2000)
  })
})
