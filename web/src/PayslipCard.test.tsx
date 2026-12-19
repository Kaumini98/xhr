// T2.8 task checks: the payslip card shows the card from the API, and nothing else.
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
  labels: {
    title: "Payslip",
    earnings: "Earnings",
    deductions: "Deductions",
    gross: "Gross pay",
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
  gross: "LKR 30,808.03",
  total_deductions: "LKR 4,401.60",
  net: "LKR 26,406.43",
};

const rows = (table: HTMLElement) =>
  within(table)
    .getAllByRole("row")
    .map((row) => row.textContent);

test("test_T2_8_payslip_card_shows_earnings_deductions_gross_and_net", () => {
  render(<PayslipCard card={CARD} />);

  const table = screen.getByRole("table", { name: "Payslip: November 2026" });
  expect(rows(table)).toEqual([
    "Earnings",
    "Basic payLKR 30,020.00",
    "Overtime (OT)LKR 788.03",
    "Gross payLKR 30,808.03",
    "Deductions",
    "Salary advanceLKR 2,000.00",
    "EPF (your share)LKR 2,401.60",
    "Total deductionsLKR 4,401.60",
    "Net payLKR 26,406.43",
  ]);
  const net = within(table).getByRole("rowheader", { name: "Net pay" });
  expect(net.style.fontWeight).toBe("bold"); // net pay stands out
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

  expect(screen.getByRole("table", { name: "Payslip: November 2026" })).toBeInTheDocument();
});

test("test_T2_8_incomplete_card_is_not_shown", async () => {
  const broken = { ...CARD, net: 26406.43 }; // a number, not text: not a card from our API
  await chatAnswers({ reply: "Here it is.", payslip: broken });

  expect(screen.queryByRole("table")).not.toBeInTheDocument();
});

test("test_T2_8_download_pdf_prints_only_the_card", () => {
  // jsdom has no print dialog: record what the page looks like while it would be open.
  let duringPrint = { title: "", printing: false, marked: false };
  const print = vi.fn(() => {
    const table = screen.getByRole("table");
    duringPrint = {
      title: document.title,
      printing: document.body.hasAttribute("data-printing"),
      marked: table.parentElement!.hasAttribute("data-print-card"),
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
  expect(css).toContain("@page { margin: 0; }"); // no browser date/URL header and footer
  // Whether the card is really visible when printing is checked in e2e/payslip-print.spec.ts.
});
