"""inspection media (photos and videos)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-20

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'media',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('inspection_id', sa.Integer(), nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=True),
        sa.Column('kind', sa.Enum('photo', 'video', name='media_kind'), nullable=False),
        sa.Column('status', sa.Enum('uploading', 'ready', name='media_status'), nullable=False),
        sa.Column('storage_key', sa.String(length=255), nullable=True),
        sa.Column('thumb_key', sa.String(length=255), nullable=True),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column('size_bytes', sa.BigInteger(), nullable=False),
        sa.Column('width', sa.Integer(), nullable=True),
        sa.Column('height', sa.Integer(), nullable=True),
        sa.Column('duration_s', sa.Float(), nullable=True),
        sa.Column('original_name', sa.String(length=255), nullable=True),
        sa.Column('uploaded_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['inspection_id'], ['inspections.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['room_id'], ['rooms.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('media', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_media_inspection_id'), ['inspection_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_media_room_id'), ['room_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('media', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_media_room_id'))
        batch_op.drop_index(batch_op.f('ix_media_inspection_id'))
    op.drop_table('media')
    for enum_name in ('media_kind', 'media_status'):
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)
