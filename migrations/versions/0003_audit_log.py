"""Add the append-only audit log (T1.8)."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

# Copied from app/core/models.py on purpose: an old migration must never change.
CODE_COLUMNS = ("actor", "action", "outcome")


def upgrade() -> None:
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("actor", sa.String(30), nullable=False),
        sa.Column("employee_id", sa.String(20), nullable=True),
        sa.Column("action", sa.String(30), nullable=False),
        sa.Column("outcome", sa.String(30), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_audit_log"),
        *(
            sa.CheckConstraint(f"{name} ~ '^[a-z_]+$'", name=op.f(f"ck_audit_log_{name}_is_code"))
            for name in CODE_COLUMNS
        ),
    )
    # A trigger is a rule that PostgreSQL runs by itself. This one stops every change to rows
    # that are already there, also for a superuser (which our app is today).
    op.execute(
        """
        CREATE FUNCTION audit_log_refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only';
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_log_append_only
        BEFORE UPDATE OR DELETE OR TRUNCATE ON audit_log
        FOR EACH STATEMENT EXECUTE FUNCTION audit_log_refuse_change()
        """
    )


def downgrade() -> None:
    """Deletes the whole audit history. Only for development and tests."""
    op.drop_table("audit_log")
    op.execute("DROP FUNCTION audit_log_refuse_change()")
