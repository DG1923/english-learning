import { expect, test } from "@playwright/test"
import { RACE_VIDEO, installRaceStubs } from "./shadowing-race-helpers"

test.describe("S09 #86 — required races (flag on, dedicated port)", () => {
  test("a line click made during a delayed save is persisted once setup completes", async ({ page }) => {
    const { calls, arrivals } = await installRaceStubs(page, { saveDelayMs: 500 })
    await page.goto(`/shadowing?video=${RACE_VIDEO}`)
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()
    // The click happens while the save request is still in flight.
    await page.getByRole("button", { name: /earlier clicked sentence/ }).click()

    await expect.poll(() => arrivals).toEqual(["2"])
    await expect.poll(() => calls).toContain("line:2")

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("saved-video-row")).toContainText("1 line practiced")
    await expect(page.getByTestId("library-resume")).toHaveAttribute(
      "href",
      `/shadowing?video=${RACE_VIDEO}&line=2`,
    )
  })

  test("an earlier delayed request cannot displace the later click as Resume", async ({ page }) => {
    const { arrivals, calls } = await installRaceStubs(page, {
      lineDelayMs: (line) => (line === "2" ? 300 : 0),
    })
    await page.goto(`/shadowing?video=${RACE_VIDEO}`)
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()
    await page.getByRole("button", { name: /earlier clicked sentence/ }).click()
    await page.getByRole("button", { name: /later clicked sentence/ }).click()

    // Arrival order is inverted: line 9 is processed before line 2.
    await expect.poll(() => arrivals).toEqual(["9", "2"])
    expect(calls).toContain("line:9")
    expect(calls).toContain("line:2")

    await page.goto("/shadowing/library")
    await expect(page.getByTestId("saved-video-row")).toContainText("2 lines practiced")
    await expect(page.getByTestId("library-resume")).toHaveAttribute(
      "href",
      `/shadowing?video=${RACE_VIDEO}&line=9`,
    )
  })

  test("a genuine save failure is bounded and fabricates no progress", async ({ page }) => {
    const { calls } = await installRaceStubs(page, { saveStatus: 500 })
    await page.goto(`/shadowing?video=${RACE_VIDEO}`)
    await expect(page.getByText("Sentence 1 of 3")).toBeVisible()
    await page.getByRole("button", { name: /earlier clicked sentence/ }).click()

    await expect(page.getByTestId("library-save-error")).toBeVisible()
    await expect.poll(() => calls).toEqual(["save"])
    await page.goto("/shadowing/library")
    await expect(page.getByTestId("library-empty")).toBeVisible()
  })
})
