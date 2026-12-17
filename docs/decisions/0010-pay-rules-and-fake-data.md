# 0010: Pay rules and the size of the fake data

Date: 2026-12-17 | Status: Accepted | Phase: 2 | Task: T2.1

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
| **Employees** **G. 2,000, as in Plan.pdf** | The size of the fictional company | Slower to generate and test | Speed not measured yet; measure it in T2.3 |
| H. The 50 of Phase 1 | Fast | Too small to show speed problems | Exists (`make seed`) |

## Decision
A, C, E and G:
- EPF (8% employee, 12% employer) and ETF (3% employer) are calculated on the basic pay only.
- Hourly rate = monthly basic / 200. OT pay = hourly rate x 1.5 x OT hours.
- EPF balance = opening balance + all EPF contributions (8% and 12%) in our 6 months of data.
- The generator (T2.3) makes 2,000 fake employees and an opening balance for each.

## Consequences
- The opening balance has its own table, `epf_opening_balances`. It is not a column in `employees`,
  because the lookup page reads `employees` before login.
- The database checks the rates. It cannot check the "basic pay only" and "/ 200" rules, because they
  need other tables. T2.3 must follow them, and test P2-I1 must prove it.
- The hourly rate is stored in whole cents. T2.3 should use a basic pay that divides exactly by 200
  into cents (any even number of rupees), so that nothing is lost by rounding.
- ETF has no opening balance. An ETF answer can only give the contributions in our data, and must say so.

## Revisit when
The senior reviews it at the gate, or before a pilot: real rules come from the client and legal advice.
