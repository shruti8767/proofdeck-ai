import { expect, test } from "@playwright/test";

test("sample report to edited deck, evidence, export and dashboard", async ({ page }, testInfo) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Try the demo" }).click();
  await expect(
    page.getByRole("heading", { name: "Presentation settings" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Modern Dark" }).click();
  await page.getByRole("button", { name: "Generate outline" }).click();
  await page
    .getByLabel("Outline title 3", { exact: true })
    .fill("Reporting scope");
  await page.getByRole("button", { name: "Generate slides" }).click();
  await expect(page.getByRole("heading", { name: "Edit slide" })).toBeVisible();
  await page.getByRole("button", { name: /Slide \d+: Generation mix/ }).click();
  await page
    .getByLabel("Bullet points")
    .fill("Wind supplied 99% of total electricity in 2025.");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(
    page.getByText("Changes saved and evidence updated."),
  ).toBeVisible();
  await page.getByRole("button", { name: "Verification", exact: true }).click();
  await page.getByRole("button", { name: "Run verification" }).click();
  await expect(page.getByText("Verification complete.")).toBeVisible();
  await page.getByLabel("Filter claims").selectOption("Conflicting");
  await expect(
    page.getByRole("heading", {
      name: "Wind supplied 99% of total electricity in 2025.",
    }),
  ).toBeVisible();
  await expect(page.locator("blockquote")).toContainText("46%");
  const downloading = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export PPTX" }).click();
  const file = await downloading;
  expect(file.suggestedFilename()).toMatch(/\.pptx$/);
  await file.saveAs(testInfo.outputPath("judge-export.pptx"));
  expect(await file.failure()).toBeNull();
  await page.getByRole("button", { name: "Details", exact: true }).click();
  await expect(
    page.getByRole("link", { name: "Original document" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Dashboard" }).click();
  await page
    .getByRole("link", { name: /Renewable energy outlook.*8 slides/ })
    .click();
  await expect(
    page.getByRole("button", { name: /Slide 3: Reporting scope/ }),
  ).toBeVisible();
});

test("upload a private TXT and open a saved presentation at mobile width", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/create");
  await page
    .getByLabel("Source file")
    .setInputFiles({
      name: "operations.txt",
      mimeType: "text/plain",
      buffer: Buffer.from(
        "Operations\nThe team delivered 15 projects in 2025.\n\nCustomers\nThe studio served 12 customers in 2025.",
      ),
    });
  await page.getByLabel("Presentation title").fill("Operations review");
  await page.getByRole("button", { name: "Generate outline" }).click();
  await page.getByRole("button", { name: "Generate slides" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Operations review",
      exact: true,
      level: 1,
    }),
  ).toBeVisible();
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(391);
});
