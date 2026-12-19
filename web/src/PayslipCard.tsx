// The payslip card under a reply (T2.8). Every text comes ready from the API, built from the HR
// data in the worker's language, so this page only places it. React shows it all as text.
// "Download PDF" opens the browser's print dialog for this card only (T2.8c): no PDF library,
// no fonts in the app, and the PDF has only what the card shows.
// T2.8d: laid out like a standard payslip: company header, employee and pay period, earnings and
// deductions side by side, and a net pay box. On a phone (under 600 px) the blocks stack.
import { useRef } from "react";
import type { CardLine, PayslipCard as Card } from "./api";

// Sans-serif fonts that are already on the device: no font files in the app. Nirmala UI and
// Iskoola Pota have Sinhala and Tamil letters on Windows; phones fall back to their Noto fonts.
const FONTS = `system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", "Nirmala UI",
  "Iskoola Pota", "Noto Sans Sinhala", "Noto Sans Tamil", Arial, sans-serif`;

// One style block for the card; there are no CSS files in this app.
// print-color-adjust: Chrome leaves out grey backgrounds in print unless the page asks for them.
const CARD_CSS = `
.payslip { border: 1px solid #999; padding: 1em; margin: 0.5em 0; max-width: 48em;
  box-sizing: border-box; break-inside: avoid; font-family: ${FONTS}; }
.payslip-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 1em;
  border-bottom: 2px solid #333; padding-bottom: 0.5em; }
.payslip-company { font-weight: bold; font-size: 1.2em; }
.payslip-title { margin: 0; font-size: 1.8em; letter-spacing: 0.05em; }
.payslip-info, .payslip-tables { display: grid; grid-template-columns: 1fr 1fr; gap: 1em;
  margin: 0.75em 0; align-items: start; }
.payslip-info dl { display: grid; grid-template-columns: auto 1fr; gap: 0.2em 0.75em; margin: 0; }
.payslip-info dt { font-weight: bold; }
.payslip-info dd { margin: 0; }
.payslip table { width: 100%; border-collapse: collapse; }
.payslip th, .payslip td { border: 1px solid #999; padding: 0.25em 0.5em; text-align: left; }
.payslip thead th { background: #e5e5e5; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.payslip .amount { text-align: right; white-space: nowrap; }
.payslip tfoot th, .payslip tfoot td { font-weight: bold; }
.payslip-net { display: flex; justify-content: space-between; gap: 2em; width: fit-content;
  min-width: 16em; margin: 1em 0 0 auto; border: 2px solid #333; padding: 0.5em 1em;
  font-weight: bold; font-size: 1.2em; }
@media (max-width: 600px) {
  .payslip-info, .payslip-tables { grid-template-columns: 1fr; }
}
@media print {
  .payslip-info, .payslip-tables { grid-template-columns: 1fr 1fr; }
  .payslip { width: 18cm; max-width: none; }
}`;

type AmountTableProps = {
  heading: string;
  amount: string;
  lines: CardLine[];
  total: [string, string];
};

/** "Earnings | Amount" or "Deductions | Amount", the lines, and a total row. */
function AmountTable({ heading, amount, lines, total }: AmountTableProps) {
  return (
    <table aria-label={heading}>
      <thead>
        <tr>
          <th scope="col">{heading}</th>
          <th scope="col" className="amount">
            {amount}
          </th>
        </tr>
      </thead>
      <tbody>
        {lines.map((line, index) => (
          <tr key={index}>
            <td>{line.name}</td>
            <td className="amount">{line.amount}</td>
          </tr>
        ))}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row">{total[0]}</th>
          <td className="amount">{total[1]}</td>
        </tr>
      </tfoot>
    </table>
  );
}

/** Label and value pairs, e.g. "Employee ID  EMP0001". */
function Facts({ label, pairs }: { label: string; pairs: [string, string][] }) {
  return (
    <dl aria-label={label}>
      {pairs.map(([name, value]) => (
        <div key={name} style={{ display: "contents" }}>
          <dt>{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

// When printing, show only the card that is being printed, without its button (T2.8c).
// - visibility (not display) keeps the card's own layout; it is then moved to the top of the page.
// - Every "show" rule starts with body[data-printing], like the "hide" rule, so it is more specific
//   and wins. Without that, "hide" won and the PDF was blank (found in the T2.8c browser test).
// - @page margin 0: Chrome prints its date, title and URL in the page margin, so with no margin they
//   are gone. The card gets its own space from the edge instead.
const PRINT_CSS = `@media print {
  @page { size: A4; margin: 0; }
  body[data-printing] * { visibility: hidden; }
  body[data-printing] [data-print-card], body[data-printing] [data-print-card] * { visibility: visible; }
  body[data-printing] [data-print-card] { position: absolute; left: 0; top: 0; padding: 1.5cm; }
  body[data-printing] [data-print-card] button { display: none; }
}`;

/** Open the browser's print dialog for this card only. There the worker chooses "Save as PDF".
 *  The browser draws the Sinhala and Tamil letters with the device's own fonts. */
function printCard(element: HTMLElement, fileName: string) {
  const oldTitle = document.title;
  element.setAttribute("data-print-card", "");
  document.body.setAttribute("data-printing", "");
  document.title = fileName; // browsers suggest the title as the PDF's file name
  const done = () => {
    element.removeAttribute("data-print-card");
    document.body.removeAttribute("data-printing");
    document.title = oldTitle;
    window.removeEventListener("afterprint", done);
  };
  window.addEventListener("afterprint", done);
  window.print();
}

export default function PayslipCard({ card }: { card: Card }) {
  const box = useRef<HTMLDivElement>(null);
  const { labels, employee } = card;
  return (
    <div ref={box}>
      <style>{CARD_CSS + PRINT_CSS}</style>
      <article className="payslip" aria-label={`${labels.title}: ${card.month_name}`}>
        <header className="payslip-head">
          <div>
            <div className="payslip-company">{card.company}</div>
            <div>{card.address}</div>
          </div>
          <h2 className="payslip-title">{labels.title}</h2>
        </header>
        <div className="payslip-info">
          <Facts
            label={labels.employee_name}
            pairs={[
              [labels.employee_name, employee.name],
              [labels.employee_id, employee.employee_id],
              [labels.section, employee.section],
            ]}
          />
          <Facts
            label={labels.pay_period}
            pairs={[
              [labels.pay_period, card.month_name],
              [labels.first_day, card.first_day],
              [labels.last_day, card.last_day],
              [labels.worked_days, card.worked_days],
            ]}
          />
        </div>
        <div className="payslip-tables">
          <AmountTable
            heading={labels.earnings}
            amount={labels.amount}
            lines={card.earnings}
            total={[labels.total_earnings, card.total_earnings]}
          />
          <AmountTable
            heading={labels.deductions}
            amount={labels.amount}
            lines={card.deductions}
            total={[labels.total_deductions, card.total_deductions]}
          />
        </div>
        <div className="payslip-net" aria-label={labels.net}>
          <span>{labels.net}</span>
          <span>{card.net}</span>
        </div>
      </article>
      {/* Page buttons stay in English; the card itself is in the worker's language. */}
      <button type="button" onClick={() => printCard(box.current!, `payslip-${card.month}`)}>
        Download PDF
      </button>
    </div>
  );
}
