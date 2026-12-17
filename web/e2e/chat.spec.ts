// P0-E1: typing "hello" in a real browser shows the echo in under 3 seconds.
// Needs the stack (`make up`), the fake employees (`make seed`) and the test browser
// (`make e2e-install`, once).
// Skipped if the web app is not running; in CI the report fails if a test is skipped.
import { expect, test } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> }; // as in playwright.config.ts

const API = process.env.VITE_API_URL || `http://localhost:${process.env.API_HOST_PORT || "8000"}`;
// A fake employee that only this test uses.
const ACCOUNT = { employee_id: "EMP0050", phone: "0000000050", pin: "2580" };
// Your own .env can hold a real LLM key, and tests must not call the real model. "help" never
// does. CI has no key, so there "hello" is echoed.
const [MESSAGE, REPLY] = process.env.CI
  ? ["hello", "XHR: hello"]
  : ["help", /^XHR: I am XHR, your HR assistant/];

test.beforeAll(async ({ baseURL }) => {
  const isRunning = await fetch(baseURL!).then(
    () => true,
    () => false,
  );
  test.skip(!isRunning, `web app not reachable at ${baseURL}: run "make up" first`);
});

test("test_P0_E1_hello_is_echoed_in_under_3_seconds", async ({ page }) => {
  // Chat needs a login. 409 means a run before this one already made the account.
  for (const step of ["register", "pin"]) {
    const answer = await page.request.post(`${API}/api/v1/${step}`, { data: ACCOUNT });
    expect([201, 204, 409], `${step}: did you run "make seed"?`).toContain(answer.status());
  }
  const login = await page.request.post(`${API}/api/v1/login`, { data: ACCOUNT });
  expect(login.status()).toBe(200);

  await page.goto("/");
  await expect(page.getByText("API health: ok")).toBeVisible();

  const box = page.getByRole("textbox", { name: "Message" });
  await box.fill(MESSAGE);
  await box.press("Enter");

  // Waits for the reply, and fails if it takes longer than 3 seconds.
  const messages = page.getByRole("list", { name: "Messages" }).getByRole("listitem");
  await expect(messages).toHaveText([`You: ${MESSAGE}`, REPLY], { timeout: 3000 });
});
