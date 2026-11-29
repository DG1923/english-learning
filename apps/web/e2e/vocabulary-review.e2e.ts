import { expect, test, type Page } from "@playwright/test"

// S04 #64 — real same-origin authenticated review against a real backend with
// an isolated SQLite file and a signed synthetic issuer (accounts a and b).
// No fixture gateway: VITE_VOCABULARY_REVIEW_FIXTURE is deliberately unset.
test.describe.configure({ mode: "serial" })

async function openVocabulary(page: Page) {
  await page.goto("/vocabulary")
  await expect(page.getByTestId("vocab-page")).toBeVisible()
  await expect(page.getByTestId("vocab-card")).toBeVisible()
}

async function signIn(page: Page, account: "a" | "b") {
  await page.goto("/api/v1/auth/login")
  await expect(page.locator(`#login-${account}`)).toBeVisible()
  await page.locator(`#login-${account}`).click()
  await page.waitForURL("http://127.0.0.1:5251/")
  await openVocabulary(page)
  await expect(page.getByTestId("identity-owner")).toBeVisible()
}

async function signOut(page: Page) {
  await page.getByTestId("identity-signout").click()
  await expect(page.getByTestId("identity-signin")).toBeVisible()
}

/** Move to a card this account has never reviewed in this run. */
async function goToFreshCard(page: Page) {
  for (let step = 0; step < 10; step += 1) {
    if ((await page.getByTestId("vocab-due").count()) === 0) return
    await page.getByTestId("vocab-next").click()
  }
  throw new Error("no unreviewed card found on the current page")
}

test("signed-out state is honest while catalog filtering, real audio and 390px layout still work", async ({
  page,
}) => {
  await openVocabulary(page)
  await expect(page.getByTestId("identity-signin")).toBeVisible()
  await expect(page.getByTestId("vocab-again")).toBeDisabled()
  await expect(page.getByTestId("vocab-got-it")).toBeDisabled()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/sign in/i)
  await expect(page.getByTestId("vocab-practice-note")).toContainText(/sign in/i)
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)

  await page.getByRole("radio", { name: "IELTS" }).check({ force: true })
  await page.getByRole("radio", { name: "B1" }).check({ force: true })
  await expect(page.getByTestId("vocab-exam-tags")).toContainText("IELTS")
  await expect(page.getByTestId("vocab-cefr")).toHaveText("B1")

  const audioResponse = page.waitForResponse(
    (response) =>
      response.url().includes("/vocabulary/catalog/") &&
      response.url().endsWith("/audio") &&
      response.status() === 200,
  )
  await page.getByTestId("vocab-listen").click()
  await audioResponse
  const audio = page.getByTestId("vocab-audio")
  await expect
    .poll(() => audio.evaluate((element) => (element as HTMLAudioElement).paused))
    .toBe(false)
  await expect
    .poll(() =>
      audio.evaluate((element) => (element as HTMLAudioElement).currentTime),
    )
    .toBeGreaterThan(0)

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
  await page.screenshot({ path: "test-results/vocabulary-live-signed-out-390.png" })
})

test("saves through the real API and restores the server word id and due date after reload", async ({
  page,
}) => {
  await signIn(page, "a")
  await expect(page.getByTestId("vocab-account")).toContainText(/^own_/)
  await expect(page.getByTestId("vocab-again")).toBeEnabled()

  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/saved/i)

  // The UI advances after the confirmed save; step back to inspect the record.
  await page.getByTestId("vocab-prev").click()
  const due = page.getByTestId("vocab-due")
  await expect(due).toBeVisible()
  await expect(due).toContainText(/saved/i)
  const wordId = await due.getAttribute("data-word-id")
  const dueAt = await due.getAttribute("data-due-at")
  expect(wordId).toMatch(/^s04-b\d-/)
  expect(dueAt).toMatch(/Z$/)

  await page.reload()
  await expect(page.getByTestId("vocab-card")).toBeVisible()
  await expect(page.getByTestId("vocab-due")).toHaveAttribute("data-word-id", wordId!)
  await expect(page.getByTestId("vocab-due")).toHaveAttribute("data-due-at", dueAt!)
  await page.screenshot({ path: "test-results/vocabulary-live-saved-390.png" })
})

test("sign-out clears in-memory progress and a different account starts clean", async ({
  page,
}) => {
  await signIn(page, "a")
  const ownerA = (await page.getByTestId("identity-owner").innerText()).trim()

  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/saved/i)
  await page.getByTestId("vocab-prev").click()
  const dueA = await page.getByTestId("vocab-due").getAttribute("data-due-at")

  await signOut(page)
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)
  await expect(page.getByTestId("vocab-again")).toBeDisabled()

  await signIn(page, "b")
  const ownerB = (await page.getByTestId("identity-owner").innerText()).trim()
  expect(ownerB).not.toBe(ownerA)
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)

  await page.getByTestId("vocab-again").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/saved/i)
  await page.getByTestId("vocab-prev").click()
  const dueB = await page.getByTestId("vocab-due").getAttribute("data-due-at")
  expect(dueB).not.toBe(dueA)

  await signOut(page)
  await signIn(page, "a")
  await expect(page.getByTestId("vocab-due")).toHaveAttribute("data-due-at", dueA!)
})

test("retries a failed command with the same idempotency key and advances only on success", async ({
  page,
}) => {
  await signIn(page, "a")
  const keys: string[] = []
  let failOnce = true
  await page.route("**/api/v1/vocabulary/review", async (route) => {
    if (route.request().method() !== "POST") return route.continue()
    const body = JSON.parse(route.request().postData() ?? "{}") as {
      idempotency_key: string
    }
    keys.push(body.idempotency_key)
    if (failOnce) {
      failOnce = false
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "temporarily unavailable" }),
      })
      return
    }
    await route.continue()
  })

  await goToFreshCard(page)
  const wordBefore = (await page.getByTestId("vocab-word").innerText()).trim()
  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/not saved/i)
  await expect(page.getByTestId("vocab-review-retry")).toBeVisible()
  expect((await page.getByTestId("vocab-word").innerText()).trim()).toBe(wordBefore)
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)

  await page.getByTestId("vocab-review-retry").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/saved/i)
  expect(keys).toHaveLength(2)
  expect(keys[1]).toBe(keys[0])
  await page.unroute("**/api/v1/vocabulary/review")
})

test("a 409 conflict is not reported as saved and the next command gets a fresh key", async ({
  page,
}) => {
  await signIn(page, "a")
  const keys: string[] = []
  let conflictOnce = true
  await page.route("**/api/v1/vocabulary/review", async (route) => {
    if (route.request().method() !== "POST") return route.continue()
    const body = JSON.parse(route.request().postData() ?? "{}") as {
      idempotency_key: string
    }
    keys.push(body.idempotency_key)
    if (conflictOnce) {
      conflictOnce = false
      await route.fulfill({
        status: 409,
        contentType: "application/json",
        body: JSON.stringify({ detail: "idempotency_key already used with different payload" }),
      })
      return
    }
    await route.continue()
  })

  await goToFreshCard(page)
  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/already recorded/i)
  await expect(page.getByTestId("vocab-review-retry")).toHaveCount(0)
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)

  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/saved/i)
  expect(keys).toHaveLength(2)
  expect(keys[1]).not.toBe(keys[0])
  await page.unroute("**/api/v1/vocabulary/review")
})

test("catalog failure is retryable without losing the signed-in account", async ({
  page,
}) => {
  let failOnce = true
  await page.route("**/api/v1/vocabulary/catalog?*", async (route) => {
    if (failOnce) {
      failOnce = false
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
  await page.unroute("**/api/v1/vocabulary/catalog?*")
  await page.getByTestId("vocab-retry").click()
  await expect(page.getByTestId("vocab-card")).toBeVisible()
  await expect(page.getByTestId("identity-signin")).toBeVisible()
})
