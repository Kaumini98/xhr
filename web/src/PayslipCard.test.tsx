// T2.8 task checks: the payslip card shows the card from the API, and nothing else.\n// T2.8d: laid out like a standard payslip.
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import type { PayslipCard as Card } from "./api";
import Chat from "./Chat";
import PayslipCard from "./PayslipCard";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const CARD: Card = {
  month: "2026-11",
  language: "english",
  month_name: "November 2026",
  company: "ABC Company (Pvt) Ltd",
  address: "No. 1, Sample Road, Example Town (sample address)",
  employee: { name: "Test Employee 001", employee_id: "EMP0001", section: "Cutting" },
  first_day: "1 November 2026",
  last_day: "30 November 2026",
  worked_days: "2",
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
  ],
  total_earnings: "LKR 30,808.03",
  total_deductions: "LKR 4,401.60",
  net: "LKR 26,406.43",
};

const rows = (table: HTMLElement) =>
  within(table)
    .getAllByRole("row")
    .map((row) => row.textContent);
const facts = (label: string) =>
  [...screen.getByLabelText(label).querySelectorAll("dt, dd")].map((item) => item.textContent);

test("test_T2_8_payslip_card_looks_like_a_standard_payslip", () => {
  render(<PayslipCard card={CARD} />);

  const card = screen.getByRole("article", { name: "PAYSLIP: November 2026" });
  const header = within(card).getByRole("banner");
  expect(header).toHaveTextContent("ABC Company (Pvt) Ltd");
  expect(header).toHaveTextContent("No. 1, Sample Road, Example Town (sample address)");
  expect(within(header).getByRole("heading", { name: "PAYSLIP" })).toBeInTheDocument();

  expect(facts("Employee name")).toEqual([
    "Employee name",
    "Test Employee 001",
    "Employee ID",
    "EMP0001",
    "Section",
    "Cutting",
  ]);
  expect(facts("Pay period")).toEqual([
    "Pay period",
    "November 2026",
    "From",
    "1 November 2026",
    "To",
    "30 November 2026",
    "Worked days",
    "2",
  ]);
  expect(rows(screen.getByRole("table", { name: "Earnings" }))).toEqual([
    "EarningsAmount",
    "Basic payLKR 30,020.00",
    "Overtime (OT)LKR 788.03",
    "Total earningsLKR 30,808.03",
  ]);
  expect(rows(screen.getByRole("table", { name: "Deductions" }))).toEqual([
    "DeductionsAmount",
    "Salary advanceLKR 2,000.00",
    "EPF (your share)LKR 2,401.60",
    "Total deductionsLKR 4,401.60",
  ]);
  expect(screen.getByLabelText("Net pay")).toHaveTextContent("Net payLKR 26,406.43");
});

test("test_T2_8_card_styles_grey_headers_stacking_and_one_a4_page", () => {
  const { container } = render(<PayslipCard card={CARD} />);

  const css = container.querySelector("style")!.textContent!;
  expect(css).toContain("print-color-adjust: exact"); // grey header rows also in the PDF
  expect(css).toMatch(
    /@media \(max-width: 600px\) \{\s*\.payslip-info, \.payslip-tables \{ grid-template-columns: 1fr; \}/,
  );
  expect(css).toContain("@page { size: A4; margin: 0; }");
  expect(css).toMatch(/font-family: system-ui,[^;]*sans-serif;/); // device fonts only
});

async function chatAnswers(body: object) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body), { status: 200 })),
  );
  render(<Chat />);
  fireEvent.change(screen.getByRole("textbox", { name: "Message" }), {
    target: { value: "my payslip" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
  await screen.findByText(/Here it is/);
}

test("test_T2_8_chat_shows_the_card_under_the_reply", async () => {
  await chatAnswers({ reply: "Here it is.", payslip: CARD });

  expect(screen.getByRole("article", { name: "PAYSLIP: November 2026" })).toBeInTheDocument();
});

test("test_T2_8_incomplete_card_is_not_shown", async () => {
  const broken = { ...CARD, employee: { name: "Test Employee 001" } }; // no ID or section
  await chatAnswers({ reply: "Here it is.", payslip: broken });

  expect(screen.queryByRole("article")).not.toBeInTheDocument();
});

test("test_T2_8_download_pdf_prints_only_the_card", () => {
  // jsdom has no print dialog: record what the page looks like while it would be open.
  let duringPrint = { title: "", printing: false, marked: false };
  const print = vi.fn(() => {
    const card = screen.getByRole("article");
    duringPrint = {
      title: document.title,
      printing: document.body.hasAttribute("data-printing"),
      marked: card.parentElement!.hasAttribute("data-print-card"),
    };
  });
  vi.stubGlobal("print", print);
  document.title = "XHR";
  render(<PayslipCard card={CARD} />);

  fireEvent.click(screen.getByRole("button", { name: "Download PDF" }));

  expect(print).toHaveBeenCalledOnce();
  // The suggested file name, and only this card is shown while printing.
  expect(duringPrint).toEqual({ title: "payslip-2026-11", printing: true, marked: true });
  // After the dialog closes, the page is as before.
  window.dispatchEvent(new Event("afterprint"));
  expect(document.title).toBe("XHR");
  expect(document.body.hasAttribute("data-printing")).toBe(false);
  expect(document.querySelector("[data-print-card]")).toBeNull();
});

test("test_T2_8_print_layout_hides_everything_but_the_card", () => {
  const { container } = render(<PayslipCard card={CARD} />);

  const css = container.querySelector("style")!.textContent!;
  expect(css).toContain("@media print");
  expect(css).toContain("body[data-printing] * { visibility: hidden; }");
  expect(css).toContain("[data-print-card] button { display: none; }");
  expect(css).toContain("@page { size: A4; margin: 0; }"); // no browser date/URL header and footer
  // Whether the card is really visible when printing is checked in e2e/payslip-print.spec.ts.
});
