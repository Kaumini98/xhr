# Phase 2 handoff: HR self-service tools

Author: Kaumini98 | Status: draft, Phase 2 is still in progress

Only notes for now. The full handoff follows
[the template](../templates/phase-handoff.md) at the end of the phase.

## Notes for T2.7 (connecting the tools to the chat)

Found while building the seven tools in [app/tools/hr.py](../../app/tools/hr.py) (T2.5a and T2.5b). These are ideas
for the replies and are not built yet.

| Situation | What the tool does today | Idea for the reply |
| --- | --- | --- |
| A worker asks for "my payslip" without a month | No month means this month. Its payslip is normally not published yet, so `get_payslip` and `explain_deductions` raise `NotAvailable` | Say that this month is not available yet, and offer last month's payslip |
| A worker asks for this month's OT | `get_ot_summary` returns the total until now, but nothing in the result marks it as unfinished | Say "so far", so that the worker does not take it for the final amount |
| A worker asks for this month's attendance | `get_attendance` returns the days until now, but nothing in the result marks the month as unfinished | Say "so far" |
| A worker asks about attendance on a Sunday or another day without a record | `get_attendance` raises `NotAvailable`, also for a day in the past | Say that there is no record for that day. Do not say "absent" |
| The shift plan is not made yet for some days | `get_shift_roster` puts them in `unknown_days`, not in `free_days` | Say that these days are not planned yet. Never call them free |
| A worker asks for "tomorrow" or "next week" | `get_shift_roster` takes exactly "today", "tomorrow", "next week" or a date, and returns the dates it used | Give the model these words, and show the date in the reply |
| A worker asks for the EPF or ETF balance | `get_epf_etf_balance` takes no month; `last_month` is the newest month that is counted, or None for only the opening balance | Say until which month the balance is counted |

**Access control (T2.6, [decision 0011](../decisions/0011-access-control.md))**

- Call a tool only with `run_tool` in [app/tools/access.py](../../app/tools/access.py). Never import a function from
  `app/tools/hr.py` in the chat: that would skip the session check and the audit row.
- Offer the model only the arguments in `TOOLS`. An extra argument refuses the whole call.
- `run_tool` raises a `ToolError` with a `code`. Use the code to choose the reply.
- P2-S1 uses a fake model. Check how the real model answers the same 11 messages in T2.10.

## From the T2.7a browser test (2026-12-19, EMP0001)

The numbers were right (November payslip, December OT "so far", leave balance). Problems found:

| Problem | Where it is fixed |
| --- | --- |
| A Singlish question ("mage leave kiyada thiyenne?") got an English reply ("2026 wage leave balance…"). The language was detected right, but the model forgot it after the English tool results and read "mage" as "wage" | T2.7b: a language reminder after the tool results, prompt `system_v4`, and a language check that sends the safe reply |
| Amounts show without "LKR" and without thousands separators (43042.42, 0). The safe reply of T2.7b has the same plain amounts, and shows codes such as "advance" and "annual" as they are | Done in T2.9: [app/core/formats.py](../../app/core/formats.py) shows "LKR 43,042.42", days and months in the worker's language; the model gets the tool results already shown that way (prompt `system_v5`), and the safe reply names the codes |
| The chat page shows line breaks and lists on one line ("- item - item"). The safe reply of T2.7b uses one line per fact, so it needs this too | Done in T2.8a: [web/src/ReplyText.tsx](../../web/src/ReplyText.tsx) shows paragraphs, line breaks, bullet and numbered lists, removes `**` markers, and shows any HTML in a reply as plain text |
| Handoff wordings: say "no record" for a day without one, and offer last month's payslip when this month's is not published | Done in T2.7c: the tool errors `no_record_day` and `payslip_not_ready` carry the day or months, a hint tells the model what to say, and the safe reply has fixed texts in four languages |
| "8% of your basic pay" passed the number check because 8 was in the tool data, so an invented "10%" could pass too if a 10 was somewhere in the data | Done in T2.7c: rates (%, x, times) are allowed only from the pay rules of decision 0010 (8%, 12%, 3%, 1.5x) |

**Number check (T2.7b).** In a turn that used a tool, every number in the reply must be in the results of
the tools that answered (or be today's date). Otherwise the worker gets a safe reply built from the tool
data. Check in T2.10 how often the real model fails this check: each failure is a plainer reply.
Also check in T2.10 that the real model offers last month's payslip and waits for "yes", and never
calls a day without a record "absent" (the code cannot check words, only numbers and language).
Also check in T2.10 that the real model copies "LKR 43,042.42" and the shown days and months, and
does not write dates as 2026-12-18 (that fails the number check, because the tools no longer write it).
Month names, date order and code names in formats.py: Sinhala and Singlish checked by Kaumini on
2026-12-19 (fine). Tamil still needs a check by a Tamil reader.
When a pay rule changes, update `RULE_RATES` in [app/core/number_check.py](../../app/core/number_check.py).
Sinhala and Tamil labels of the safe reply ([app/core/safe_reply.py](../../app/core/safe_reply.py)) still
need a check by someone who reads the language.

**Payslip card (T2.8b).** A reply to which `get_payslip` answered also has a `payslip` card in the API
answer, built only from the tool data by [app/core/payslip_card.py](../../app/core/payslip_card.py), so a
wrong number from the model never reaches the card. The web page shows it with
[web/src/PayslipCard.tsx](../../web/src/PayslipCard.tsx) and leaves out an incomplete card. The card
labels in Sinhala were checked by Kaumini on 2026-12-19 (fine); Tamil still needs a Tamil reader.

**Payslip PDF (T2.8c).** The card's "Download PDF" button opens the browser's print dialog for that card
only (a print layout hides the rest of the page), and the worker chooses "Save as PDF". The suggested
file name is `payslip-2026-11`. The browser draws Sinhala and Tamil with the device's own fonts, so
the app has no PDF library, no fonts and no new dependency, and the PDF has only what the card shows.

A one-click PDF made on the API with WeasyPrint was considered and rejected for now (decided with
Kaumini, 2026-12-19). WeasyPrint itself is BSD, but it needs the system library Pango (LGPL) in the
API image, in CI and on every developer machine, and fonts with Sinhala and Tamil letters (Noto,
SIL Open Font License 1.1) shipped with the app. Both licences are outside our MIT/Apache/BSD list.
It can be added later if the senior approves these licences and the extra system libraries (it would
need a decision record like 0003). Downsides of the browser way: not a one-click file, it looks a little
different per browser, and it is checked by the Vitest tests and by hand, not by pytest.
The first version printed a blank page (found by Kaumini in Chrome on Windows, 2026-12-19): the
print rule that hides the page was more specific than the rule that shows the card. Fixed, and
[web/e2e/payslip-print.spec.ts](../../web/e2e/payslip-print.spec.ts) now checks in a real browser with
print media that the card is visible and the rest of the page is hidden (it fails with the old CSS).
`@page { margin: 0 }` removes Chrome's date, title and URL header and footer. If a browser still prints
them, turn off "Headers and footers" under "More settings" in the print dialog.
For T2.10 / the user test: try "Download PDF" on an Android phone and on Windows in Sinhala and Tamil.

**Payslip layout (T2.8d).** The card and its PDF look like a standard payslip: company name and a fake
address line ("No. 1, Sample Road, Example Town (sample address)", not in the HR data) with a large
PAYSLIP title; employee name, ID and section; pay period with worked days; Earnings and Deductions
tables side by side with grey header rows and totals; a bold net pay box. On a screen under 600 px the
blocks stack; in print they are side by side on one A4 page (checked by the Playwright test).
- New `HRSystem.get_employee` (name, section, company). The `employees` table has no row-level
  security (registration needs it), so the adapter itself returns None for anyone but the session's
  employee; a contract test checks this. A future MCP adapter must do the same.
- `get_payslip` now returns `PayslipDetails`: the payslip plus pay period, worked days and the
  employee. Worked days = attendance days with status "present" in that month (leave and absent
  days are not counted).
- The employee's name, ID and section are shown on the card only and never sent to the model:
  `to_model_text` leaves out the `employee` field (tested).
- New card labels in four languages: Sinhala checked by Kaumini on 2026-12-19 (fine); Tamil still
  needs a Tamil reader. The card uses a sans-serif system font stack (no font files in the app).
