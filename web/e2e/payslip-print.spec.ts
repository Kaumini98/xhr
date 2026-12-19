// T2.8c: "Download PDF" prints only the payslip card. T2.8d: on one A4 page, the tables side by
// side; on a phone screen they stack. Checked in a real browser with the print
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
  company: "ABC Company (Pvt) Ltd",
  address: "No. 1, Sample Road, Example Town (sample address)",
  employee: { name: "Test Employee 050", employee_id: "EMP0050", section: "Packing" },
  first_day: "1 November 2026",
  last_day: "30 November 2026",
  worked_days: "21",
  labels: {
    title: "PAYSLIP",
    employee_name: "Employee name",
    employee_id: "Employee ID",
    section: "Section",
    pay_period: "Pay period",
    first_day: "From",
    last_day: "To",
    worked_days: "Worked days",
    earnings: "Earnings",
    deductions: "Deductions",
    amount: "Amount",
    total_earnings: "Total earnings",
    total_deductions: "Total deductions",
    net: "Net pay",
  },
  earnings: [
    { name: "Basic pay", amount: "LKR 30,020.00" },
    { name: "Overtime (OT)", amount: "LKR 788.03" },
  ],
  deductions: [
    { name: "Salary advance", amount: "LKR 2,000.00" },
    { name: "EPF (your share)", amount: "LKR 2,401.60" },
    { name: "Meals", amount: "LKR 1,500.00" },
    { name: "Welfare", amount: "LKR 100.00" },
  ],
  total_earnings: "LKR 30,808.03",
  total_deductions: "LKR 6,001.60",
  net: "LKR 24,806.43",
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
  const card = page.getByRole("article", { name: "PAYSLIP: November 2026" });
  const earnings = card.getByRole("table", { name: "Earnings" });
  const deductions = card.getByRole("table", { name: "Deductions" });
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
  await expect(card.getByLabel("Net pay")).toHaveText("Net payLKR 24,806.43");
  await expect(earnings.getByRole("row").last()).toHaveText("Total earningsLKR 30,808.03");
  await expect(deductions.getByRole("row").last()).toHaveText("Total deductionsLKR 6,001.60");
  await expect(card.getByText("21", { exact: true })).toBeVisible(); // worked days
  // Side by side: the deductions table starts to the right of the earnings table, at the same height.
  const [left, right] = [await earnings.boundingBox(), await deductions.boundingBox()];
  expect(right!.x).toBeGreaterThan(left!.x + left!.width - 1);
  expect(Math.abs(right!.y - left!.y)).toBeLessThan(2);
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

  // One A4 page: Chromium makes the PDF from the print layout, as "Save as PDF" does.
  const pdf = (await page.pdf({ format: "A4", preferCSSPageSize: true })).toString("latin1");
  expect(pdf.match(/\/Type\s*\/Page[^s]/g)).toHaveLength(1);

  // On a phone screen the tables stack: deductions below earnings.
  await page.evaluate(() => window.dispatchEvent(new Event("afterprint")));
  await page.emulateMedia({ media: "screen" });
  await page.setViewportSize({ width: 390, height: 844 });
  const [top, below] = [await earnings.boundingBox(), await deductions.boundingBox()];
  expect(below!.y).toBeGreaterThanOrEqual(top!.y + top!.height);
});
