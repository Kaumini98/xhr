# XHR data model

Tasks: T2.1 (design), T2.2 (migrations) and T2.3 (fake data) | Last change: 2026-12-17

This page shows every table in the XHR database and how the tables are connected. The tables are
written as Python classes in [app/core/models.py](../app/core/models.py) and created by the files in
[migrations/versions/](../migrations/versions/). The test `test_T2_1_erd_matches_the_tables` fails if
the diagram and the classes differ.

All data is synthetic. The rules are ABC Company's fictional rules from Plan.pdf, not labour law.

## Diagram (ERD)

How to read it: each box is a table, and each line connects two tables. `||--o{` means "one row here
has zero or more rows there". `||--o|` means "zero or one row there". **PK** (primary key) identifies a
row. **FK** (foreign key) points to a row in another table. **UK** means the value is unique.

```mermaid
erDiagram
    companies ||--o{ sections : has
    sections ||--o{ employees : has
    employees ||--o| users : "may have an account"
    employees ||--o{ shift_roster : "is planned on"
    shifts ||--o{ shift_roster : "is used in"
    employees ||--o{ attendance : has
    attendance ||--o| ot_records : "may have OT"
    employees ||--o{ leave_balances : has
    employees ||--o{ payslips : gets
    payroll_runs ||--o{ payslips : contains
    payslips ||--o{ payslip_lines : "is made of"
    payslips ||--o| epf_etf_ledger : "has EPF and ETF in"
    employees ||--o| epf_opening_balances : "starts with"
    employees ||--o| etf_opening_balances : "starts with"

    companies {
        int id PK
        string name UK
    }
    sections {
        int id PK
        int company_id FK
        string name
    }
    employees {
        string employee_id PK
        string full_name
        int section_id FK
        string phone_number
    }
    users {
        int id PK
        string employee_id FK, UK
        string phone_number UK
        datetime created_at
        string pin_hash
        int failed_pin_attempts
        datetime locked_until
        string preferred_language
    }
    audit_log {
        bigint id PK
        datetime at
        string actor
        string employee_id "not an FK, on purpose"
        string action
        string outcome
    }
    shifts {
        int id PK
        string name UK
        time starts_at
        time ends_at
    }
    shift_roster {
        string employee_id PK, FK
        date work_date PK
        int shift_id FK
    }
    attendance {
        string employee_id PK, FK
        date work_date PK
        string status
        string leave_type
        datetime check_in
        datetime check_out
    }
    leave_balances {
        string employee_id PK, FK
        int year PK
        string leave_type PK
        int entitled_days
        int taken_days
    }
    ot_records {
        string employee_id PK, FK
        date work_date PK, FK
        numeric hours
        numeric hourly_rate
        numeric amount
    }
    payroll_runs {
        int id PK
        date month UK
        datetime published_at
    }
    payslips {
        int id PK
        string employee_id FK
        int payroll_run_id FK
        numeric gross
        numeric total_deductions
        numeric net
    }
    payslip_lines {
        int payslip_id PK, FK
        string code PK
        string line_type
        numeric amount
    }
    epf_etf_ledger {
        string employee_id PK, FK
        int payroll_run_id PK, FK
        numeric epf_wages
        numeric epf_employee
        numeric epf_employer
        numeric etf_employer
    }
    epf_opening_balances {
        string employee_id PK, FK
        date as_of
        numeric amount
    }
    etf_opening_balances {
        string employee_id PK, FK
        date as_of
        numeric amount
    }
```

## Which tables a worker's questions use

| The worker asks | Tables that hold the answer |
| --- | --- |
| "What is my salary this month?" | `payroll_runs` finds the month, `payslips` has the totals, `payslip_lines` the details |
| "Why was 2,000 cut from my pay?" | The same three tables, only the lines with `line_type` = `deduction` |
| "How many OT hours do I have this month?" | `ot_records`: add up `hours` and `amount` |
| "How many leave days do I have left?" | `leave_balances`: `entitled_days` minus `taken_days` |
| "Was I marked absent on Monday?" | `attendance` |
| "What is my shift tomorrow?" | `shift_roster` finds the day, `shifts` has the times |
| "What is my EPF balance?" | `epf_opening_balances` plus `epf_etf_ledger`, with `payroll_runs` for the months |
| "What is my ETF balance?" | The same, with `etf_opening_balances` |

The employee ID always comes from the login session, never from the message. `users` and `audit_log`
are used on the way (login and history), but they do not hold the answer.

PostgreSQL checks this too (T2.6, [decision 0011](decisions/0011-access-control.md)). The API logs in as
`xhr_app`, which sees only the logged-in employee's rows in the nine tables with pay, leave, time and
EPF/ETF data. **A new table needs its own `GRANT`, and a policy if it holds employee data**, in its
migration. Test P2-A2 fails until the table is in one of its two lists.

Tools never read these tables themselves. They ask `HRSystem` in
[app/adapters/hr/interface.py](../app/adapters/hr/interface.py), and the adapter in
[postgres.py](../app/adapters/hr/postgres.py) does the SQL (T2.4).

## The tables in simple words

**From Phase 1 (not changed)**

- `companies`, `sections`: one company with several sections. They replace the plants, departments and
  lines of the original plan.
- `employees`: the HR record of each worker.
- `users`: XHR accounts, at most one per employee.
- `audit_log`: what happened to the accounts, and which tool read HR data. Rows can only be added.

**Time and leave (migration 0005)**

| Table | One row is | The database refuses |
| --- | --- | --- |
| `shifts` | A kind of shift, e.g. "Night". An end before the start means "the next morning" | Two shifts with one name; the same start and end |
| `shift_roster` | The shift **planned** for one worker on one day. No row: no shift is planned | Two shifts for one worker on one day |
| `attendance` | What **really happened**: `present`, `absent` or `leave` | Two rows for one day; a leave type without leave; a check-in without `present`; a check-out before the check-in |
| `leave_balances` | One leave type for one worker in one year | Anything but 14 annual, 7 casual and 7 sick days; more days taken than entitled |
| `ot_records` | Overtime on one day | An amount that is not hours × hourly rate × 1.5; OT on a day without attendance |

**Pay (migration 0006; the ETF opening balance is 0007)**

| Table | One row is | The database refuses |
| --- | --- | --- |
| `payroll_runs` | The payroll of one month. `month` is the first day, e.g. 2026-12-01. Empty `published_at`: tell the worker "not available yet" | Two runs for one month |
| `payslips` | One worker's totals for one month | A second payslip for the month; a net that is not gross minus deductions; totals below 0 |
| `payslip_lines` | One line. Earnings: `basic`, `overtime`. Deductions: `epf_employee`, `advance`, `meals`, `welfare`. Amounts are always above 0; `line_type` says if it is added or cut | Other codes; an earning marked as a deduction; the same code twice |
| `epf_etf_ledger` | EPF and ETF of one worker for one month. The company pays `epf_employer` and `etf_employer`; they are not cut from the pay | Anything but exactly 8%, 12% and 3% of `epf_wages`; a month without a payslip |
| `epf_opening_balances` | The EPF an employee already had at the start of the day `as_of`, before our first month | Two rows for one employee; an amount below 0 |
| `etf_opening_balances` | The same for ETF | The same |

## Design choices

1. **Exact money.** Amounts are in LKR, stored as `NUMERIC(12,2)` and read as Python `Decimal`. Floats
   are never used, because they cannot store most cents exactly.
2. **Half a cent is rounded up.** PostgreSQL does this, but Python's `round()` does not always. Python
   code that calculates pay must use `ROUND_HALF_UP`, or the database refuses the row.
3. **The company's rates are database rules**, so a wrong EPF or OT amount cannot be saved. Changing a
   rate needs a new migration that also keeps old months valid. Review this before a real pilot.
4. **Days left is calculated, not stored**, so it always agrees with the other two numbers. Leave is in
   whole days, because the plan does not mention half days.
5. **The hourly rate is saved on each OT record**, so old OT stays correct after a pay rise.
6. **`employees` has no salary column.** The lookup page reads this table before login, so pay data is
   kept away from it. Skill grade, needed for shift swaps, waits for Phase 4.
7. **Indexes.** An index helps the database find rows fast, like the index of a book. The keys start
   with `employee_id`, so "my own rows" are fast to find. Two more are on `shift_roster.shift_id` and
   `payslips.payroll_run_id`.

## Dates and times

One rule for the whole app, decided by Kaumini (developer), 17 Dec 2026:

| What | Rule | Examples |
| --- | --- | --- |
| A **moment** (date and time) | Stored and calculated in UTC, always with a time zone (`timestamptz`) | `check_in`, `published_at`, `locked_until`, `audit_log.at` |
| A **day or month** | The calendar in Sri Lanka (`Asia/Colombo`, UTC + 5:30), stored as a plain `date` | `work_date`, `payroll_runs.month`, "today", "tomorrow", "this month" |
| A **shift time** | The clock on the wall in Sri Lanka, stored as a plain `time` | `shifts.starts_at` |

- **Why it matters:** from 00:00 to 05:30 in Sri Lanka, UTC is still on the day before. On the first of the
  month, it is even in the month before.
- **"Today"** comes only from `today(clock)` in [app/core/clock.py](../app/core/clock.py). "Tomorrow" is
  that day plus 1, and "this month" is the month of that day.
- **A night shift belongs to the day it starts.** A shift from 22:00 on 30 November to 06:00 on 1 December
  has `work_date` 30 November, and all its OT counts in November.
- **Shown to people:** a moment is changed to Sri Lankan time first.
- **In SQL:** compare a `date` with a `date`. `date_trunc` gives a moment, so add `::date` to its result.
- **What protects the rule:** every database connection is set to UTC, ruff (`DTZ`) refuses times without a
  time zone, and the `T2_4` tests check a night shift at the end of a month.

## Rules the database cannot check

These need several rows, so the data generator (T2.3) must follow them and test P2-I1 must prove it:

- `epf_wages` equals the `basic` line, and `hourly_rate` is that basic pay / 200.
- `as_of` is the first day of the first month in the ledger, for EPF and ETF, so no month is counted
  twice.
- The lines of a payslip add up to its `gross` and `total_deductions`.
- The `overtime` line equals the month's `ot_records`, and the `epf_employee` line equals the ledger.
- `taken_days` equals the leave days in `attendance`, and OT is only on days with status `present`.
- OT is at most 60 hours a month (warning after 50).

## Pay rules

Decided by Kaumini (developer), 17 Dec 2026, to be reviewed by the senior at the gate. The reasons are
in [decision 0010](decisions/0010-pay-rules-and-fake-data.md).

1. **EPF and ETF** are calculated on the basic pay only, not on OT: EPF 8% (employee) and 12%
   (employer), ETF 3% (employer).
2. **Hourly rate** = monthly basic / 200. **OT pay** = hourly rate × 1.5 × OT hours.
3. **EPF balance** = `epf_opening_balances.amount` + all `epf_employee` and `epf_employer` amounts in
   the ledger. **ETF balance** = `etf_opening_balances.amount` + all `etf_employer` amounts. The opening
   balances are fake and set by the generator. Months that are not published yet are not counted.
4. **Absence** does not change the pay: the basic pay is always paid in full.
5. **Fake data:** 2,000 employees in 10 sections, made by [data/generate.py](../data/generate.py)
   (T2.3). Seen from the day `AS_OF` (normally today): the 6 full months before it have payslips, the
   current month has attendance and OT up to yesterday but no payslip, and the roster covers the next 14
   days.

Example: basic 30,020.00 gives an hourly rate of 150.10. 2.5 hours of OT pay 562.88. EPF is 2,401.60
(employee) and 3,602.40 (employer), ETF is 900.60.
