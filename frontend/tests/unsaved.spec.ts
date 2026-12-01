import { expect, test, type Page } from "@playwright/test";

async function openDeck(page: Page) {
  const headers = { "X-ProofDeck": "studio" };
  await page.request.post("/api/session", { headers });
  const document = await (
    await page.request.post("/api/samples/energy", { headers })
  ).json();
  const config = {
    document_id: document.id,
    title: "Navigation regression",
    slide_count: 8,
  };
  const outline = await (
    await page.request.post("/api/presentations/generate-outline", {
      headers,
      data: config,
    })
  ).json();
  const response = await page.request.post("/api/presentations/generate", {
    headers,
    data: { ...config, outline: outline.outline },
  });
  expect(response.status()).toBe(201);
  const deck = await response.json();
  await page.goto("/workspace");
  await page
    .getByRole("link", { name: /Navigation regression.*8 slides/ })
    .click();
  await expect(page.getByLabel("Slide title", { exact: true })).toHaveValue(
    deck.slides[0].title,
  );
  return deck.slides[0].title as string;
}

test("dirty internal navigation offers stay, discard and save, and saved edits survive reload", async ({
  page,
}) => {
  const original = await openDeck(page);
  const field = page.getByLabel("Slide title", { exact: true });
  const dashboard = page.getByRole("link", { name: "Dashboard" });
  const modal = page.getByRole("dialog", {
    name: "Leave with unsaved changes?",
  });
  await field.fill("Draft title");
  await expect(
    page.getByText(/slides · Professional · Unsaved changes/),
  ).toBeVisible();
  await page.getByRole("link", { name: "Documents", exact: true }).click();
  await expect(modal).toBeVisible();
  await modal.getByRole("button", { name: "Keep editing" }).click();
  await expect(field).toHaveValue("Draft title");
  await dashboard.click();
  await modal.getByRole("button", { name: "Discard and leave" }).click();
  const savedDeck = page.getByRole("link", {
    name: /Navigation regression.*8 slides/,
  });
  await savedDeck.click();
  await expect(field).toHaveValue(original);
  await field.fill("");
  await dashboard.click();
  await modal.getByRole("button", { name: "Save and leave" }).click();
  await expect(modal.getByRole("alert")).toContainText("needs a title");
  await modal.getByRole("button", { name: "Keep editing" }).click();
  await field.fill("Persist this exact title");
  await dashboard.click();
  await modal.getByRole("button", { name: "Save and leave" }).click();
  await savedDeck.click();
  await page.reload();
  await expect(field).toHaveValue("Persist this exact title");
});

test("browser back requests confirmation before discarding a dirty edit", async ({
  page,
}) => {
  await openDeck(page);
  const field = page.getByLabel("Slide title", { exact: true });
  await field.fill("Protect browser history");
  const prompted = page.waitForEvent("dialog");
  await page.evaluate(() => {
    setTimeout(() => history.back(), 0);
  });
  const prompt = await prompted;
  expect(prompt.type()).toBe("beforeunload");
  await prompt.dismiss();
  await expect(field).toHaveValue("Protect browser history");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(
    page.getByText("Changes saved and evidence updated."),
  ).toBeVisible();
  await page.goBack();
  await expect(page).toHaveURL(/\/workspace$/);
  await page.goForward();
  await page.reload();
  await expect(field).toHaveValue("Protect browser history");
});
