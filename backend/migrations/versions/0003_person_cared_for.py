"""person cared for"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "homes",
        sa.Column(
            "parent_gender",
            sa.Enum(
                "female",
                "male",
                name="parent_gender",
                native_enum=False,
                create_constraint=False,
                length=32,
            ),
            nullable=True,
        ),
    )
    op.add_column("homes", sa.Column("parent_phone", sa.String(length=16), nullable=True))
    op.create_check_constraint(
        op.f("ck_homes_parent_gender"), "homes", "parent_gender IN ('female', 'male')"
    )
    op.create_check_constraint(
        op.f("ck_homes_parent_phone_format"), "homes", r"parent_phone ~ '^\+[1-9][0-9]{7,14}$'"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_homes_parent_phone_format"), "homes", type_="check")
    op.drop_constraint(op.f("ck_homes_parent_gender"), "homes", type_="check")
    op.drop_column("homes", "parent_phone")
    op.drop_column("homes", "parent_gender")
