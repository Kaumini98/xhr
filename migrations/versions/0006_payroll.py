"""Add payroll runs, payslips, the EPF/ETF ledger and EPF opening balances (T2.2)."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

# Copied from app/core/models.py on purpose: an old migration must never change.
MONEY = sa.Numeric(12, 2)


def upgrade() -> None:
    op.create_table(
        "payroll_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_payroll_runs"),
        sa.UniqueConstraint("month", name="uq_payroll_runs_month"),
        sa.CheckConstraint(
            "extract(day FROM month) = 1", name=op.f("ck_payroll_runs_month_is_first_day")
        ),
    )
    op.create_table(
        "payslips",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("payroll_run_id", sa.Integer(), nullable=False),
        sa.Column("gross", MONEY, nullable=False),
        sa.Column("total_deductions", MONEY, nullable=False),
        sa.Column("net", MONEY, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_payslips"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_payslips_employee_id"
        ),
        sa.ForeignKeyConstraint(
            ["payroll_run_id"], ["payroll_runs.id"], name="fk_payslips_payroll_run_id"
        ),
        sa.UniqueConstraint(
            "employee_id", "payroll_run_id", name="uq_payslips_employee_id_payroll_run_id"
        ),
        sa.CheckConstraint(
            "gross >= 0 AND total_deductions >= 0 AND net >= 0",
            name=op.f("ck_payslips_not_negative"),
        ),
        sa.CheckConstraint(
            "net = gross - total_deductions", name=op.f("ck_payslips_net_is_correct")
        ),
    )
    op.create_index("ix_payslips_payroll_run_id", "payslips", ["payroll_run_id"])
    op.create_table(
        "payslip_lines",
        sa.Column("payslip_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(20), nullable=False),
        sa.Column("line_type", sa.String(10), nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.PrimaryKeyConstraint("payslip_id", "code", name="pk_payslip_lines"),
        sa.ForeignKeyConstraint(
            ["payslip_id"], ["payslips.id"], name="fk_payslip_lines_payslip_id"
        ),
        sa.CheckConstraint(
            "(line_type = 'earning' AND code IN ('basic', 'overtime')) OR (line_type = 'deduction'"
            " AND code IN ('epf_employee', 'advance', 'meals', 'welfare'))",
            name=op.f("ck_payslip_lines_code_matches_type"),
        ),
        sa.CheckConstraint("amount > 0", name=op.f("ck_payslip_lines_amount_positive")),
    )
    op.create_table(
        "epf_etf_ledger",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("payroll_run_id", sa.Integer(), nullable=False),
        sa.Column("epf_wages", MONEY, nullable=False),
        sa.Column("epf_employee", MONEY, nullable=False),
        sa.Column("epf_employer", MONEY, nullable=False),
        sa.Column("etf_employer", MONEY, nullable=False),
        sa.PrimaryKeyConstraint("employee_id", "payroll_run_id", name="pk_epf_etf_ledger"),
        sa.ForeignKeyConstraint(
            ["employee_id", "payroll_run_id"],
            ["payslips.employee_id", "payslips.payroll_run_id"],
            name="fk_epf_etf_ledger_employee_id",
        ),
        sa.CheckConstraint("epf_wages > 0", name=op.f("ck_epf_etf_ledger_epf_wages_positive")),
        sa.CheckConstraint(
            "epf_employee = round(epf_wages * 0.08, 2)",
            name=op.f("ck_epf_etf_ledger_epf_employee_is_8"),
        ),
        sa.CheckConstraint(
            "epf_employer = round(epf_wages * 0.12, 2)",
            name=op.f("ck_epf_etf_ledger_epf_employer_is_12"),
        ),
        sa.CheckConstraint(
            "etf_employer = round(epf_wages * 0.03, 2)",
            name=op.f("ck_epf_etf_ledger_etf_employer_is_3"),
        ),
    )
    op.create_table(
        "epf_opening_balances",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.PrimaryKeyConstraint("employee_id", name="pk_epf_opening_balances"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_epf_opening_balances_employee_id"
        ),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_epf_opening_balances_amount_not_negative")),
    )


def downgrade() -> None:
    """Deletes all pay data. Only for development and tests."""
    op.drop_table("epf_opening_balances")
    op.drop_table("epf_etf_ledger")
    op.drop_table("payslip_lines")
    op.drop_table("payslips")
    op.drop_table("payroll_runs")
