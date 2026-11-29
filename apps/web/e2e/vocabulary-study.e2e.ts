import { expect, test, type Page } from "@playwright/test"

const EMPTY_PAGE = {
  items: [],
  total: 0,
  limit: 10,
  offset: 0,
  returned: 0,
  has_more: false,
  next_offset: null,
  is_empty: true,
  empty_reason: "no_matching_cards",
  applied_filters: { exam: "TOEIC", cefr: "B1", topic: null, q: null },
  sort_by: "cefr_level,word,word_id",
  max_limit: 50,
  tag_policy: "Practice tags are curated study labels only.",
}

const IELTS_B1_WORDS = new Set([
  "commute",
  "deadline",
  "flexible",
  "habitat",
  "reliable",
  "rural",
  "survey",
])

async function openVocabulary(page: Page) {
  await page.goto("/vocabulary")
  await expect(page.getByTestId("vocab-page")).toBeVisible()
  await expect(page.getByTestId("vocab-card")).toBeVisible()
}

async function currentWord(page: Page) {
  return (await page.getByTestId("vocab-word").innerText()).trim()
}

/** WCAG ratio of the rendered error text over its composited ancestor backgrounds. */
async function measuredAudioErrorContrast(page: Page) {
  return page.getByTestId("vocab-audio-error").evaluate((element) => {
    type C = { r: number; g: number; b: number; a: number }
    const channels = (value: string): C => {
      const n = (value.match(/[\d.]+/g) ?? []).map(Number)
      return { r: n[0] ?? 0, g: n[1] ?? 0, b: n[2] ?? 0, a: n[3] ?? 1 }
    }
    const over = (fg: C, bg: { r: number; g: number; b: number }) => ({
      r: fg.r * fg.a + bg.r * (1 - fg.a),
      g: fg.g * fg.a + bg.g * (1 - fg.a),
      b: fg.b * fg.a + bg.b * (1 - fg.a),
    })
    const layers: C[] = []
    for (let node: HTMLElement | null = element; node; node = node.parentElement) {
      layers.push(channels(getComputedStyle(node).backgroundColor))
    }
    let bg = { r: 255, g: 255, b: 255 }
    for (let i = layers.length - 1; i >= 0; i -= 1) bg = over(layers[i], bg)
    const text = over(channels(getComputedStyle(element).color), bg)
    const luminance = ({ r, g, b }: { r: number; g: number; b: number }) => {
      const channel = (v: number) => {
        const c = v / 255
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
      }
      return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    }
    const a = luminance(text)
    const b = luminance(bg)
    return Math.round(((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)) * 100) / 100
  })
}

test.describe("S04 vocabulary study slice", () => {
  test("shows a real catalog card and plays its pronunciation", async ({
    page,
  }) => {
    const catalogResponse = page.waitForResponse(
      (response) =>
        response.url().includes("/api/v1/vocabulary/catalog?") &&
        response.status() === 200,
    )
    await page.goto("/vocabulary")
    await catalogResponse
    await expect(page.getByTestId("vocab-card")).toBeVisible()

    const word = await currentWord(page)
    expect(word.length).toBeGreaterThan(0)
    await expect(page.getByTestId("vocab-meaning")).not.toBeEmpty()
    await expect(page.getByTestId("vocab-cefr")).toHaveText(/B[12]/)

    const audioResponse = page.waitForResponse(
      (response) =>
        response.url().includes("/vocabulary/catalog/") &&
        response.url().endsWith("/audio") &&
        response.status() === 200,
    )
    await page.getByTestId("vocab-listen").click()
    await audioResponse

    const audio = page.getByTestId("vocab-audio")
    await expect(audio).toHaveAttribute("src", /\/audio$/)
    await expect
      .poll(() => audio.evaluate((element) => (element as HTMLAudioElement).paused))
      .toBe(false)
    await expect
      .poll(() =>
        audio.evaluate((element) => (element as HTMLAudioElement).currentTime),
      )
      .toBeGreaterThan(0)
  })

  test("combines exam and CEFR filters and fits a 390 px screen", async ({
    page,
  }) => {
    await openVocabulary(page)

    await page.getByRole("radio", { name: "TOEIC" }).check({ force: true })
    await page.getByRole("radio", { name: "B1" }).check({ force: true })

    await expect(page.getByTestId("vocab-exam-tags")).toContainText("TOEIC")
    await expect(page.getByTestId("vocab-cefr")).toHaveText("B1")

    for (let step = 0; step < 3; step += 1) {
      await expect(page.getByTestId("vocab-exam-tags")).toContainText("TOEIC")
      await expect(page.getByTestId("vocab-cefr")).toHaveText("B1")
      await page.getByTestId("vocab-next").click()
    }

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    )
    expect(overflow).toBeLessThanOrEqual(0)
    await page.screenshot({ path: "test-results/vocabulary-390.png" })
  })

  test("ignores a stale catalog response after a filter change", async ({
    page,
  }) => {
    await page.route("**/api/v1/vocabulary/catalog?*", async (route) => {
      if (route.request().url().includes("exam=TOEIC")) {
        await new Promise((resolve) => setTimeout(resolve, 900))
      }
      await route.continue().catch(() => undefined)
    })

    await openVocabulary(page)
    await page.getByRole("radio", { name: "TOEIC" }).check({ force: true })
    await page.getByRole("radio", { name: "IELTS" }).check({ force: true })

    await expect
      .poll(async () => IELTS_B1_WORDS.has(await currentWord(page)))
      .toBe(true)
    await expect(page.getByTestId("vocab-exam-tags")).toContainText("IELTS")
  })

  test("stops the old clip when the card changes and never leaks it forward", async ({
    page,
  }) => {
    await openVocabulary(page)
    const firstWord = await currentWord(page)

    await page.getByTestId("vocab-listen").click()
    const audio = page.getByTestId("vocab-audio")
    await expect
      .poll(() => audio.evaluate((element) => (element as HTMLAudioElement).paused))
      .toBe(false)

    await page.getByTestId("vocab-next").click()
    const secondWord = await currentWord(page)
    expect(secondWord).not.toBe(firstWord)
    await expect
      .poll(() => audio.evaluate((element) => (element as HTMLAudioElement).paused))
      .toBe(true)
    await expect(audio).not.toHaveAttribute("src", /./)

    await page.getByTestId("vocab-listen").click()
    await expect(audio).toHaveAttribute("src", new RegExp(secondWord))
    await page.getByTestId("vocab-next").click()
    await expect
      .poll(() => audio.evaluate((element) => (element as HTMLAudioElement).paused))
      .toBe(true)
  })

  test("shows an empty result state with an actionable reset", async ({
    page,
  }) => {
    await page.route("**/api/v1/vocabulary/catalog?*", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(EMPTY_PAGE),
      }),
    )

    await page.goto("/vocabulary")
    await expect(page.getByTestId("vocab-empty")).toBeVisible()
    await expect(page.getByTestId("vocab-empty")).toContainText(
      /no cards match/i,
    )
    await expect(page.getByTestId("vocab-clear-filters")).toBeVisible()
    await expect(page.getByTestId("vocab-retry")).toBeVisible()
  })

  test("shows a retryable error state when the catalog fails", async ({
    page,
  }) => {
    let fail = true
    await page.route("**/api/v1/vocabulary/catalog?*", async (route) => {
      if (fail) {
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({ detail: "Catalog is temporarily unavailable." }),
        })
        return
      }
      await route.continue()
    })

    await page.goto("/vocabulary")
    await expect(page.getByTestId("vocab-error")).toBeVisible()
    await expect(page.getByTestId("vocab-error")).toContainText(
      "Catalog is temporarily unavailable.",
    )

    fail = false
    await page.getByTestId("vocab-retry").click()
    await expect(page.getByTestId("vocab-card")).toBeVisible()
  })

  test("keeps pronunciation failure actionable and recoverable", async ({
    page,
  }) => {
    await openVocabulary(page)
    await page.route("**/vocabulary/catalog/*/audio", (route) => route.abort())

    await page.getByTestId("vocab-listen").click()
    await expect(page.getByTestId("vocab-audio-error")).toBeVisible()
    // Narrow contrast regression: Layer 2 measured 4.13:1 here; AA needs >4.5:1.
    expect(await measuredAudioErrorContrast(page)).toBeGreaterThan(4.5)
    await expect(page.getByTestId("vocab-audio-error")).toContainText(
      /didn't play/i,
    )
    await expect(page.getByTestId("vocab-listen")).toBeEnabled()

    await page.unroute("**/vocabulary/catalog/*/audio")
    await page.getByTestId("vocab-listen").click()
    await expect
      .poll(() =>
        page
          .getByTestId("vocab-audio")
          .evaluate((element) => (element as HTMLAudioElement).paused),
      )
      .toBe(false)
  })

  test("gives the first and last cards actionable boundaries", async ({
    page,
  }) => {
    await openVocabulary(page)
    await expect(page.getByTestId("vocab-prev")).toBeDisabled()

    for (let step = 0; step < 9; step += 1) {
      await page.getByTestId("vocab-next").click()
    }
    await expect(page.getByTestId("vocab-next-page")).toBeVisible()
    await page.getByTestId("vocab-next-page").click()

    for (let step = 0; step < 9; step += 1) {
      await page.getByTestId("vocab-next").click()
    }
    await page.getByTestId("vocab-next-page").click()

    for (let step = 0; step < 3; step += 1) {
      await page.getByTestId("vocab-next").click()
    }

    await expect(page.getByTestId("vocab-next")).toBeDisabled()
    await expect(page.getByTestId("vocab-end")).toBeVisible()
    await expect(page.getByTestId("vocab-start-over")).toBeVisible()
    await page.getByTestId("vocab-start-over").click()
    await expect(page.getByTestId("vocab-prev")).toBeDisabled()
  })

  test("supports keyboard filter selection and Again/Got it shortcuts", async ({
    page,
  }) => {
    await openVocabulary(page)
    const firstWord = await currentWord(page)

    const toeic = page.getByRole("radio", { name: "TOEIC" })
    await toeic.focus()
    await page.keyboard.press("ArrowRight")
    await expect(page.getByRole("radio", { name: "IELTS" })).toBeChecked()
    await expect(page.getByTestId("vocab-exam-tags")).toContainText("IELTS")

    await page.keyboard.press("2")
    await expect(page.getByTestId("vocab-review-notice")).toContainText(
      /not persisted/i,
    )
    await expect
      .poll(() => currentWord(page))
      .not.toBe(firstWord)
  })
})
