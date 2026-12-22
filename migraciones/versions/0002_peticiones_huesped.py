"""límite de peticiones del huésped en la base de datos

Revision ID: 0002
Revises: 0001
"""

from alembic import op
import sqlalchemy as sa


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('peticiones_huesped',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('accion', sa.String(length=30), nullable=False),
    sa.Column('habitacion_id', sa.Integer(), nullable=False),
    sa.Column('creado_en', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['habitacion_id'], ['habitaciones.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_peticiones_huesped_creado_en'), 'peticiones_huesped', ['creado_en'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_peticiones_huesped_creado_en'), table_name='peticiones_huesped')
    op.drop_table('peticiones_huesped')
