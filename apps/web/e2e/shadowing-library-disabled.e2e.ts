import { expect, test } from "@playwright/test"
import {
  VIDEO_URL,
  atShadowing,
  installMockYouTubePlayer,
  mockIdentity,
  mockTranscript,
  watchLibraryCalls,
} from "./shadowing-followup-helpers"

// This file runs twice: once with VITE_ENABLE_SHADOWING_LIBRARY unset and once
// with it explicitly "false". Both must emit zero saved-videos API calls.
async function practiceOneLine(page: import("@playwright/test").Page) {
  await page.locator("#youtube-url").fill(VIDEO_URL)
  await page.getByRole("button", { name: "Load video" }).click()
  await expect(page.getByText("Sentence 1 of 5")).toBeVisible()
  await page.getByRole("button", { name: /second sentence/ }).click()
  await expect(page.getByText("Sentence 2 of 5")).toBeVisible()
}

test.describe("S09 #86 follow-up — library flag off", () => {
  test("signed-in Studio has no entry point and emits zero library calls", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, true)
    const calls = await watchLibraryCalls(page)

    await page.goto("/shadowing")
    await expect(page.getByTestId("shadowing-library-link")).toHaveCount(0)
    await practiceOneLine(page)
    expect(calls).toEqual([])
  })

  test("signed-out Studio emits zero library calls and still loads/practices", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, false)
    const calls = await watchLibraryCalls(page)

    await page.goto("/shadowing")
    await expect(page.getByTestId("shadowing-library-link")).toHaveCount(0)
    await practiceOneLine(page)
    expect(calls).toEqual([])
  })

  test("/shadowing/library falls back to Studio and stays call-free through sign-in", async ({
    page,
  }) => {
    let authenticated = false
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, () => authenticated)
    const calls = await watchLibraryCalls(page)
    await page.route("**/api/v1/auth/login", (route) => {
      authenticated = true
      return route.fulfill({ status: 302, headers: { location: "/" }, body: "" })
    })

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("page-shadowing-library")).toHaveCount(0)
    await expect(page.getByRole("button", { name: "Load video" })).toBeVisible()
    await expect(page.getByTestId("shadowing-library-link")).toHaveCount(0)

    await page.getByTestId("identity-signin").click()
    await expect.poll(() => new URL(page.url()).pathname).toBe("/shadowing/library")
    await expect(page.getByRole("button", { name: "Load video" })).toBeVisible()
    await practiceOneLine(page)
    expect(atShadowing(page)).toBe("/shadowing/library")
    expect(calls).toEqual([])
  })
})
