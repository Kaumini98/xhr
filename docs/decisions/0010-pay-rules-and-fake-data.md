# 0010: Pay rules and the size of the fake data

Date: 2026-12-17 | Status: Accepted | Phase: 2 | Task: T2.1, T2.3

Evidence of approval: decided by Kaumini (developer), 17 Dec 2026, to be reviewed by the senior at the
gate.

## Context
Plan.pdf gives the rates (OT 1.5 times the hourly rate, EPF 8% and 12%, ETF 3%), but not what they are
calculated on. XHR does not calculate real payroll, but the fake data must follow one clear rule, so
that every answer can be checked to the cent. These are ABC Company's fictional rules, not labour law.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| **EPF and ETF on** **A. Basic pay only** | Simple to explain and check | Contributions are lower than with OT | Chosen by Kaumini; not checked against a real company |
| B. Basic pay and OT | Higher contributions | They change every month with the OT | Not built |
| **Hourly rate** **C. Monthly basic / 200** | One fixed number, the same every month | Does not follow the real working days of a month | Example: 30,020 / 200 = 150.10, used in the T2.2 tests |
| D. Basic / the hours of that month | Closer to the real month | The rate changes every month, harder to explain | Not built |
| **EPF balance** **E. A fake opening balance plus our 6 months** | Looks like a real balance | One more table, and the opening amount is invented | Chosen by Kaumini |
| F. Only our 6 months | Nothing to invent | A worker of many years sees a balance that is far too low | Not built |
| **Employees** **G. 2,000, as in Plan.pdf** | The size of the fictional company | Slower to generate and test | Measured in T2.3: `make generate` takes 12 to 13 seconds on the development computer |
| H. The 50 of Phase 1 | Fast | Too small to show speed problems | Exists (`make seed`) |
| **ETF balance** **I. A fake opening balance, like EPF** | EPF and ETF are answered in the same way | One more table, and the amount is invented | Chosen by Kaumini in T2.3 |
| J. Only our 6 months | Nothing to invent | The balance is far too low | The first choice in T2.1, replaced |
| **Absence without leave** **K. Does not change the pay** | Fits the payslip lines we have | Not realistic | Chosen by Kaumini in T2.3 |
| L. A no-pay deduction | Closer to a real company | Needs a new deduction code and a rule for the amount | Not built |
| **Dates** **M. Counted from a day we choose (`AS_OF`, normally today)** | Fresh data on the day of a demo | Different data on another day, unless `AS_OF` is given | Chosen by Kaumini in T2.3 |
| N. Fixed dates in the code | Always the same data | "My shift tomorrow" stops working after two weeks | Built first in T2.3, replaced |

## Decision
A, C, E, G, I, K and M:
- EPF (8% employee, 12% employer) and ETF (3% employer) are calculated on the basic pay only.
- Hourly rate = monthly basic / 200. OT pay = hourly rate x 1.5 x OT hours.
- EPF balance = opening balance + all EPF contributions (8% and 12%) in our 6 months of data.
- ETF balance = opening balance + all ETF contributions (3%) in our 6 months of data.
- A payroll month that is not published yet is left out of both balances, so XHR never shows part of a
  hidden payslip (added in T2.4, approved by Kaumini, 17 Dec 2026).
- The generator (T2.3) makes 2,000 fake employees, with an EPF and an ETF opening balance for each.
- They work in 10 sections of 200 people: the 5 of Phase 1 plus Ironing, Washing, Embroidery, Stores and
  Maintenance.
- All dates are counted from `AS_OF`: `make generate` uses today in Sri Lanka, and
  `make generate AS_OF=2027-01-05` uses the given day.
  - The 6 full months before it have payslips, published on the first day of the next month.
  - The current month has attendance and OT up to the day before `AS_OF`, but no payslip, so "not
    available yet" can be tested.
  - The roster goes on for 14 days after `AS_OF`.
- An absence does not change the pay. The basic pay is always paid in full.
- Not in the specs, chosen while building T2.3: three 8-hour shifts (06:00, 14:00 and 22:00) that change
  every week, Sundays free, no public holidays, basic pay from 30,000 to 60,000, meals at 60 a day and
  welfare at 200 a month.

The ETF opening balance, the 10 sections, the dates and the absence rule were decided by Kaumini
(developer), 17 Dec 2026, to be reviewed by the senior at the gate.

## Consequences
- The opening balance has its own table, `epf_opening_balances`. It is not a column in `employees`,
  because the lookup page reads `employees` before login.
- The database checks the rates. It cannot check the "basic pay only" and "/ 200" rules, because they
  need other tables. T2.3 must follow them, and test P2-I1 must prove it.
- The hourly rate is stored in whole cents. T2.3 uses a basic pay that divides exactly by 200
  into cents (any even number of rupees), so that nothing is lost by rounding.
- The ETF opening balance has its own table too, `etf_opening_balances` (migration 0007).
- The same seed and the same `AS_OF` always give the same data. Tests and evals with expected amounts must
  therefore give a fixed `AS_OF`.
- Run `make generate` again on the day of a demo. Two weeks after `AS_OF` the roster is empty.
- If the 6 months cross New Year, there are leave balances for both years. Only leave inside our data is
  counted, so `taken_days` always equals attendance.
- `make generate` replaces all time, leave and pay data. It never changes accounts or the audit log.

## Revisit when
The senior reviews it at the gate, or before a pilot: real rules come from the client and legal advice.
