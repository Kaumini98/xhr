"""Add the role xhr_app and row-level security for pay and HR data (T2.6, decision 0011).

The API logs in as xhr_app. It can do only what is granted here, so a new table needs its own
GRANT in a new migration. `app/db_role.py` gives the role its password: never write one here.
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

GRANTS = (
    "SELECT ON companies, sections, shifts, payroll_runs",
    # Column by column: a column that is added later stays hidden until a migration allows it.
    "SELECT (employee_id, full_name, section_id, phone_number) ON employees",
    "SELECT, INSERT, UPDATE ON users",
    "INSERT ON audit_log",
    # These give new rows their number.
    "USAGE ON SEQUENCE users_id_seq, audit_log_id_seq",
)

# Who is asking. Empty or not set: no row matches.
WHO = "current_setting('app.employee_id', true)"
OWN_ROW = f"employee_id = {WHO}"
# Table -> which rows xhr_app can see.
POLICIES = {
    "shift_roster": OWN_ROW,
    "attendance": OWN_ROW,
    "leave_balances": OWN_ROW,
    "ot_records": OWN_ROW,
    "payslips": OWN_ROW,
    # A line has no employee ID, so ask the payslip it belongs to.
    "payslip_lines": "EXISTS (SELECT 1 FROM payslips"
    f" WHERE payslips.id = payslip_lines.payslip_id AND payslips.{OWN_ROW})",
    "epf_etf_ledger": OWN_ROW,
    "epf_opening_balances": OWN_ROW,
    "etf_opening_balances": OWN_ROW,
}


def upgrade() -> None:
    # A role belongs to the whole server, so it can exist already. ALTER also repairs an old one.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'xhr_app') THEN
                CREATE ROLE xhr_app;
            END IF;
        END
        $$
        """
    )
    op.execute("ALTER ROLE xhr_app NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOREPLICATION")
    for grant in GRANTS:
        op.execute(f"GRANT {grant} TO xhr_app")
    for table, rule in POLICIES.items():
        op.execute(f"GRANT SELECT ON {table} TO xhr_app")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY own_rows ON {table} FOR SELECT TO xhr_app USING ({rule})")


def downgrade() -> None:
    """Removes the second lock. The role stays, because another database may use it."""
    for table in POLICIES:
        op.execute(f"DROP POLICY own_rows ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.execute("DROP OWNED BY xhr_app")  # it owns nothing: this removes only its permissions
