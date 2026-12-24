"""people: a manager's own landlords and tradespeople, and one-time sign-in links (M6b)

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-24

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column('created_by', sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column('activated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True)
        )
        batch_op.create_foreign_key('fk_users_created_by', 'users', ['created_by'], ['id'], ondelete='SET NULL')
    # Everyone who exists today can already sign in.
    op.execute('UPDATE users SET activated_at = created_at')

    op.create_table(
        'manager_people',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('manager_id', sa.Integer(), nullable=False),
        sa.Column('person_id', sa.Integer(), nullable=False),
        sa.Column('note', sa.String(length=300), nullable=True),
        sa.Column('paused_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['manager_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['person_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('manager_id', 'person_id', name='uq_manager_people'),
    )
    op.create_index('ix_manager_people_manager_id', 'manager_people', ['manager_id'])
    op.create_index('ix_manager_people_person_id', 'manager_people', ['person_id'])

    op.create_table(
        'invites',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('token_hash'),
    )
    op.create_index('ix_invites_user_id', 'invites', ['user_id'])

    # Until now every manager could pick every landlord and tradesperson: keep that as their starting list.
    op.execute(
        "INSERT INTO manager_people (manager_id, person_id) "
        "SELECT m.id, p.id FROM users m, users p "
        "WHERE m.role = 'manager' AND p.role IN ('landlord', 'trade')"
    )


def downgrade() -> None:
    op.drop_index('ix_invites_user_id', table_name='invites')
    op.drop_table('invites')
    op.drop_index('ix_manager_people_person_id', table_name='manager_people')
    op.drop_index('ix_manager_people_manager_id', table_name='manager_people')
    op.drop_table('manager_people')
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_constraint('fk_users_created_by', type_='foreignkey')
        batch_op.drop_column('activated_at')
        batch_op.drop_column('created_by')
