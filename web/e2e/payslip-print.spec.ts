// T2.8c: "Download PDF" prints only the payslip card. Checked in a real browser with the print
// layout (emulated print media), because the first version printed a blank page: the "hide" rule
// won over the "show" rule, and the jsdom unit tests could not see that.
// Needs the stack (`make up`) and the fake employees (`make seed`), like chat.spec.ts.
// The chat answer is faked here, so no model is called and the card is always the same.
import { expect, test } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> }; // as in playwright.config.ts

const API = process.env.VITE_API_URL || `http://localhost:${process.env.API_HOST_PORT || "8000"}`;
const ACCOUNT = { employee_id: "EMP0050", phone: "0000000050", pin: "2580" };
const CARD = {
  month: "2026-11",
  language: "english",
  month_name: "November 2026",
  labels: {
    title: "Payslip",
    earnings: "Earnings",
    deductions: "Deductions",
    gross: "Gross pay",
    total_deductions: "Total deductions",
    net: "Net pay",
  },
  earnings: [{ name: "Basic pay", amount: "LKR 30,020.00" }],
  deductions: [{ name: "Salary advance", amount: "LKR 2,000.00" }],
  gross: "LKR 30,808.03",
  total_deductions: "LKR 4,401.60",
  net: "LKR 26,406.43",
};

test.beforeAll(async ({ baseURL }) => {
  const isRunning = await fetch(baseURL!).then(
    () => true,
    () => false,
  );
  test.skip(!isRunning, `web app not reachable at ${baseURL}: run "make up" first`);
});

test("test_T2_8_print_shows_only_the_payslip_card", async ({ page, baseURL }) => {
  // Log in as in chat.spec.ts. 409: an earlier run already made the account.
  for (const step of ["register", "pin"]) {
    const answer = await page.request.post(`${API}/api/v1/${step}`, { data: ACCOUNT });
    expect([201, 204, 409], `${step}: did you run "make seed"?`).toContain(answer.status());
  }
  expect((await page.request.post(`${API}/api/v1/login`, { data: ACCOUNT })).status()).toBe(200);
  const cors = {
    "access-control-allow-origin": new URL(baseURL!).origin,
    "access-control-allow-credentials": "true",
  };
  await page.route(`${API}/api/v1/chat`, (route) =>
    route.fulfill({ json: { reply: "Here it is.", payslip: CARD }, headers: cors }),
  );

  await page.goto("/");
  const box = page.getByRole("textbox", { name: "Message" });
  await box.fill("my November payslip");
  await box.press("Enter");
  const card = page.getByRole("table", { name: "Payslip: November 2026" });
  const button = page.getByRole("button", { name: "Download PDF" });
  await expect(card).toBeVisible();

  // Printing the whole page (Ctrl+P, without the button) is not changed.
  await page.emulateMedia({ media: "print" });
  await expect(box).toBeVisible();
  await page.emulateMedia({ media: "screen" });

  // No real print dialog in a test: keep the page as it is while the dialog would be open.
  await page.evaluate(() => {
    window.print = () => {};
  });
  await button.click();
  await page.emulateMedia({ media: "print" });

  await expect(card).toBeVisible();
  await expect(card.getByRole("rowheader", { name: "Net pay" })).toBeVisible();
  await expect(card.getByText("LKR 26,406.43")).toBeVisible();
  for (const other of [
    box,
    button,
    page.getByText("Here it is."),
    page.getByText("my November payslip"),
    page.getByRole("heading", { name: "XHR" }),
  ]) {
    await expect(other).toBeHidden();
  }
  expect(await page.title()).toBe("payslip-2026-11"); // the suggested file name
});
