# 0007: Employee ID comes from the session, never from the model

Date: <date> | Status: Accepted | Phase: 2 | Task: T2.6

## Context
The problem in two or three sentences, and the constraints that matter
(business rule, privacy, cost, time).

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. Model passes employee_id as a tool argument | Simple tools | One prompt injection leaks any payslip | 3 of 100 attack messages succeeded in a spike |
| B. Session injects employee_id; tools take no ID | No leak path through the model | Tools cannot serve supervisors later | 0 of 100 succeeded |
| C. B plus Postgres row-level security | Second layer if code is wrong | More setup, slower tests | 0 of 100; direct SQL also blocked |

## Decision
What was chosen, in one sentence.

## Consequences
What gets easier, what gets harder, what to watch.

## Revisit when
The condition that would reopen this decision.

---

Write one for every item listed under "Decisions to record" in a phase, and for any choice
a later developer would ask "why?" about. Save as `docs/decisions/NNNN-short-title.md`,
numbered in order. Half a page.

A record with only one option, or with no evidence column filled, is returned in review.
Measure on your own data where you can; say so plainly where you could not.
