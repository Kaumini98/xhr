# 0011: Access control for pay and HR data

Date: 2026-12-17 | Status: Accepted | Phase: 2 | Task: T2.6

## Context
From T2.7 the language model chooses which tool to call. Workers can try to trick it, and our own code
can have mistakes. Neither may ever show a worker the data of somebody else.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. The model passes the employee ID to a tool | Simple | One tricked model leaks a payslip | Not built |
| B. The ID comes from the login session; tools have no argument for it | No way through the model | One mistake in our SQL still leaks | P2-A1: 0 of 100 attempts returned a record |
| **C. B plus row-level security in PostgreSQL** | Also protects against our own mistakes | A second database role and password | P2-A2: a query without `WHERE` gives only own rows. With the employee filter removed from the leave query on purpose, the other employee's rows stayed hidden |

## Decision
C. `run_tool` (`app/tools/access.py`) is the only door to the tools. The API logs in as `xhr_app`, which is
not the owner or a superuser. Each query first tells PostgreSQL who is logged in, for one transaction.

- A call with an argument we do not know is **refused**, not cleaned. Otherwise a worker could get their
  own salary, shown as "Nimal's".
- Every call adds one audit row with the tool name and a result code, before the answer is returned. No
  row, no data. A tool name invented by the model is saved only as `unknown_tool`.

## Consequences
- A new table gives `xhr_app` nothing until a migration has a `GRANT`, and a policy for employee data.
- Migrations, `make seed` and `make generate` use the owner (`OWNER_DATABASE_URL`). In Docker, a separate
  `migrate` service does this, and the API container does not get the owner's password.
- Supervisors who may see their team (later phases) need a new policy.

**Known limits, to review before a pilot**
- **`employees` and `users` have no row-level security**, because registration and login read them before
  anyone is logged in. A mistake there could show names, phone numbers or PIN hashes.
- **PostgreSQL trusts the API to say who is logged in.** The second lock stops mistakes, not someone who
  controls the API.
- **With the owner's address in `DATABASE_URL`, the second lock is off.** `make migrate` and `make up`
  refuse that, but starting the API by hand does not check it.
- **P2-S1 uses a fake model.** It proves that no data comes out, not how the real model answers (T2.10).

## Revisit when
Supervisors or HR staff get access to data of other employees, or before any pilot with real data.
