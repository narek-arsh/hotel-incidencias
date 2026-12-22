"""esquema inicial

Revision ID: 0001
Revises: -
"""

from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('habitaciones',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('numero', sa.String(length=20), nullable=False),
    sa.Column('token', sa.String(length=16), nullable=True),
    sa.Column('activa', sa.Boolean(), nullable=True),
    sa.Column('orden', sa.Integer(), nullable=True),
    sa.Column('creado_en', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_habitaciones_id'), 'habitaciones', ['id'], unique=False)
    op.create_index(op.f('ix_habitaciones_numero'), 'habitaciones', ['numero'], unique=True)
    op.create_index(op.f('ix_habitaciones_token'), 'habitaciones', ['token'], unique=True)
    op.create_table('usuarios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=100), nullable=False),
    sa.Column('username', sa.String(length=50), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('rol', sa.Enum('limpiadora', 'mantenimiento', 'gobernanta', 'admin', name='rolenum'), nullable=False),
    sa.Column('planta', sa.String(length=50), nullable=True),
    sa.Column('activo', sa.Boolean(), nullable=True),
    sa.Column('creado_en', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_usuarios_id'), 'usuarios', ['id'], unique=False)
    op.create_index(op.f('ix_usuarios_username'), 'usuarios', ['username'], unique=True)
    op.create_table('device_tokens',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.Column('token', sa.String(length=500), nullable=False),
    sa.Column('creado_en', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('token')
    )
    op.create_index(op.f('ix_device_tokens_id'), 'device_tokens', ['id'], unique=False)
    op.create_table('incidencias',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('codigo', sa.String(length=20), nullable=True),
    sa.Column('habitacion', sa.String(length=20), nullable=False),
    sa.Column('tipo', sa.Enum('bombilla', 'puerta', 'fontaneria', 'calefaccion', 'mueble', 'otro', name='tipoenum'), nullable=True),
    sa.Column('descripcion', sa.Text(), nullable=True),
    sa.Column('prioridad', sa.Enum('urgente', 'normal', 'baja', name='prioridadenum'), nullable=True),
    sa.Column('estado', sa.Enum('recibido', 'asignado', 'en_curso', 'esperando_material', 'resuelto', name='estadoenum'), nullable=True),
    sa.Column('origen', sa.Enum('staff', 'huesped', name='origenenum'), nullable=True),
    sa.Column('tipo_solicitud', sa.Enum('mantenimiento', 'limpieza', name='tiposolicitudenum'), nullable=True),
    sa.Column('tipo_limpieza', sa.Enum('toallas', 'sabanas', 'amenities', 'limpieza_general', 'otro', name='tipolimpiezaenum'), nullable=True),
    sa.Column('nombre_huesped', sa.String(length=100), nullable=True),
    sa.Column('idioma', sa.String(length=5), nullable=True),
    sa.Column('dispositivo_id', sa.String(length=64), nullable=True),
    sa.Column('nota_cliente', sa.Text(), nullable=True),
    sa.Column('notas', sa.Text(), nullable=True),
    sa.Column('notas_mantenimiento', sa.Text(), nullable=True),
    sa.Column('notas_mantenimiento_autor_rol', sa.String(length=20), nullable=True),
    sa.Column('reporter_id', sa.Integer(), nullable=True),
    sa.Column('asignado_id', sa.Integer(), nullable=True),
    sa.Column('creado_en', sa.DateTime(), nullable=True),
    sa.Column('actualizado_en', sa.DateTime(), nullable=True),
    sa.Column('resuelto_en', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['asignado_id'], ['usuarios.id'], ),
    sa.ForeignKeyConstraint(['reporter_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_incidencias_codigo'), 'incidencias', ['codigo'], unique=True)
    op.create_index(op.f('ix_incidencias_dispositivo_id'), 'incidencias', ['dispositivo_id'], unique=False)
    op.create_index(op.f('ix_incidencias_id'), 'incidencias', ['id'], unique=False)
    op.create_table('cambios_estado',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incidencia_id', sa.Integer(), nullable=True),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.Column('estado_anterior', sa.Enum('recibido', 'asignado', 'en_curso', 'esperando_material', 'resuelto', name='estadoenum'), nullable=True),
    sa.Column('estado_nuevo', sa.Enum('recibido', 'asignado', 'en_curso', 'esperando_material', 'resuelto', name='estadoenum'), nullable=False),
    sa.Column('nota', sa.Text(), nullable=True),
    sa.Column('fecha', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['incidencia_id'], ['incidencias.id'], ),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_cambios_estado_id'), 'cambios_estado', ['id'], unique=False)
    op.create_table('comentarios_internos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incidencia_id', sa.Integer(), nullable=True),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.Column('texto', sa.Text(), nullable=False),
    sa.Column('creado_en', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['incidencia_id'], ['incidencias.id'], ),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_comentarios_internos_id'), 'comentarios_internos', ['id'], unique=False)
    op.create_table('fotos_incidencia',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incidencia_id', sa.Integer(), nullable=True),
    sa.Column('url', sa.String(length=500), nullable=False),
    sa.Column('subida_por_id', sa.Integer(), nullable=True),
    sa.Column('creada_en', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['incidencia_id'], ['incidencias.id'], ),
    sa.ForeignKeyConstraint(['subida_por_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fotos_incidencia_id'), 'fotos_incidencia', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_fotos_incidencia_id'), table_name='fotos_incidencia')
    op.drop_table('fotos_incidencia')
    op.drop_index(op.f('ix_comentarios_internos_id'), table_name='comentarios_internos')
    op.drop_table('comentarios_internos')
    op.drop_index(op.f('ix_cambios_estado_id'), table_name='cambios_estado')
    op.drop_table('cambios_estado')
    op.drop_index(op.f('ix_incidencias_id'), table_name='incidencias')
    op.drop_index(op.f('ix_incidencias_dispositivo_id'), table_name='incidencias')
    op.drop_index(op.f('ix_incidencias_codigo'), table_name='incidencias')
    op.drop_table('incidencias')
    op.drop_index(op.f('ix_device_tokens_id'), table_name='device_tokens')
    op.drop_table('device_tokens')
    op.drop_index(op.f('ix_usuarios_username'), table_name='usuarios')
    op.drop_index(op.f('ix_usuarios_id'), table_name='usuarios')
    op.drop_table('usuarios')
    op.drop_index(op.f('ix_habitaciones_token'), table_name='habitaciones')
    op.drop_index(op.f('ix_habitaciones_numero'), table_name='habitaciones')
    op.drop_index(op.f('ix_habitaciones_id'), table_name='habitaciones')
    op.drop_table('habitaciones')
    # En PostgreSQL los tipos enumerados no se borran con las tablas
    for tipo in ('rolenum', 'tipoenum', 'prioridadenum', 'estadoenum',
                 'origenenum', 'tiposolicitudenum', 'tipolimpiezaenum'):
        sa.Enum(name=tipo).drop(op.get_bind(), checkfirst=True)
