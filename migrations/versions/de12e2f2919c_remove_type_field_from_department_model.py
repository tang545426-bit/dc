"""Remove type field from Department model

Revision ID: de12e2f2919c
Revises: 6189a53d9513
Create Date: 2025-12-27 18:56:24.631253

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'de12e2f2919c'
down_revision = '6189a53d9513'
branch_labels = None
depends_on = None


def upgrade():
    # 删除Department表中的type字段
    op.drop_column('department', 'type')


def downgrade():
    # 添加type字段，默认值为'department'
    op.add_column('department', sa.Column('type', sa.String(length=20), nullable=False, server_default='department'))
