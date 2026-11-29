import { expect, type Page, test } from "@playwright/test"

// Real-browser S08 checks. APIs and identity are routed per browser context so
// two contexts behave as two verified accounts; no owner field is ever sent by
// the dashboard itself. No Stitch fixture metric is present in product code.

const ALL_IDS = ["a", "b", "c", "d", "e"]

type Saved = {
  video_id: string
  saved_at: string
  lines_practiced: number
  last_line_id: string | null
}

interface Account {
  ownerId: string
  dueIds: string[]
  futureIds?: string[]
  saved?: Saved[]
  reviewStatus?: number
  savedStatus?: number
  waitForSummaries?: Promise<void>
}

function catalogPage() {
  return {
    items: ALL_IDS.map((word_id) => ({ word_id })),
    total: ALL_IDS.length,
    limit: 50,
    offset: 0,
    returned: ALL_IDS.length,
    has_more: false,
    next_offset: null,
    is_empty: false,
    empty_reason: null,
    applied_filters: { exam: null, cefr: null, topic: null, q: null },
    sort_by: "word",
    max_limit: 50,
    tag_policy: "curated",
  }
}

async function installAccount(
  page: Page,
  account: Account,
  options: { signedOut?: boolean } = {},
): Promise<string[]> {
  const requests: string[] = []
  await page.route("**/api/v1/auth/config", (route) =>
    route.fulfill({ json: { enabled: true, post_login_path: "/" } }),
  )
  await page.route("**/api/v1/auth/me", (route) =>
    options.signedOut
      ? route.fulfill({ status: 401, json: {} })
      : route.fulfill({
          json: {
            enabled: true,
            authenticated: true,
            owner_id: account.ownerId,
            issuer: "synthetic",
            subject: account.ownerId,
          },
        }),
  )
  await page.route("**/api/v1/vocabulary/catalog*", (route) =>
    route.fulfill({ json: catalogPage() }),
  )
  await page.route("**/api/v1/vocabulary/review*", async (route) => {
    const url = new URL(route.request().url())
    requests.push(url.pathname + url.search)
    if (account.reviewStatus) {
      return route.fulfill({ status: account.reviewStatus, json: { detail: "review failed" } })
    }
    const ids = (url.searchParams.get("word_ids") ?? "").split(",").filter(Boolean)
    const known = new Set([...account.dueIds, ...(account.futureIds ?? [])])
    const due = new Set(account.dueIds)
    const items = ids
      .filter((id) => known.has(id))
      .map((id) => ({
        word_id: id,
        rating: "got_it",
        reviewed_at: "2026-11-01T00:00:00Z",
        due_at: due.has(id) ? "2020-01-01T00:00:00Z" : "2099-01-01T00:00:00Z",
      }))
    await account.waitForSummaries
    return route.fulfill({ json: { items, total: items.length } })
  })
  await page.route("**/api/v1/shadowing/saved-videos", async (route) => {
    requests.push(route.request().url())
    if (account.savedStatus) {
      return route.fulfill({ status: account.savedStatus, json: { detail: "library failed" } })
    }
    await account.waitForSummaries
    return route.fulfill({
      json: { items: account.saved ?? [], total: account.saved?.length ?? 0 },
    })
  })
  return requests
}

async function assertShellAt390(page: Page) {
  await expect(page.getByTestId("app-nav")).toBeVisible()
  const links = page.getByTestId("app-nav").locator("nav a")
  expect(
    await links.evaluateAll((els) => els.map((el) => el.getAttribute("href"))),
  ).toEqual(["/dashboard", "/voice", "/shadowing", "/vocabulary", "/courses"])
  await expect(page.getByTestId("nav-dashboard")).toHaveAttribute("aria-current", "page")
  expect(await page.locator('[aria-current="page"]').count()).toBe(1)
  expect(await page.locator("footer").count()).toBe(0)
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    ),
  ).toBeLessThanOrEqual(0)
  for (const testId of [
    "nav-dashboard",
    "nav-voice",
    "nav-shadowing",
    "nav-vocabulary",
    "nav-courses",
    "dashboard-start-voice",
    "dashboard-youtube-input",
    "dashboard-practice-youtube",
    "courses-entry",
  ]) {
    const box = await page.getByTestId(testId).boundingBox()
    expect(box, testId).not.toBeNull()
    expect(box!.height, testId).toBeGreaterThanOrEqual(44)
  }
}

test.describe("flags on", () => {
  test("two accounts see only their own due count and recent shadowing", async ({
    browser,
  }) => {
    const videoA = "AAAAAAAAAAA"
    const videoB = "BBBBBBBBBBB"
    const accountA: Account = {
      ownerId: "own_account_A",
      dueIds: ["a", "b"],
      futureIds: ["c"],
      saved: [
        { video_id: videoA, saved_at: "2026-11-20T10:00:00Z", lines_practiced: 2, last_line_id: "2" },
        { video_id: "OLDAAAAAAA", saved_at: "2026-11-01T10:00:00Z", lines_practiced: 9, last_line_id: "9" },
      ],
    }
    const accountB: Account = {
      ownerId: "own_account_B",
      dueIds: ["d"],
      saved: [
        { video_id: videoB, saved_at: "2026-11-21T10:00:00Z", lines_practiced: 1, last_line_id: null },
      ],
    }

    const pageA = await browser.newPage({ viewport: { width: 390, height: 844 } })
    const requestsA = await installAccount(pageA, accountA)
    await pageA.goto("/dashboard")
    await expect(pageA.getByTestId("vocab-due-count")).toHaveText("2")
    await expect(pageA.getByTestId("shadowing-video")).toHaveText(videoA)
    await expect(pageA.getByTestId("shadowing-progress")).toHaveText("2 lines practiced")
    await expect(pageA.getByTestId("shadowing-resume")).toHaveAttribute(
      "href",
      `/shadowing?video=${videoA}&line=2`,
    )
    await expect(pageA.getByText(videoB)).toHaveCount(0)

    const pageB = await browser.newPage({ viewport: { width: 390, height: 844 } })
    const requestsB = await installAccount(pageB, accountB)
    await pageB.goto("/dashboard")
    await expect(pageB.getByTestId("vocab-due-count")).toHaveText("1")
    await expect(pageB.getByTestId("shadowing-video")).toHaveText(videoB)
    await expect(pageB.getByText(videoA)).toHaveCount(0)

    for (const [label, requests] of [
      ["A", requestsA],
      ["B", requestsB],
    ] as const) {
      const reviewCalls = requests.filter((url) => url.includes("/vocabulary/review"))
      expect(reviewCalls.length, label).toBeGreaterThan(0)
      for (const url of reviewCalls) {
        for (const field of ["user_id", "owner", "subject", "account_id"]) {
          expect(url, `${label} ${field}`).not.toContain(`${field}=`)
        }
      }
    }
    await pageA.close()
    await pageB.close()
  })

  test("empty and loading states are honest and totals are never inferred", async ({
    page,
  }) => {
    const summaries = Promise.withResolvers<void>()
    await installAccount(page, {
      ownerId: "own_empty",
      dueIds: [],
      saved: [],
      waitForSummaries: summaries.promise,
    })
    try {
      await page.goto("/dashboard")
      await expect(page.getByTestId("vocab-loading")).toBeVisible()
      await expect(page.getByTestId("shadowing-loading")).toBeVisible()
    } finally {
      summaries.resolve()
    }
    await expect(page.getByTestId("vocab-empty")).toHaveText("Nothing due today.")
    await expect(page.getByTestId("shadowing-empty")).toHaveText("No saved videos yet")
    await expect(page.getByTestId("shadowing-library-entry")).toHaveAttribute(
      "href",
      "/shadowing/library",
    )
    await expect(page.getByTestId("shadowing-video")).toHaveCount(0)
    expect(await page.getByText(/of 24 sentences|of 8 lessons/).count()).toBe(0)
  })

  test("errors keep the card usable and Retry reloads real data", async ({ page }) => {
    let fail = true
    await page.route("**/api/v1/auth/config", (route) =>
      route.fulfill({ json: { enabled: true, post_login_path: "/" } }),
    )
    await page.route("**/api/v1/auth/me", (route) =>
      route.fulfill({
        json: {
          enabled: true,
          authenticated: true,
          owner_id: "own_retry",
          issuer: "synthetic",
          subject: "synthetic",
        },
      }),
    )
    await page.route("**/api/v1/vocabulary/catalog*", (route) =>
      route.fulfill({ json: catalogPage() }),
    )
    await page.route("**/api/v1/vocabulary/review*", (route) =>
      fail
        ? route.fulfill({ status: 500, json: { detail: "review failed" } })
        : route.fulfill({
            json: {
              items: [
                {
                  word_id: "a",
                  rating: "got_it",
                  reviewed_at: "2026-11-01T00:00:00Z",
                  due_at: "2020-01-01T00:00:00Z",
                },
              ],
              total: 1,
            },
          }),
    )
    await page.route("**/api/v1/shadowing/saved-videos", (route) =>
      route.fulfill({ status: 500, json: { detail: "library failed" } }),
    )
    await page.goto("/dashboard")
    await expect(page.getByTestId("vocab-error")).toBeVisible()
    await expect(page.getByTestId("shadowing-error")).toBeVisible()
    fail = false
    await page.getByTestId("vocab-retry").click()
    await expect(page.getByTestId("vocab-due-count")).toHaveText("1")
  })

  test("signed-out renders no account fetch and keeps both quick starts", async ({
    page,
  }) => {
    const requests = await installAccount(
      page,
      { ownerId: "own_never", dueIds: ["a"], saved: [] },
      { signedOut: true },
    )
    await page.goto("/dashboard")
    await expect(page.getByTestId("vocab-signed-out")).toBeVisible()
    await expect(page.getByTestId("shadowing-signed-out")).toBeVisible()
    expect(requests.filter((url) => url.includes("/vocabulary/review"))).toHaveLength(0)
    expect(requests.filter((url) => url.includes("/saved-videos"))).toHaveLength(0)
    await assertShellAt390(page)
  })

  test("keyboard form validates and opens the existing Studio", async ({ page }) => {
    await installAccount(page, {
      ownerId: "own_keyboard",
      dueIds: [],
      saved: [],
    })
    await page.route("**/api/v1/videos/*/transcript", (route) =>
      route.fulfill({ json: { video_id: "dQw4w9WgXcQ", sentences: [] } }),
    )
    await page.goto("/dashboard")
    const input = page.getByTestId("dashboard-youtube-input")
    await input.focus()
    expect(await input.evaluate((el) => el === document.activeElement)).toBe(true)
    await input.fill("not-a-youtube-url")
    await input.press("Enter")
    await expect(page.getByRole("alert")).toContainText("valid YouTube URL")
    await input.fill("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    await input.press("Enter")
    await page.waitForURL(/\/shadowing\?video=dQw4w9WgXcQ/)
    expect(new URL(page.url()).pathname).toBe("/shadowing")
  })
})

test.describe("flags off", () => {
  test("default-off flags show disabled cards, no account fetch, working quick starts", async ({
    page,
  }) => {
    const requests = await installAccount(page, {
      ownerId: "own_default_off",
      dueIds: ["a", "b"],
      saved: [{ video_id: "CCCCCCCCCCC", saved_at: "2026-11-20T10:00:00Z", lines_practiced: 3, last_line_id: "3" }],
    })
    await page.goto("/dashboard")
    await expect(page.getByTestId("vocab-unavailable")).toBeVisible()
    await expect(page.getByTestId("shadowing-unavailable")).toBeVisible()
    expect(requests.filter((url) => url.includes("/vocabulary/review"))).toHaveLength(0)
    expect(requests.filter((url) => url.includes("/saved-videos"))).toHaveLength(0)
    await assertShellAt390(page)
    await expect(page.getByTestId("dashboard-start-voice")).toHaveAttribute("href", "/voice")

    const input = page.getByTestId("dashboard-youtube-input")
    await input.fill("https://youtu.be/dQw4w9WgXcQ")
    await page.getByTestId("dashboard-practice-youtube").click()
    await page.waitForURL(/\/shadowing\?video=dQw4w9WgXcQ/)
  })

  test("Voice quick start only navigates to the existing entry", async ({ page }) => {
    await installAccount(page, { ownerId: "own_voice_link", dueIds: [], saved: [] })
    await page.goto("/dashboard")
    await page.getByTestId("dashboard-start-voice").click()
    await page.waitForURL(/\/voice$/)
  })
})
