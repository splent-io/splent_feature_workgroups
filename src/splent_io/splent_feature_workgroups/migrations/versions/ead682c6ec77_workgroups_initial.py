"""workgroups initial

Revision ID: ead682c6ec77
Revises:
Create Date: 2026-11-24 22:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ead682c6ec77"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "workgroup",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_table(
        "workgroup_member",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("workgroup_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=12), nullable=False),
        sa.Column("added_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["workgroup_id"], ["workgroup.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workgroup_id", "user_id", name="uq_workgroup_member"),
    )
    op.create_index(
        op.f("ix_workgroup_member_workgroup_id"),
        "workgroup_member",
        ["workgroup_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_workgroup_member_user_id"),
        "workgroup_member",
        ["user_id"],
        unique=False,
    )


def downgrade():
    op.drop_index(op.f("ix_workgroup_member_user_id"), table_name="workgroup_member")
    op.drop_index(
        op.f("ix_workgroup_member_workgroup_id"), table_name="workgroup_member"
    )
    op.drop_table("workgroup_member")
    op.drop_table("workgroup")
