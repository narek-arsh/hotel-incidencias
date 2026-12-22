"""intentos fallidos de contraseña

Revision ID: 0003
Revises: 0002
"""

from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('intentos_acceso',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('clave', sa.String(length=64), nullable=False),
    sa.Column('creado_en', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_intentos_acceso_clave'), 'intentos_acceso', ['clave'], unique=False)
    op.create_index(op.f('ix_intentos_acceso_creado_en'), 'intentos_acceso', ['creado_en'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_intentos_acceso_creado_en'), table_name='intentos_acceso')
    op.drop_index(op.f('ix_intentos_acceso_clave'), table_name='intentos_acceso')
    op.drop_table('intentos_acceso')
