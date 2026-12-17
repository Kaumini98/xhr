# Phase 2 handoff: HR self-service tools

Author: Kaumini98 | Status: draft, Phase 2 is still in progress

Only notes for now. The full handoff follows
[the template](../templates/phase-handoff.md) at the end of the phase.

## Notes for T2.7 (connecting the tools to the chat)

Found while building the first four tools in [app/tools/hr.py](../../app/tools/hr.py) (T2.5a). These are ideas
for the replies and are not built yet.

| Situation | What the tool does today | Idea for the reply |
| --- | --- | --- |
| A worker asks for "my payslip" without a month | No month means this month. Its payslip is normally not published yet, so `get_payslip` and `explain_deductions` raise `NotAvailable` | Say that this month is not available yet, and offer last month's payslip |
| A worker asks for this month's OT | `get_ot_summary` returns the total until now, but nothing in the result marks it as unfinished | Say "so far", so that the worker does not take it for the final amount |
