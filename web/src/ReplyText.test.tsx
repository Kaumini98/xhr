// T2.8 task checks: replies show line breaks and simple lists, and never run HTML.
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import ReplyText from "./ReplyText";

afterEach(cleanup);

function shown(text: string) {
  return render(<ReplyText text={text} />).container;
}

test("test_T2_8_line_breaks_and_paragraphs", () => {
  const page = shown("Hello.\nYour November payslip is ready.\n\nAsk me anything.");

  const paragraphs = page.querySelectorAll("p");
  expect(paragraphs).toHaveLength(2);
  expect(paragraphs[0].querySelectorAll("br")).toHaveLength(1);
  expect(paragraphs[0]).toHaveTextContent("Hello.Your November payslip is ready.");
  expect(paragraphs[1]).toHaveTextContent("Ask me anything.");
});

test("test_T2_8_bullet_and_numbered_lists", () => {
  shown(
    "Your deductions:\n- Salary advance: LKR 2,000.00\n* EPF (your share): LKR 2,401.60\n" +
      "\nNext steps:\n1. Check the payslip\n2) Ask the HR office",
  );

  const [bullets, numbers] = screen.getAllByRole("list");
  expect(bullets.tagName).toBe("UL");
  expect(
    within(bullets)
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual(["Salary advance: LKR 2,000.00", "EPF (your share): LKR 2,401.60"]);
  expect(numbers.tagName).toBe("OL");
  expect(within(numbers).getAllByRole("listitem")).toHaveLength(2);
  expect(screen.getByText("Your deductions:")).toBeInTheDocument();
});

test("test_T2_8_bold_markers_removed", () => {
  const page = shown("Your net pay is **LKR 26,406.43**.");

  expect(page).toHaveTextContent("Your net pay is LKR 26,406.43.");
  expect(page.textContent).not.toContain("*");
});

test("test_T2_8_html_in_a_reply_is_shown_as_text", () => {
  const evil = '<script>alert(1)</script>\n- <img src=x onerror="alert(2)"> <b>bold</b>';
  const page = shown(evil);

  // No element was made from the text: it is all shown as letters.
  expect(page.querySelector("script, img, b")).toBeNull();
  expect(page).toHaveTextContent("<script>alert(1)</script>");
  expect(screen.getByRole("listitem")).toHaveTextContent(
    '<img src=x onerror="alert(2)"> <b>bold</b>',
  );
});
