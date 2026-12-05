import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("theme", "light"));
});

test("map loads", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("region", { name: "Map" })).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
});

test("search works and the area drawer opens", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("searchbox", { name: /postcode/i }).fill("7471");
  const option = page.getByRole("option", { name: /7471/ }).first();
  await expect(option).toBeVisible();
  await option.click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText("7471");
});

test("dark mode toggles", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).not.toHaveClass(/dark/);
  await page.locator("#theme-toggle").click();
  await expect(page.locator("html")).toHaveClass(/dark/);
});

test("mobile layout keeps search and map", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("searchbox")).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
});

test("area hash opens the drawer", async ({ page }) => {
  await page.goto("/#area=" + encodeURIComponent("pc4:7471:Coteq"));
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText("7471");
});

test("screenshots", async ({ page }) => {
  test.skip(!process.env.SHOTS, "local screenshot run");
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await page.getByRole("searchbox").fill("7471");
  await expect(page.getByRole("option", { name: /7471/ }).first()).toBeVisible();
  await page.locator(".maplibregl-canvas").waitFor();
  await page.waitForTimeout(400);
  await page.screenshot({ path: "../docs/images/ui-map.png" });
  await page.getByRole("option", { name: /7471/ }).first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.screenshot({ path: "../docs/images/ui-area.png" });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await page.locator("#theme-toggle").click();
  await page.screenshot({ path: "../docs/images/ui-dark.png" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "../docs/images/ui-mobile.png" });
});
