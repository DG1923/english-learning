// E2E smoke: session open/close như user thật (TC-10 path).
// Yêu cầu: backend :8000 + web dev :5173 đang chạy.
import { expect, test } from "@playwright/test";

test("voice smoke: start practice -> session ready hoặc error rõ ràng", async ({
  page,
}) => {
  await page.goto("/voice");
  const start = page.getByRole("button", { name: "Start practice" });
  await expect(start).toBeVisible();
  await start.click();
  // Không treo ở Starting…: phải ra ready (briefing) hoặc báo lỗi gọn.
  await expect(
    page
      .locator('[data-testid="mission-briefing"], [role="alert"]')
      .first(),
  ).toBeVisible({ timeout: 15_000 });
  // Dọn session để test sau không ăn 409 (backend chỉ cho 1 phiên active).
  const end = page.getByRole("button", { name: "End session" });
  if (await end.isVisible()) {
    await end.click();
    await expect(
      page.getByRole("button", { name: "Start practice" }),
    ).toBeVisible({ timeout: 10_000 });
  }
});

test("voice smoke: end session dọn sạch", async ({ page }) => {
  await page.goto("/voice");
  await page.getByRole("button", { name: "Start practice" }).click();
  const end = page.getByRole("button", { name: "End session" });
  await expect(end).toBeVisible({ timeout: 15_000 });
  await end.click();
  await expect(
    page.getByRole("button", { name: "Start practice" }),
  ).toBeVisible({ timeout: 10_000 });
});
