"""The database tables, described as Python classes.

    companies -> sections -> employees -> users

`employees` is the HR record. `users` holds XHR accounts: at most one per employee.
`audit_log` stands alone: what happened to the accounts.
After changing a class here, add a migration in migrations/versions/ as well.
Never log an employee's name or phone number.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    MetaData,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# One way to store a phone number: +94 and 9 digits, e.g. +94000000001.
PHONE_RULE = r"phone_number ~ '^\+94[0-9]{9}$'"


# The same four as LANGUAGES in app/core/language.py.
LANGUAGE_RULE = "preferred_language IN ('sinhala', 'tamil', 'english', 'singlish')"


class Base(DeclarativeBase):
    # Gives every rule a predictable name, e.g. "uq_users_phone_number".
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
        }
    )


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Section(Base):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("company_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
    name: Mapped[str] = mapped_column(String(100))


class Employee(Base):
    """An HR record. The company is found through the section."""

    __tablename__ = "employees"
    __table_args__ = (CheckConstraint(PHONE_RULE, name="phone_format"),)

    employee_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"), index=True)
    # HR records can have no phone, or one phone shared by two employees.
    phone_number: Mapped[str | None] = mapped_column(String(12))


class User(Base):
    """An XHR account, created by registration (T1.3)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(PHONE_RULE, name="phone_format"),
        CheckConstraint(LANGUAGE_RULE, name="preferred_language_known"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), unique=True)
    phone_number: Mapped[str] = mapped_column(String(12), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Argon2 hash, never the PIN itself. Empty until the worker sets a PIN (T1.4).
    pin_hash: Mapped[str | None] = mapped_column(String(200))
    failed_pin_attempts: Mapped[int] = mapped_column(server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Chosen with the "language" command (T1.5). Empty: follow the language of each message.
    preferred_language: Mapped[str | None] = mapped_column(String(10))


class AuditEntry(Base):
    """One event (T1.8). Add rows only with app/core/audit.py; the database refuses changes."""

    __tablename__ = "audit_log"
    # Only small letters and "_": a phone number, PIN or date does not fit, even by mistake.
    __table_args__ = tuple(
        CheckConstraint(f"{name} ~ '^[a-z_]+$'", name=f"{name}_is_code")
        for name in ("actor", "action", "outcome")
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actor: Mapped[str] = mapped_column(String(30))
    # Empty if the typed ID is not a real employee. Not a foreign key on purpose: audit rows
    # must not stop HR from deleting an employee.
    employee_id: Mapped[str | None] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(30))
    outcome: Mapped[str] = mapped_column(String(30))
