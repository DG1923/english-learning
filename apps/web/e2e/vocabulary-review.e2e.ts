import { expect, test, type Page } from "@playwright/test"

// S04 #64 — real same-origin authenticated review against a real backend with
// an isolated SQLite file and a signed synthetic issuer (accounts a and b).
// No fixture gateway: VITE_VOCABULARY_REVIEW_FIXTURE is deliberately unset.
test.describe.configure({ mode: "serial" })

async function openVocabulary(page: Page) {
  await page.goto("/vocabulary/study")
  await expect(page.getByTestId("vocab-page")).toBeVisible()
  await expect(page.getByTestId("vocab-card")).toBeVisible()
}

/** Reach a control with real Tab presses, as in the reported reproduction. */
async function focusViaTab(page: Page, testId: string, maxTabs = 30) {
  const target = page.getByTestId(testId)
  for (let step = 0; step < maxTabs; step += 1) {
    await page.keyboard.press("Tab")
    if (await target.evaluate((el) => el === document.activeElement)) return
  }
  throw new Error(`could not reach ${testId} with Tab in ${maxTabs} presses`)
}

/** The only goto is the starting page; the return from sign-in is automatic. */
async function signIn(
  page: Page,
  account: "a" | "b",
  activation: "click" | "keyboard" = "click",
) {
  await openVocabulary(page)
  await expect(page.getByTestId("identity-signin")).toBeVisible()

  const signInLink = page.getByTestId("identity-signin")
  if (activation === "keyboard") {
    await focusViaTab(page, "identity-signin")
    await expect(signInLink).toBeFocused()
    await page.keyboard.press("Enter")
  } else {
    await signInLink.click()
  }

  const accountLink = page.locator(`#login-${account}`)
  await expect(accountLink).toBeVisible()
  if (activation === "keyboard") {
    await accountLink.focus()
    await expect(accountLink).toBeFocused()
    await page.keyboard.press("Enter")
  } else {
    await accountLink.click()
  }

  // Direct return: the callback's fixed landing is "/", but the one-time
  // non-sensitive marker brings the user straight back to the starting page.
  await expect(page).toHaveURL(/\/vocabulary\/study$/)
  await expect(page.getByTestId("vocab-page")).toBeVisible()
  await expect(page.getByTestId("identity-owner")).toBeVisible()
}

async function reveal(page: Page) {
  const button = page.getByTestId("vocab-reveal")
  if (await button.getAttribute("aria-expanded") === "false") await button.click()
}

async function signOut(page: Page) {
  await page.getByTestId("identity-signout").click()
  await expect(page.getByTestId("identity-signin")).toBeVisible()
}

/** Assert the element at the link's center really is the link, not an overlay. */
async function expectRealHitTarget(page: Page, testId: string) {
  const locator = page.getByTestId(testId)
  await locator.scrollIntoViewIfNeeded()
  await expect(locator).toBeVisible()
  const box = await locator.boundingBox()
  expect(box, `${testId} must have a layout box`).not.toBeNull()
  const topmostIsTarget = await page.evaluate(
    ({ id, x, y }) => {
      const target = document.querySelector(`[data-testid="${id}"]`)
      const hit = document.elementFromPoint(x, y)
      return !!target && !!hit && (hit === target || target.contains(hit))
    },
    { id: testId, x: box!.x + box!.width / 2, y: box!.y + box!.height / 2 },
  )
  expect(topmostIsTarget, `${testId} center must be the real hit target`).toBe(true)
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
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)

  await page.getByRole("button", { name: /Vocabulary Hub/ }).click()
  await page.getByRole("radio", { name: "IELTS" }).check({ force: true })
  await page.getByRole("radio", { name: "B1" }).check({ force: true })
  await page.getByTestId("vocab-start-study").click()
  await page.getByText("Information", { exact: false }).click()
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

test("click sign-in returns directly to Vocabulary and nav/identity have real hit targets at 390px", async ({
  page,
}) => {
  await openVocabulary(page)
  await expectRealHitTarget(page, "identity-signin")
  await expectRealHitTarget(page, "nav-voice")
  await expectRealHitTarget(page, "nav-vocabulary")

  await signIn(page, "a")
  await expectRealHitTarget(page, "identity-owner")
  await expectRealHitTarget(page, "identity-signout")
  await expectRealHitTarget(page, "nav-voice")
  await expectRealHitTarget(page, "nav-vocabulary")

  // Reproduce the blocker: reach the signed-in root through the normal nav,
  // where the old fixed overlay used to cover Voice and Vocabulary.
  await page.getByTestId("nav-shadowing").click()
  await expect.poll(() => new URL(page.url()).pathname).toBe("/shadowing")
  await expectRealHitTarget(page, "nav-voice")
  await expectRealHitTarget(page, "nav-vocabulary")
  await expectRealHitTarget(page, "identity-signout")

  // Keyboard activation from the root still reaches Vocabulary.
  const vocabLink = page.getByTestId("nav-vocabulary")
  await vocabLink.focus()
  await expect(vocabLink).toBeFocused()
  await page.keyboard.press("Enter")
  await expect.poll(() => new URL(page.url()).pathname).toBe("/vocabulary")
  await expect(page.getByTestId("vocab-page")).toBeVisible()
  await expectRealHitTarget(page, "vocab-start-study")
})

test("keyboard sign-in returns directly to Vocabulary and sign-out is keyboard accessible", async ({
  page,
}) => {
  await signIn(page, "a", "keyboard")
  await expect(page).toHaveURL(/\/vocabulary\/study$/)
  await expect(page.getByTestId("identity-owner")).toBeVisible()
  await expectRealHitTarget(page, "identity-signout")

  const signOutButton = page.getByTestId("identity-signout")
  await signOutButton.focus()
  await expect(signOutButton).toBeFocused()
  await page.keyboard.press("Enter")
  await expect(page.getByTestId("identity-signin")).toBeVisible()
  await expectRealHitTarget(page, "identity-signin")
})

test("saves through the real API and restores the server word id and due date after reload", async ({
  page,
}) => {
  await signIn(page, "a")
  await expect(page.getByTestId("vocab-again")).toBeDisabled()

  await reveal(page)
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

  await reveal(page)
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

  await reveal(page)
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
  await reveal(page)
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
  await reveal(page)
  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/already recorded/i)
  await expect(page.getByTestId("vocab-review-retry")).toHaveCount(0)
  await expect(page.getByTestId("vocab-due")).toHaveCount(0)

  await reveal(page)
  await page.getByTestId("vocab-got-it").click()
  await expect(page.getByTestId("vocab-review-notice")).toContainText(/saved/i)
  expect(keys).toHaveLength(2)
  expect(keys[1]).not.toBe(keys[0])
  await page.unroute("**/api/v1/vocabulary/review")
})

test("catalog failure is retryable without losing the signed-in account", async ({
  page,
}) => {
  await signIn(page, "a")
  const owner = await page.getByTestId("identity-owner").innerText()
  let catalogUnavailable = true
  await page.route("**/api/v1/vocabulary/catalog?*", async (route) => {
    if (!catalogUnavailable) {
      await route.continue()
      return
    }
    await route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Catalog is temporarily unavailable." }),
    }).catch(() => undefined)
  })

  await page.reload()
  await expect(page.getByTestId("vocab-error")).toBeVisible()
  await expect(page.getByTestId("vocab-error")).toContainText(
    "Catalog is temporarily unavailable.",
  )
  catalogUnavailable = false
  await page.getByTestId("vocab-retry").click()
  await expect(page.getByTestId("vocab-card")).toBeVisible()
  await expect(page.getByTestId("identity-owner")).toHaveText(owner)
})

test("the Study return button stays clear of the sticky nav when opened from a scrolled row", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 500 })
  await page.goto("/vocabulary")
  const lastWord = page.getByRole("table").getByRole("button").last()
  await lastWord.scrollIntoViewIfNeeded()
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0)
  await lastWord.click()
  const back = page.getByRole("button", { name: /Vocabulary Hub/ })
  await expect(back).toBeVisible()
  const nav = await page.getByTestId("app-nav").boundingBox()
  const button = await back.boundingBox()
  expect(button!.y).toBeGreaterThanOrEqual(nav!.y + nav!.height)
  await back.click()
  await expect(page.getByRole("heading", { name: "Vocabulary", exact: true })).toBeVisible()
})
