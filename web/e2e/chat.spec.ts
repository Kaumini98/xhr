// P0-E1: typing "hello" in a real browser shows the echo in under 3 seconds.
// Needs the stack (`make up`) and the test browser (`make e2e-install`, once).
// Skipped if the web app is not running; in CI the report fails if a test is skipped.
import { expect, test } from "@playwright/test";

test.beforeAll(async ({ baseURL }) => {
  const isRunning = await fetch(baseURL!).then(
    () => true,
    () => false,
  );
  test.skip(!isRunning, `web app not reachable at ${baseURL}: run "make up" first`);
});

test("test_P0_E1_hello_is_echoed_in_under_3_seconds", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("API health: ok")).toBeVisible();

  const box = page.getByRole("textbox", { name: "Message" });
  await box.fill("hello");
  await box.press("Enter");

  // Waits for the reply, and fails if it takes longer than 3 seconds.
  const messages = page.getByRole("list", { name: "Messages" }).getByRole("listitem");
  await expect(messages).toHaveText(["You: hello", "XHR: hello"], { timeout: 3000 });
});
