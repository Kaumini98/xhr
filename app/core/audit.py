"""The audit log (T1.8, decision 0008): who did what with an account or HR data, and when.

Rows can be added but never changed or removed: a trigger in the database refuses it.
Privacy rule: never pass a phone number, PIN, name or message text to `record`.
"""

from typing import Literal

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.models import AuditEntry, Employee

ToolName = Literal[
    "get_payslip",
    "explain_deductions",
    "get_leave_balance",
    "get_ot_summary",
    "get_attendance",
    "get_shift_roster",
    "get_epf_etf_balance",
]
AccountAction = Literal["register", "set_pin", "login", "lockout", "logout", "unlock", "reset_pin"]
Action = AccountAction | ToolName | Literal["unknown_tool"]
Actor = Literal["worker", "admin"]


async def record(
    conn: AsyncConnection,
    action: Action,
    outcome: str,
    employee_id: str,
    actor: Actor = "worker",
) -> None:
    """Add one row. `outcome` is "ok" or the result code of the refusal.

    It is saved together with the other changes of `conn`: all of them, or none.
    """
    # People can type a phone number or a name as their ID, so only the ID of a real employee
    # is saved. For anything else this finds nothing, and the column stays empty.
    real_id = select(Employee.employee_id).where(Employee.employee_id == employee_id)
    row = insert(AuditEntry).values(
        actor=actor, employee_id=real_id.scalar_subquery(), action=action, outcome=outcome
    )
    # inline(): do not read the new row's number back. The app may add rows but not read them.
    await conn.execute(row.inline())
