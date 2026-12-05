import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("theme", "light"));
});

test("map loads", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("region", { name: "Map" })).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
});

test("search opens the detail panel", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("searchbox", { name: /postcode/i }).fill("7471");
  const option = page.getByRole("option", { name: /7471/ }).first();
  await expect(option).toBeVisible();
  await option.click();
  const detail = page.getByRole("complementary", { name: "Area detail" });
  await expect(detail).toBeVisible();
  await expect(detail).toContainText("7471");
  await expect(detail).toContainText("MW");
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("dark mode toggles and the page has no stray code", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).not.toHaveClass(/dark/);
  await page.locator("#theme-toggle").click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.getByRole("tab", { name: "Changes" }).click();
  await expect(page.getByRole("heading", { name: "No colour changes yet" })).toBeVisible();
});

test("places can be filtered and data is translated", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Places" }).click();
  await page.getByRole("searchbox", { name: "Filter places" }).fill("Hof");
  await expect(page.getByRole("button", { name: /Hof/ }).first()).toBeVisible();
  await page.locator("#lang-toggle").click();
  await page.getByRole("tab", { name: "Gegevens" }).click();
  await expect(page.getByRole("heading", { name: "Uitvoer" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Meldingen" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Kopieer" })).toBeVisible();
  await expect(page.getByText("This grade is not an official score")).toHaveCount(0);
});

test("mobile layout keeps search and map", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("searchbox")).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
});

test("area hash opens the detail panel", async ({ page }) => {
  await page.goto("/#area=" + encodeURIComponent("pc4:7471:Coteq"));
  await expect(page.getByRole("complementary", { name: "Area detail" })).toBeVisible();
  await expect(page.getByRole("complementary", { name: "Area detail" })).toContainText("7471");
});

test("screenshots", async ({ page }) => {
  test.skip(!process.env.SHOTS, "local screenshot run");
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await page.getByRole("searchbox").fill("7471");
  await page.getByRole("option", { name: /7471/ }).first().click();
  await expect(page.getByRole("complementary", { name: "Area detail" })).toBeVisible();
  await page.locator(".maplibregl-canvas").waitFor();
  await page.waitForTimeout(700);
  await page.screenshot({ path: "../docs/images/after-map-detail-light.png" });
  await page.getByRole("tab", { name: "Places" }).click();
  await page.screenshot({ path: "../docs/images/after-places-light.png" });
  await page.locator("#theme-toggle").click();
  await page.screenshot({ path: "../docs/images/after-places-dark.png" });
  await page.getByRole("tab", { name: "Map" }).click();
  await page.waitForTimeout(700);
  await page.screenshot({ path: "../docs/images/after-map-detail-dark.png" });
});
