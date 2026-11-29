import { expect, type Page, test } from "@playwright/test"

async function prepareVoicePage(page: Page) {
  await page.route("**/api/voice/sessions", (route) => route.fulfill({ json: {
    session_id: "session-lifecycle-1",
    owner_token: "session-lifecycle-1-owner",
    doc_lease: "session-lifecycle-1-doc",
    briefing: { topic: "travel", target_phrases: [] },
  } }))
  await page.route("**/api/livekit/token", (route) => route.fulfill({ status: 503 }))
  await page.route("**/api/voice/sessions/*/heartbeat", (route) =>
    route.fulfill({ json: { active: true } }))
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: { getUserMedia: async () => ({ getTracks: () => [{ stop() {} }] }) },
    })
    Object.defineProperty(navigator, "sendBeacon", {
      configurable: true,
      value: (url: string) => {
        const beacons = JSON.parse(localStorage.getItem("voice-end-beacons") || "[]")
        localStorage.setItem("voice-end-beacons", JSON.stringify([...beacons, url]))
        return true
      },
    })
  })
}

async function startVoice(page: Page) {
  await page.goto("/voice")
  await page.getByRole("button", { name: "Start practice" }).click()
  await expect(page.getByRole("button", { name: "End session" })).toBeVisible()
}

test("leaving Voice Practice ends the session; switching tabs does not", async ({ page }) => {
  await prepareVoicePage(page)
  await startVoice(page)
  await page.evaluate(() => {
    Object.defineProperty(document, "visibilityState", { configurable: true, value: "hidden" })
    document.dispatchEvent(new Event("visibilitychange"))
  })
  expect(await page.evaluate(() => localStorage.getItem("voice-end-beacons"))).toBeNull()

  await page.goto("/")
  await expect.poll(() => page.evaluate(() => localStorage.getItem("voice-end-beacons"))).toBe(
    JSON.stringify(["/api/voice/sessions/session-lifecycle-1/end"]),
  )
})

test("leaving the Voice Practice route ends its session", async ({ page }) => {
  await prepareVoicePage(page)
  await startVoice(page)
  await page.evaluate(() => {
    history.pushState({}, "", "/")
    window.dispatchEvent(new PopStateEvent("popstate"))
  })
  await expect(page.getByRole("button", { name: "Start practice" })).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => localStorage.getItem("voice-end-beacons"))).toBe(
    JSON.stringify(["/api/voice/sessions/session-lifecycle-1/end"]),
  )
})
