"""analysis: jobs, findings, cache, frames and room allocation on media

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-20

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_ENUMS = ('job_status', 'severity', 'finding_source', 'finding_status', 'room_source')


def upgrade() -> None:
    if op.get_bind().dialect.name == 'postgresql':
        op.execute("ALTER TYPE media_kind ADD VALUE IF NOT EXISTS 'frame'")
        # add_column doesn't create enum types on Postgres (create_table does), so make this one first.
        sa.Enum('ai', 'human', name='room_source').create(op.get_bind(), checkfirst=True)

    with op.batch_alter_table('media', schema=None) as batch_op:
        batch_op.add_column(sa.Column('room_source', sa.Enum('ai', 'human', name='room_source'), nullable=True))
        batch_op.add_column(sa.Column('room_confidence', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('parent_video_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('timestamp_s', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('content_hash', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('analysed_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index(batch_op.f('ix_media_parent_video_id'), ['parent_video_id'], unique=False)
        batch_op.create_foreign_key('fk_media_parent_video_id', 'media', ['parent_video_id'], ['id'], ondelete='CASCADE')
    # Rooms the manager chose at upload time count as human allocations.
    op.execute("UPDATE media SET room_source = 'human', room_confidence = 1.0 WHERE room_id IS NOT NULL")

    op.create_table(
        'analysis_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('inspection_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.Enum('queued', 'processing', 'ready', 'failed', name='job_status'), nullable=False),
        sa.Column('step', sa.String(length=80), nullable=True),
        sa.Column('progress', sa.Integer(), nullable=False),
        sa.Column('provider', sa.String(length=40), nullable=False),
        sa.Column('error', sa.String(length=500), nullable=True),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('summary', sa.String(length=300), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['inspection_id'], ['inspections.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_analysis_jobs_inspection_id', 'analysis_jobs', ['inspection_id'])

    op.create_table(
        'findings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('inspection_id', sa.Integer(), nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=True),
        sa.Column('item', sa.String(length=120), nullable=False),
        sa.Column('condition', sa.String(length=500), nullable=False),
        sa.Column('severity', sa.Enum('low', 'medium', 'high', 'urgent', name='severity'), nullable=False),
        sa.Column('recommended_action', sa.String(length=500), nullable=False),
        sa.Column('source', sa.Enum('ai', 'manual', name='finding_source'), nullable=False),
        sa.Column(
            'status',
            sa.Enum('open', 'quote_requested', 'quote_accepted', 'resolved', name='finding_status'),
            nullable=False,
        ),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('evidence_media_id', sa.Integer(), nullable=True),
        sa.Column('evidence_timestamp_s', sa.Float(), nullable=True),
        sa.Column('edited_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['inspection_id'], ['inspections.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['room_id'], ['rooms.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['evidence_media_id'], ['media.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['edited_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_findings_inspection_id', 'findings', ['inspection_id'])
    op.create_index('ix_findings_room_id', 'findings', ['room_id'])

    op.create_table(
        'analysis_cache',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=64), nullable=False),
        sa.Column('provider', sa.String(length=40), nullable=False),
        sa.Column('result_json', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('key'),
    )


def downgrade() -> None:
    op.drop_table('analysis_cache')
    op.drop_index('ix_findings_room_id', table_name='findings')
    op.drop_index('ix_findings_inspection_id', table_name='findings')
    op.drop_table('findings')
    op.drop_index('ix_analysis_jobs_inspection_id', table_name='analysis_jobs')
    op.drop_table('analysis_jobs')
    op.execute("DELETE FROM media WHERE kind = 'frame'")
    with op.batch_alter_table('media', schema=None) as batch_op:
        batch_op.drop_constraint('fk_media_parent_video_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_media_parent_video_id'))
        batch_op.drop_column('analysed_at')
        batch_op.drop_column('content_hash')
        batch_op.drop_column('timestamp_s')
        batch_op.drop_column('parent_video_id')
        batch_op.drop_column('room_confidence')
        batch_op.drop_column('room_source')
    for enum_name in NEW_ENUMS:
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)
    # Postgres can't remove a value from an enum type; 'frame' stays in media_kind (unused).
