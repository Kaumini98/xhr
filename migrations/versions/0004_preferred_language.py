"""Add the worker's preferred language to users (T1.5)."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

RULE = op.f("ck_users_preferred_language_known")


def upgrade() -> None:
    op.add_column("users", sa.Column("preferred_language", sa.String(10), nullable=True))
    # Copied from app/core/models.py on purpose: an old migration must never change.
    op.create_check_constraint(
        RULE, "users", "preferred_language IN ('sinhala', 'tamil', 'english', 'singlish')"
    )


def downgrade() -> None:
    op.drop_constraint(RULE, "users", type_="check")
    op.drop_column("users", "preferred_language")
