"""The only door to the HR tools (T2.6, decision 0011). The model never reaches a tool another way.

- The employee ID comes from the login session. No tool has an argument for it.
- Every call writes one audit row, also when it is refused. The row has the tool name and a result
  code: never an amount, a month, or what the model sent.
"""

from collections.abc import Awaitable, Callable, Mapping
from typing import Any, NamedTuple

from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.hr.postgres import PostgresHRSystem
from app.core.audit import ToolName, record
from app.core.clock import Clock
from app.core.sessions import Session
from app.tools import hr
from app.tools.hr import ToolError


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
    arguments: frozenset[str]  # what the model may send; never anything that names a person


TOOLS: dict[ToolName, Tool] = {
    "get_payslip": Tool(hr.get_payslip, frozenset({"month"})),
    "explain_deductions": Tool(hr.explain_deductions, frozenset({"month"})),
    "get_leave_balance": Tool(hr.get_leave_balance, frozenset({"month"})),
    "get_ot_summary": Tool(hr.get_ot_summary, frozenset({"month"})),
    "get_attendance": Tool(hr.get_attendance, frozenset({"month", "day"})),
    "get_shift_roster": Tool(hr.get_shift_roster, frozenset({"when"})),
    "get_epf_etf_balance": Tool(hr.get_epf_etf_balance, frozenset()),
}


async def _run(
    engine: AsyncEngine,
    clock: Clock,
    session: Session | None,
    tool: Tool | None,
    arguments: Mapping[str, Any],
) -> Any:
    if session is None or not session.pin_verified or clock() >= session.expires_at:
        raise NotVerified
    if tool is None:
        raise UnknownTool
    # Refuse the whole call. If an extra "name" were only ignored, the worker's own salary could
    # be shown as the salary of somebody else.
    if not tool.arguments.issuperset(arguments):
        raise BadArguments
    if not all(value is None or isinstance(value, str) for value in arguments.values()):
        raise BadArguments
    system = PostgresHRSystem(engine, session.employee_id)
    return await tool.run(system, clock, session.employee_id, **arguments)


async def run_tool(
    engine: AsyncEngine,
    clock: Clock,
    session: Session | None,
    name: str,
    arguments: Mapping[str, Any],
) -> Any:
    """Run one tool for the logged-in worker, or raise a `ToolError`.

    `name` and `arguments` come from the model, so they are not trusted.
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
