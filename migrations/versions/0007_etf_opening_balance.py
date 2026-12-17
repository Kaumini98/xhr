"""Add ETF opening balances, like the EPF ones (T2.3)."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "etf_opening_balances",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.PrimaryKeyConstraint("employee_id", name="pk_etf_opening_balances"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_etf_opening_balances_employee_id"
        ),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_etf_opening_balances_amount_not_negative")),
    )


def downgrade() -> None:
    """Deletes the ETF opening balances. Only for development and tests."""
    op.drop_table("etf_opening_balances")
