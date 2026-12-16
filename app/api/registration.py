"""Registration endpoints (T1.3). The rules are in app/core/registration.py."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core import registration
from app.core.rate_limit import limit_by_ip

# The full prefix is here, not added by another router, so the access log shows the full path.
router = APIRouter(prefix="/api/v1", tags=["registration"])


def get_engine(request: Request) -> AsyncEngine:
    """The database engine that create_app() opened when the API started."""
    engine: AsyncEngine = request.app.state.engine
    return engine


Engine = Annotated[AsyncEngine, Depends(get_engine)]


class EmployeeOut(BaseModel):
    """Keep this minimal: anyone who knows an Employee ID can see it."""

    name: str
    company: str
    section: str


class RegisterRequest(BaseModel):
    employee_id: Annotated[str, Field(max_length=50)]
    phone: Annotated[str, Field(max_length=30)]


# The limit stops someone from trying many IDs to list employees.
@router.get("/employees/{employee_id}/lookup", dependencies=[limit_by_ip("lookup")])
async def lookup(employee_id: str, engine: Engine) -> EmployeeOut:
    """Show who an Employee ID belongs to, so the worker can confirm it is them."""
    details = await registration.lookup(engine, employee_id)
    return EmployeeOut(name=details.name, company=details.company, section=details.section)


@router.post("/register", status_code=201, dependencies=[limit_by_ip("register")])
async def register(body: RegisterRequest, engine: Engine) -> EmployeeOut:
    """Create an account for an employee whose phone number matches the HR record."""
    details = await registration.register(engine, body.employee_id, body.phone)
    return EmployeeOut(name=details.name, company=details.company, section=details.section)
