"""cto: the company admin role and account suspension (D-025)

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-24

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Postgres keeps roles in the user_role enum type; SQLite stores plain text, so nothing to do there.
    if op.get_bind().dialect.name == 'postgresql':
        op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'cto'")
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column('suspended_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column('suspended_at')
    # Postgres can't drop one value from an enum; remove the accounts that use it instead.
    op.execute("DELETE FROM users WHERE role = 'cto'")
