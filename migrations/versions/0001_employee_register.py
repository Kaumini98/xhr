"""Create companies, sections, employees and users (T1.2)."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# Copied from app/core/models.py on purpose: an old migration must never change.
PHONE_RULE = r"phone_number ~ '^\+94[0-9]{9}$'"


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_companies"),
        sa.UniqueConstraint("name", name="uq_companies_name"),
    )
    op.create_table(
        "sections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_sections"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_sections_company_id"),
        sa.UniqueConstraint("company_id", "name", name="uq_sections_company_id_name"),
    )
    op.create_table(
        "employees",
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("section_id", sa.Integer(), nullable=False),
        sa.Column("phone_number", sa.String(12), nullable=True),
        sa.PrimaryKeyConstraint("employee_id", name="pk_employees"),
        sa.ForeignKeyConstraint(["section_id"], ["sections.id"], name="fk_employees_section_id"),
        sa.CheckConstraint(PHONE_RULE, name=op.f("ck_employees_phone_format")),
    )
    op.create_index("ix_employees_section_id", "employees", ["section_id"])
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("employee_id", sa.String(20), nullable=False),
        sa.Column("phone_number", sa.String(12), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.employee_id"], name="fk_users_employee_id"
        ),
        sa.UniqueConstraint("employee_id", name="uq_users_employee_id"),
        sa.UniqueConstraint("phone_number", name="uq_users_phone_number"),
        sa.CheckConstraint(PHONE_RULE, name=op.f("ck_users_phone_format")),
    )


def downgrade() -> None:
    op.drop_table("users")
    op.drop_table("employees")
    op.drop_table("sections")
    op.drop_table("companies")
