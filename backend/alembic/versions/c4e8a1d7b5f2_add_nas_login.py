"""NAS 로그인: users.auth_source / deleted_at, login_throttles

Revision ID: c4e8a1d7b5f2
Revises: a9d4c2e8f1b3
Create Date: 2026-12-30 16:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c4e8a1d7b5f2'
down_revision: Union[str, None] = 'a9d4c2e8f1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('auth_source', sa.String(length=20), nullable=False, server_default='LOCAL'))
    op.add_column('users', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        'login_throttles',
        sa.Column('account', sa.String(length=255), nullable=False),
        sa.Column('failures', sa.Integer(), nullable=False),
        sa.Column('last_failed_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('account'),
    )


def downgrade() -> None:
    op.drop_table('login_throttles')
    op.drop_column('users', 'deleted_at')
    op.drop_column('users', 'auth_source')
