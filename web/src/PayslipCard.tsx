// The payslip card under a reply (T2.8). Every text comes ready from the API, built from the HR
// data in the worker's language, so this page only places it. React shows it all as text.
// "Download PDF" opens the browser's print dialog for this card only (T2.8c): no PDF library,
// no fonts in the app, and the PDF has only what the card shows.
import { useRef } from "react";
import type { CardLine, PayslipCard as Card } from "./api";

const cell = { padding: "0.15em 0.5em" };
const amountCell = { ...cell, textAlign: "right" as const };

function Rows({ lines }: { lines: CardLine[] }) {
  return lines.map((line, index) => (
    <tr key={index}>
      <td style={cell}>{line.name}</td>
      <td style={amountCell}>{line.amount}</td>
    </tr>
  ));
}

function Section({ heading }: { heading: string }) {
  return (
    <tr>
      <th colSpan={2} scope="colgroup" style={{ ...cell, textAlign: "left" }}>
        {heading}
      </th>
    </tr>
  );
}

function Total({ label, amount, strong }: { label: string; amount: string; strong?: boolean }) {
  const weight = { fontWeight: strong ? "bold" : "normal" };
  return (
    <tr style={{ borderTop: "1px solid #999" }}>
      <th scope="row" style={{ ...cell, ...weight, textAlign: "left" }}>
        {label}
      </th>
      <td style={{ ...amountCell, ...weight }}>{amount}</td>
    </tr>
  );
}

// When printing, show only the card that is being printed, without its button (T2.8c).
// - visibility (not display) keeps the card's own layout; it is then moved to the top of the page.
// - Every "show" rule starts with body[data-printing], like the "hide" rule, so it is more specific
//   and wins. Without that, "hide" won and the PDF was blank (found in the T2.8c browser test).
// - @page margin 0: Chrome prints its date, title and URL in the page margin, so with no margin they
//   are gone. The card gets its own space from the edge instead.
const PRINT_CSS = `@media print {
  @page { margin: 0; }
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
  const { labels } = card;
  const title = `${labels.title}: ${card.month_name}`;
  return (
    <div ref={box}>
      <style>{PRINT_CSS}</style>
      <table
        aria-label={title}
        style={{ borderCollapse: "collapse", border: "1px solid #999", margin: "0.5em 0" }}
      >
        <caption style={{ fontWeight: "bold", textAlign: "left" }}>{title}</caption>
        <tbody>
          <Section heading={labels.earnings} />
          <Rows lines={card.earnings} />
          <Total label={labels.gross} amount={card.gross} />
          <Section heading={labels.deductions} />
          <Rows lines={card.deductions} />
          <Total label={labels.total_deductions} amount={card.total_deductions} />
          <Total label={labels.net} amount={card.net} strong />
        </tbody>
      </table>
      {/* Page buttons stay in English; the card itself is in the worker's language. */}
      <button type="button" onClick={() => printCard(box.current!, `payslip-${card.month}`)}>
        Download PDF
      </button>
    </div>
  );
}
