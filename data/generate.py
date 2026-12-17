"""Fill the HR tables with fake data for 2,000 employees (T2.3).

Run with: make generate, or make generate AS_OF=2027-01-05 to act as if that day is today.

Part 1 makes the rows in plain Python. Every number is made once and the rest is calculated from
it: roster -> attendance -> OT -> payslip lines -> totals -> EPF and ETF. So they always agree.
Part 2 saves the rows. It REPLACES all time, leave and pay data, but never changes accounts, the
audit log or employees that already exist.

The same seed and the same AS_OF always give the same data.
The rules are in docs/data-model.md and decision 0010.
Print only counts: never names or amounts.
"""

import argparse
import asyncio
import time as timer
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from random import Random
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.config import Settings, get_settings
from app.core.db import create_engine
from app.core.models import Base
from tools.seed_employees import SECTIONS, SEED_PEOPLE, add_people, employee_id

SEED = 2026
ALL_SECTIONS = [*SECTIONS, "Ironing", "Washing", "Embroidery", "Stores", "Maintenance"]
PEOPLE_PER_SECTION = 200

PAYSLIP_MONTHS = 6
ROSTER_AHEAD = timedelta(days=14)

SRI_LANKA = timezone(timedelta(hours=5, minutes=30))
SHIFTS = [
    (1, "Morning", time(6), time(14)),
    (2, "Evening", time(14), time(22)),
    (3, "Night", time(22), time(6)),
]
SHIFT_LENGTH = timedelta(hours=8)
LEAVE_DAYS = {"annual": 14, "casual": 7, "sick": 7}
ABSENT_CHANCE = 0.015

MEAL_PRICE = 60  # for each day present
WELFARE = Decimal(200)  # a month

# In the order they are saved: a row must come after the rows it points to.
TABLES = [
    "shifts",
    "shift_roster",
    "attendance",
    "leave_balances",
    "ot_records",
    "payroll_runs",
    "payslips",
    "payslip_lines",
    "epf_etf_ledger",
    "epf_opening_balances",
    "etf_opening_balances",
]

# Table name -> its rows. The values have the same order as the columns in app/core/models.py.
Rows = dict[str, list[tuple[Any, ...]]]


# --- Part 1: make the rows ---------------------------------------------------


def money(amount: Decimal) -> Decimal:
    """Round to cents; half a cent goes up, as in PostgreSQL."""
    return amount.quantize(Decimal("0.01"), ROUND_HALF_UP)


def all_people() -> dict[int, str]:
    """Employee number -> section. The first 50 stay where `make seed` puts them."""
    people = dict(SEED_PEOPLE)
    for section in ALL_SECTIONS:
        missing = PEOPLE_PER_SECTION - list(people.values()).count(section)
        start = len(people) + 1
        people.update(dict.fromkeys(range(start, start + missing), section))
    return people


@dataclass(frozen=True)
class Calendar:
    """Which days and months the data covers, seen from the day `as_of`."""

    as_of: date
    months: list[date]  # the first days of the 6 full months before as_of: these get payslips
    work_days: list[date]  # on the roster, until 2 weeks after as_of
    past_days: list[date]  # with attendance, until the day before as_of
    years: list[int]  # with leave balances


def make_calendar(as_of: date) -> Calendar:
    months = [as_of.replace(day=1)]
    while len(months) <= PAYSLIP_MONTHS:
        months.insert(0, (months[0] - timedelta(days=1)).replace(day=1))
    months.pop()  # the current month is not finished, so it has no payslip
    length = (as_of + ROSTER_AHEAD - months[0]).days + 1
    days = (months[0] + timedelta(days=n) for n in range(length))
    work_days = [day for day in days if day.weekday() != 6]  # Sundays are free
    past_days = [day for day in work_days if day < as_of]
    return Calendar(as_of, months, work_days, past_days, sorted({months[0].year, as_of.year}))


def _share_ot(rng: Random, days: list[date], as_of: date) -> dict[date, int]:
    """Choose the OT of one month: day -> number of half hours, at most 8 a day.

    About 15% of the months have no OT and 3% have more than 50 hours. Never more than 60.
    """
    kind = rng.random()
    target = 0 if kind < 0.15 else rng.randint(101, 120) if kind > 0.97 else rng.randint(2, 100)
    if days[0] >= as_of.replace(day=1):
        target = target * (as_of.day - 1) // 31  # only a part of this month has passed
    target = min(target, 8 * len(days))
    shared = {}
    for used, day in enumerate(rng.sample(days, len(days)), start=1):
        must_take = target - 8 * (len(days) - used)  # what the other days cannot hold
        half_hours = rng.randint(max(0, must_take), min(8, target))
        if half_hours:
            shared[day] = half_hours
        target -= half_hours
    return shared


def _add_employee(rows: Rows, number: int, seed: int, calendar: Calendar) -> None:
    employee = employee_id(number)
    # An own random generator each, so one employee's data does not depend on the others.
    rng = Random(f"{seed}:{employee}")
    basic = Decimal(rng.randrange(30_000, 60_001, 2))  # even rupees: / 200 gives whole cents
    hourly_rate = money(basic / 200)

    # Leave: choose how many days of each type, then which days.
    leave_days: dict[date, str] = {}
    for year in calendar.years:
        days_in_year = [day for day in calendar.past_days if day.year == year]
        for leave_type, entitled in LEAVE_DAYS.items():
            # At most 1 day in 10 for each type, so a few days in January have little leave.
            taken = rng.randint(0, min(entitled, len(days_in_year) // 10))
            free_days = [day for day in days_in_year if day not in leave_days]
            leave_days.update(dict.fromkeys(rng.sample(free_days, taken), leave_type))
            rows["leave_balances"].append((employee, year, leave_type, entitled, taken))

    present: dict[date, list[date]] = defaultdict(list)  # first day of the month -> days
    for day in calendar.past_days:
        if day in leave_days:
            rows["attendance"].append((employee, day, "leave", leave_days[day], None, None))
        elif rng.random() < ABSENT_CHANCE:
            rows["attendance"].append((employee, day, "absent", None, None, None))
        else:
            present[day.replace(day=1)].append(day)

    ot_pay: dict[date, Decimal] = defaultdict(Decimal)
    ot_days: dict[date, int] = {}
    for month, days in present.items():
        for day, half_hours in _share_ot(rng, days, calendar.as_of).items():
            ot_days[day] = half_hours
            hours = Decimal(half_hours) / 2
            amount = money(hours * hourly_rate * Decimal("1.5"))
            rows["ot_records"].append((employee, day, hours, hourly_rate, amount))
            ot_pay[month] += amount

    present_days = {day for days in present.values() for day in days}
    for day in calendar.work_days:
        # The shift changes every week, and the three groups never have the same one.
        # Day 1 of toordinal() is a Monday, so this counts whole weeks, also across New Year.
        week = (day.toordinal() - 1) // 7
        shift_id, _, starts_at, _ = SHIFTS[(week + number) % len(SHIFTS)]
        rows["shift_roster"].append((employee, day, shift_id))
        if day in present_days:
            start = datetime.combine(day, starts_at, SRI_LANKA)
            check_in = start + timedelta(minutes=rng.randint(-15, 5))
            # Up to 10 minutes to leave. 30 minutes or more would be another half hour of OT.
            minutes = 30 * ot_days.get(day, 0) + rng.randint(0, 10)
            check_out = start + SHIFT_LENGTH + timedelta(minutes=minutes)
            rows["attendance"].append((employee, day, "present", None, check_in, check_out))

    days_present = {month: len(days) for month, days in present.items()}
    _add_pay(rows, rng, number, calendar.months, basic, ot_pay, days_present)


def _add_pay(
    rows: Rows,
    rng: Random,
    number: int,
    months: list[date],
    basic: Decimal,
    ot_pay: dict[date, Decimal],
    days_present: dict[date, int],
) -> None:
    employee = employee_id(number)
    epf_employee = money(basic * Decimal("0.08"))
    epf_employer = money(basic * Decimal("0.12"))
    etf_employer = money(basic * Decimal("0.03"))
    eats_here = rng.random() < 0.6
    in_welfare = rng.random() < 0.8

    for run_id, month in enumerate(months, start=1):
        payslip_id = (number - 1) * len(months) + run_id
        earnings = {"basic": basic, "overtime": ot_pay.get(month, Decimal(0))}
        deductions = {"epf_employee": epf_employee}
        if rng.random() < 0.15:  # whole 500s, at most 30% of the basic pay
            deductions["advance"] = Decimal(500 * rng.randint(2, int(basic * 3 / 10) // 500))
        if eats_here:
            deductions["meals"] = Decimal(MEAL_PRICE * days_present.get(month, 0))
        if in_welfare:
            deductions["welfare"] = WELFARE

        gross, cut = sum(earnings.values()), sum(deductions.values())
        rows["payslips"].append((payslip_id, employee, run_id, gross, cut, gross - cut))
        for line_type, lines in (("earning", earnings), ("deduction", deductions)):
            for code, amount in lines.items():
                if amount:  # a line of 0 is not allowed
                    rows["payslip_lines"].append((payslip_id, code, line_type, amount))
        rows["epf_etf_ledger"].append(
            (employee, run_id, basic, epf_employee, epf_employer, etf_employer)
        )

    months_before = rng.randint(0, 120)  # invented: up to 10 years in the company
    epf_before = (epf_employee + epf_employer) * months_before
    rows["epf_opening_balances"].append((employee, months[0], epf_before))
    rows["etf_opening_balances"].append((employee, months[0], etf_employer * months_before))


def make_rows(numbers: list[int], as_of: date, seed: int = SEED) -> Rows:
    """All rows for these employee numbers. Does not use the database."""
    calendar = make_calendar(as_of)
    rows: Rows = {table: [] for table in TABLES}
    rows["shifts"] = list(SHIFTS)
    for run_id, month in enumerate(calendar.months, start=1):
        # Published as soon as the month is over, so all 6 are ready on any as_of day.
        published = (month + timedelta(days=31)).replace(day=1)
        published_at = datetime.combine(published, time(0), SRI_LANKA).astimezone(UTC)
        rows["payroll_runs"].append((run_id, month, published_at))
    for number in numbers:
        _add_employee(rows, number, seed, calendar)
    return rows


# --- Part 2: save the rows ---------------------------------------------------


async def _replace_rows(conn: AsyncConnection, rows: Rows) -> None:
    await conn.execute(text(f"TRUNCATE {', '.join(TABLES)}"))
    # COPY is PostgreSQL's fast way to load many rows. The database still checks every rule.
    driver: Any = (await conn.get_raw_connection()).driver_connection
    for table in TABLES:
        columns = [column.name for column in Base.metadata.tables[table].columns]
        await driver.copy_records_to_table(table, records=rows[table], columns=columns)
    # We chose these IDs ourselves, so tell PostgreSQL where to continue counting.
    for table in ("shifts", "payroll_runs", "payslips"):
        await conn.execute(
            text(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), max(id)) FROM {table}")
        )
    await conn.execute(text("ANALYZE"))  # helps PostgreSQL to choose fast queries


async def generate(settings: Settings, as_of: date, seed: int = SEED) -> dict[str, int]:
    """Add the employees, replace all HR data, and return how many rows were made."""
    if settings.app_env not in {"local", "test"}:
        raise ValueError("Fake data is only for APP_ENV=local or test")
    people = all_people()
    rows = make_rows(list(people), as_of, seed)
    engine = create_engine(settings)
    try:
        async with engine.begin() as conn:  # all rows are saved together, or none
            await add_people(conn, people)
            await _replace_rows(conn, rows)
    finally:
        await engine.dispose()
    return {"employees": len(people)} | {table: len(rows[table]) for table in TABLES}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fill the HR tables with fake data.")
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=datetime.now(SRI_LANKA).date(),
        metavar="YYYY-MM-DD",
        help="act as if this day is today (default: the real today)",
    )
    as_of = parser.parse_args().as_of
    started = timer.perf_counter()
    print(f"Data as of {as_of}")
    for name, count in asyncio.run(generate(get_settings(), as_of)).items():
        print(f"{name:22}{count:>9,}")
    print(f"Done in {timer.perf_counter() - started:.0f} seconds")
