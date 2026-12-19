// The payslip card under a reply (T2.8). Every text comes ready from the API, built from the HR
// data in the worker's language, so this page only places it. React shows it all as text.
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

export default function PayslipCard({ card }: { card: Card }) {
  const { labels } = card;
  const title = `${labels.title}: ${card.month_name}`;
  return (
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
  );
}
