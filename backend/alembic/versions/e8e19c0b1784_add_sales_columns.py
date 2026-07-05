"""add_sales_columns

Revision ID: e8e19c0b1784
Revises: 0152233f11b7
Create Date: 2026-06-18 15:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e8e19c0b1784'
down_revision: Union[str, Sequence[str], None] = '0152233f11b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('sales', sa.Column('quantity', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('sales', sa.Column('profit', sa.Float(), nullable=False, server_default='0'))
    op.add_column('sales', sa.Column('payment_method', sa.String(length=50), nullable=False, server_default='Credit Card'))
    op.add_column('sales', sa.Column('customer_type', sa.String(length=50), nullable=False, server_default='New'))
    op.add_column('sales', sa.Column('sales_channel', sa.String(length=50), nullable=False, server_default='Online'))
    op.add_column('sales', sa.Column('status', sa.String(length=50), nullable=False, server_default='Completed'))


def downgrade() -> None:
    op.drop_column('sales', 'status')
    op.drop_column('sales', 'sales_channel')
    op.drop_column('sales', 'customer_type')
    op.drop_column('sales', 'payment_method')
    op.drop_column('sales', 'profit')
    op.drop_column('sales', 'quantity')
