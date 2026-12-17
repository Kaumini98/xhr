"""Add shifts, roster, attendance, leave balances and OT records (T2.2)."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# Copied from app/core/models.py on purpose: an old migration must never change.
LEAVE_TYPE_RULE = "leave_type IN ('annual', 'casual', 'sick')"


def upgrade() -> None:
    op.create_table(
        "shifts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("starts_at", sa.Time(), nullable=False),
        sa.Column("ends_at", sa.Time(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_shifts"),
        sa.UniqueConstraint("name", name="uq_shifts_name"),
        sa.CheckConstraint("starts_at <> ends_at", name=op.f("ck_shifts_has_length")),
    )
    op.create_table(
        "shift_roster",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("shift_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("employee_id", "work_date", name="pk_shift_roster"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_shift_roster_employee_id"
        ),
        sa.ForeignKeyConstraint(["shift_id"], ["shifts.id"], name="fk_shift_roster_shift_id"),
    )
    op.create_index("ix_shift_roster_shift_id", "shift_roster", ["shift_id"])
    op.create_table(
        "attendance",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("leave_type", sa.String(10), nullable=True),
        sa.Column("check_in", sa.DateTime(timezone=True), nullable=True),
        sa.Column("check_out", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("employee_id", "work_date", name="pk_attendance"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_attendance_employee_id"
        ),
        sa.CheckConstraint(
            "status IN ('present', 'absent', 'leave')", name=op.f("ck_attendance_status_known")
        ),
        sa.CheckConstraint(LEAVE_TYPE_RULE, name=op.f("ck_attendance_leave_type_known")),
        sa.CheckConstraint(
            "(status = 'leave') = (leave_type IS NOT NULL)",
            name=op.f("ck_attendance_leave_type_only_on_leave"),
        ),
        sa.CheckConstraint(
            "(status = 'present') = (check_in IS NOT NULL)",
            name=op.f("ck_attendance_check_in_only_if_present"),
        ),
        sa.CheckConstraint(
            "check_out IS NULL OR (check_in IS NOT NULL AND check_out > check_in)",
            name=op.f("ck_attendance_check_out_after_check_in"),
        ),
    )
    op.create_table(
        "leave_balances",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("leave_type", sa.String(10), nullable=False),
        sa.Column("entitled_days", sa.Integer(), nullable=False),
        sa.Column("taken_days", sa.Integer(), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint("employee_id", "year", "leave_type", name="pk_leave_balances"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_leave_balances_employee_id"
        ),
        sa.CheckConstraint(LEAVE_TYPE_RULE, name=op.f("ck_leave_balances_leave_type_known")),
        sa.CheckConstraint(
            "entitled_days = CASE leave_type WHEN 'annual' THEN 14 ELSE 7 END",
            name=op.f("ck_leave_balances_entitled_days_by_type"),
        ),
        sa.CheckConstraint(
            "taken_days BETWEEN 0 AND entitled_days",
            name=op.f("ck_leave_balances_taken_days_in_range"),
        ),
    )
    op.create_table(
        "ot_records",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("hours", sa.Numeric(4, 2), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(12, 2), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.PrimaryKeyConstraint("employee_id", "work_date", name="pk_ot_records"),
        sa.ForeignKeyConstraint(
            ["employee_id", "work_date"],
            ["attendance.employee_id", "attendance.work_date"],
            name="fk_ot_records_employee_id",
        ),
        sa.CheckConstraint("hours > 0 AND hours <= 24", name=op.f("ck_ot_records_hours_in_range")),
        sa.CheckConstraint("hourly_rate > 0", name=op.f("ck_ot_records_hourly_rate_positive")),
        sa.CheckConstraint(
            "amount = round(hours * hourly_rate * 1.5, 2)",
            name=op.f("ck_ot_records_amount_is_correct"),
        ),
    )


def downgrade() -> None:
    """Deletes all time and leave data. Only for development and tests."""
    op.drop_table("ot_records")
    op.drop_table("leave_balances")
    op.drop_table("attendance")
    op.drop_table("shift_roster")
    op.drop_table("shifts")
