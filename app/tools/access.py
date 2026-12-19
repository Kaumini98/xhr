"""The only door to the HR tools (T2.6, decision 0011). The model never reaches a tool another way.

- The employee ID comes from the login session. No tool has an argument for it.
- Every call writes one audit row, also when it is refused. The row has the tool name and a result
  code: never an amount, a month, or what the model sent.
"""

from collections.abc import Awaitable, Callable, Mapping
from typing import Any, NamedTuple

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.hr.postgres import PostgresHRSystem
from app.core.audit import ToolName, record
from app.core.clock import Clock
from app.core.sessions import Session
from app.tools import hr
from app.tools.hr import ToolError
from app.tools.schemas import (
    AttendanceArguments,
    MonthArguments,
    NoArguments,
    RosterArguments,
    ToolArguments,
    tool_spec,
)


class NotVerified(ToolError):
    code = "not_verified"

    def __init__(self) -> None:
        super().__init__("Please log in with your PIN")


class UnknownTool(ToolError):
    code = "unknown_tool"

    def __init__(self) -> None:
        super().__init__("There is no tool with this name")


class BadArguments(ToolError):
    code = "bad_arguments"

    def __init__(self) -> None:
        super().__init__("The tool does not accept these arguments. It answers only about you")


class Tool(NamedTuple):
    run: Callable[..., Awaitable[Any]]
    # What the model may send; never anything that names a person.
    schema: type[ToolArguments]
    description: str  # for the model

    @property
    def arguments(self) -> frozenset[str]:
        return frozenset(self.schema.model_fields)


TOOLS: dict[ToolName, Tool] = {
    "get_payslip": Tool(
        hr.get_payslip,
        MonthArguments,
        "The worker's own payslip: gross, deductions, net, lines, pay period, worked days.",
    ),
    "explain_deductions": Tool(
        hr.explain_deductions,
        MonthArguments,
        "Why the worker's own net pay is lower than gross: each deduction, its amount and reason.",
    ),
    "get_leave_balance": Tool(
        hr.get_leave_balance,
        MonthArguments,
        "The worker's own leave balances for the year of the month: entitled, taken, left.",
    ),
    "get_ot_summary": Tool(
        hr.get_ot_summary, MonthArguments, "The worker's own overtime (OT) hours and amount."
    ),
    "get_attendance": Tool(
        hr.get_attendance,
        AttendanceArguments,
        "What really happened on the worker's own work days: present, absent or leave, times.",
    ),
    "get_shift_roster": Tool(
        hr.get_shift_roster,
        RosterArguments,
        "The worker's own planned shifts. unknown_days are not planned yet: never call them free.",
    ),
    "get_epf_etf_balance": Tool(
        hr.get_epf_etf_balance,
        NoArguments,
        "The worker's own EPF and ETF balance; last_month is the newest month counted.",
    ),
}

# What the model is offered. It never sees an argument for the employee.
TOOL_SPECS = [tool_spec(name, tool.description, tool.schema) for name, tool in TOOLS.items()]


def _check(tool: Tool, arguments: Mapping[str, Any] | str) -> dict[str, Any]:
    """The arguments as the tool wants them, or BadArguments. Text is JSON from the model."""
    try:
        if isinstance(arguments, str):
            return tool.schema.model_validate_json(arguments or "{}").model_dump()
        return tool.schema.model_validate(arguments).model_dump()
    except ValidationError:
        raise BadArguments from None  # never the error text: it repeats what the model sent


async def _run(
    engine: AsyncEngine,
    clock: Clock,
    session: Session | None,
    tool: Tool | None,
    arguments: Mapping[str, Any] | str,
) -> Any:
    if session is None or not session.pin_verified or clock() >= session.expires_at:
        raise NotVerified
    if tool is None:
        raise UnknownTool
    # Refuse the whole call. If an extra "name" were only ignored, the worker's own salary could
    # be shown as the salary of somebody else.
    checked = _check(tool, arguments)
    system = PostgresHRSystem(engine, session.employee_id)
    return await tool.run(system, clock, session.employee_id, **checked)


async def run_tool(
    engine: AsyncEngine,
    clock: Clock,
    session: Session | None,
    name: str,
    arguments: Mapping[str, Any] | str,
) -> Any:
    """Run one tool for the logged-in worker, or raise a `ToolError`.

    `name` and `arguments` come from the model, so they are not trusted. `arguments` can be the
    model's JSON text: it is checked here, so a refused call is audited too.
    """
    # A name made up by the model could contain personal data, so it is never saved.
    action = next((known for known in TOOLS if known == name), None)
    outcome = "failed"  # stays if something unexpected breaks, e.g. the database
    try:
        tool = TOOLS[action] if action else None
        answer = await _run(engine, clock, session, tool, arguments)
        outcome = "ok"
    except ToolError as error:
        outcome = error.code
        raise
    finally:
        # Before the answer is returned: if this row cannot be saved, nobody gets the data.
        async with engine.begin() as conn:
            employee_id = session.employee_id if session else ""
            await record(conn, action or "unknown_tool", outcome, employee_id)
    return answer
