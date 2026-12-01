import { expect, test } from "@playwright/test";

test("editing the region and omitting an exception keeps the original passages visible for review", async ({
  page,
}) => {
  const production = "Production reached 46 GWh in 2025.";
  const qualified = "The target was met except in the southern region.";
  await page.goto("/create");
  await page.getByLabel("Source file").setInputFiles({
    name: "regions.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      `North region\n${production}\n\nOperations\n${qualified}`,
    ),
  });
  await page.getByLabel("Presentation title").fill("Reporting results");
  await page.getByRole("button", { name: "Generate outline" }).click();
  await page.getByRole("button", { name: "Generate slides" }).click();
  await page.getByRole("button", { name: /^Slide 3:/ }).click();
  await page.getByLabel("Slide title", { exact: true }).fill("South region");
  await page
    .getByLabel("Bullet points")
    .fill(production + "\nThe target was met.");
  await page.getByRole("button", { name: "Verification", exact: true }).click();
  await page.getByLabel("Filter claims").selectOption("Needs Review");
  const results = page
    .getByRole("article")
    .filter({
      has: page.getByRole("button", { name: "Slide 3", exact: true }),
    });
  const region = results.filter({
    has: page.getByRole("heading", { name: production, exact: true }),
  });
  await expect(region.locator("blockquote")).toContainText(production);
  await expect(region.locator("cite")).toContainText("North region");
  const exception = results.filter({
    has: page.getByRole("heading", {
      name: "The target was met.",
      exact: true,
    }),
  });
  await expect(exception.locator("blockquote")).toContainText(qualified);
});
