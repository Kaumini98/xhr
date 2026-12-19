// Shows one reply from XHR with its line breaks and simple lists (T2.8).
//
//   "Your deductions:\n- Salary advance: LKR 2,000.00\n- EPF: LKR 2,401.60"
//   -> a paragraph "Your deductions:" and a list with two items.
//
// Safety: the text is only ever put into React elements as text, never as HTML (no
// dangerouslySetInnerHTML). React escapes every character, so "<script>" in a reply is shown as
// the letters "<script>" and never runs.
import type { ReactNode } from "react";

const BULLET = /^\s*[-*•]\s+(.*)$/; // "- item", "* item", "• item"
const NUMBERED = /^\s*\d+[.)]\s+(.*)$/; // "1. item", "2) item"

type Block = { kind: "paragraph" | "bullets" | "numbers"; lines: string[] };

/** Group the lines of one part (between blank lines) into paragraphs and lists. */
function blocksOf(part: string): Block[] {
  const blocks: Block[] = [];
  for (const line of part.split("\n")) {
    const bullet = BULLET.exec(line);
    const number = NUMBERED.exec(line);
    const kind = bullet ? "bullets" : number ? "numbers" : "paragraph";
    const text = (bullet ?? number)?.[1] ?? line;
    const last = blocks[blocks.length - 1];
    if (last && last.kind === kind) last.lines.push(text);
    else blocks.push({ kind, lines: [text] });
  }
  return blocks;
}

function show(block: Block, key: number): ReactNode {
  if (block.kind === "paragraph") {
    return (
      <p key={key} style={{ margin: "0.25em 0" }}>
        {block.lines.map((line, index) => (
          <span key={index}>
            {index > 0 && <br />}
            {line}
          </span>
        ))}
      </p>
    );
  }
  const items = block.lines.map((line, index) => <li key={index}>{line}</li>);
  const style = { margin: "0.25em 0" };
  return block.kind === "bullets" ? (
    <ul key={key} style={style}>
      {items}
    </ul>
  ) : (
    <ol key={key} style={style}>
      {items}
    </ol>
  );
}

export default function ReplyText({ text }: { text: string }) {
  const clean = text
    .replace(/\r\n?/g, "\n")
    .replace(/\*\*(.+?)\*\*/g, "$1") // the model sometimes marks words as **bold**
    .trim();
  const blocks = clean.split(/\n\s*\n/).flatMap(blocksOf);
  return <div>{blocks.map(show)}</div>;
}
