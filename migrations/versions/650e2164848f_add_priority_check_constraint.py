"""add priority check constraint

Revision ID: 650e2164848f
Revises: 4c8adba6e07e
Create Date: 2026-12-25 08:44:11.166464

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '650e2164848f'
down_revision: Union[str, Sequence[str], None] = '4c8adba6e07e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        constraint_name="ck_tasks_priority_range",
        table_name="tasks",
        condition="priority >= 0 AND priority <= 10",
    )


def downgrade() -> None:
    op.drop_constraint(
        constraint_name="ck_tasks_priority_range",
        table_name="tasks",
        type_="check",
    )
