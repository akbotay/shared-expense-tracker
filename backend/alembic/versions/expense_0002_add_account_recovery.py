from alembic import op
import sqlalchemy as sa


revision = 'expense_0002'
down_revision = 'expense_0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('recovery_code_hash', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('token_version', sa.Integer(), server_default='0', nullable=False))


def downgrade() -> None:
    op.drop_column('users', 'token_version')
    op.drop_column('users', 'recovery_code_hash')
