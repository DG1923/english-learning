import { expect, test } from "@playwright/test"
import {
  VIDEO,
  VIDEO_URL,
  atShadowing,
  installMockYouTubePlayer,
  mockIdentity,
  mockLibrary,
  mockTranscript,
} from "./shadowing-followup-helpers"

test.describe("S09 #86 follow-up — newest purposeful line (flag on)", () => {
  test("revisiting line 2 after line 5 moves Resume and keeps two distinct lines after reopen", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, true)
    await mockLibrary(page)

    await page.goto("/shadowing/library")
    await page.getByTestId("library-url-input").fill(VIDEO_URL)
    await page.getByTestId("library-start").click()
    await expect.poll(() => atShadowing(page)).toBe(`/shadowing?video=${VIDEO}`)
    await expect(page.getByText("Sentence 1 of 5")).toBeVisible()

    await page.getByRole("button", { name: /second sentence/ }).click()
    await expect(page.getByText("Sentence 2 of 5")).toBeVisible()
    await page.getByRole("button", { name: /fifth sentence/ }).click()
    await expect(page.getByText("Sentence 5 of 5")).toBeVisible()
    // Revisiting an already counted line is purposeful and owns Resume now.
    await page.getByRole("button", { name: /second sentence/ }).click()
    await expect(page.getByText("Sentence 2 of 5")).toBeVisible()

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("saved-video-row")).toContainText("2 lines practiced")
    const resume = `/shadowing?video=${VIDEO}&line=2`
    await expect(page.getByTestId("library-resume")).toHaveAttribute("href", resume)

    // Persistent reopen: a fresh page load still points at the revisited line.
    await page.reload()
    await expect(page.getByTestId("library-resume")).toHaveAttribute("href", resume)
    await page.getByTestId("library-resume").click()
    await expect.poll(() => atShadowing(page)).toBe(resume)
    await expect(page.getByText("Sentence 2 of 5")).toBeVisible()
  })

  test("exact retries do not double count or displace the latest selection", async ({
    page,
  }) => {
    await installMockYouTubePlayer(page)
    await mockTranscript(page)
    await mockIdentity(page, true)
    await mockLibrary(page)

    await page.goto("/shadowing/library")
    await page.getByTestId("library-url-input").fill(VIDEO_URL)
    await page.getByTestId("library-start").click()
    await expect.poll(() => atShadowing(page)).toBe(`/shadowing?video=${VIDEO}`)

    await page.getByRole("button", { name: /second sentence/ }).click()
    await page.getByRole("button", { name: /second sentence/ }).click()
    await page.getByRole("button", { name: /fifth sentence/ }).click()
    await page.getByRole("button", { name: /fifth sentence/ }).click()
    await page.getByRole("button", { name: /second sentence/ }).click()

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("saved-video-row")).toContainText("2 lines practiced")
    await expect(page.getByTestId("library-resume")).toHaveAttribute(
      "href",
      `/shadowing?video=${VIDEO}&line=2`,
    )
  })

  test("sign-in from /shadowing/library returns to the Library", async ({ page }) => {
    let authenticated = false
    await mockIdentity(page, () => authenticated)
    await mockLibrary(page)
    await page.route("**/api/v1/auth/login", (route) => {
      authenticated = true
      return route.fulfill({ status: 302, headers: { location: "/" }, body: "" })
    })

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("page-shadowing-library")).toBeVisible()
    await expect(page.getByTestId("identity-signin")).toBeVisible()
    await page.getByTestId("identity-signin").click()

    await expect.poll(() => new URL(page.url()).pathname).toBe("/shadowing/library")
    await expect(page.getByTestId("page-shadowing-library")).toBeVisible()
    await expect(page.getByTestId("nav-shadowing")).toHaveAttribute("aria-current", "page")
  })
})
