from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SAEnum, Boolean, Text
from sqlalchemy.orm import backref, relationship
import enum
from app.database import Base
from app.fechas import ahora_utc


class RolEnum(str, enum.Enum):
    limpiadora = "limpiadora"
    mantenimiento = "mantenimiento"
    gobernanta = "gobernanta"
    admin = "admin"


class EstadoEnum(str, enum.Enum):
    recibido = "recibido"
    asignado = "asignado"
    en_curso = "en_curso"
    esperando_material = "esperando_material"
    resuelto = "resuelto"


class PrioridadEnum(str, enum.Enum):
    urgente = "urgente"
    normal = "normal"
    baja = "baja"


class TipoEnum(str, enum.Enum):
    bombilla = "bombilla"
    puerta = "puerta"
    fontaneria = "fontaneria"
    calefaccion = "calefaccion"
    mueble = "mueble"
    otro = "otro"


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(SAEnum(RolEnum), nullable=False)
    planta = Column(String(50), nullable=True)
    activo = Column(Boolean, default=True)
    creado_en = Column(DateTime, default=ahora_utc)

    incidencias = relationship("Incidencia", back_populates="reporter", foreign_keys="Incidencia.reporter_id")
    cambios_estado = relationship("CambioEstado", back_populates="usuario")


class OrigenEnum(str, enum.Enum):
    staff = "staff"
    huesped = "huesped"


class TipoSolicitudEnum(str, enum.Enum):
    mantenimiento = "mantenimiento"
    limpieza = "limpieza"


class TipoLimpiezaEnum(str, enum.Enum):
    toallas = "toallas"
    sabanas = "sabanas"
    amenities = "amenities"
    limpieza_general = "limpieza_general"
    otro = "otro"


class Habitacion(Base):
    __tablename__ = "habitaciones"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(20), unique=True, index=True, nullable=False)
    token = Column(String(16), unique=True, index=True, nullable=True)  # token para QR del huésped
    activa = Column(Boolean, default=True)
    orden = Column(Integer, default=0)
    creado_en = Column(DateTime, default=ahora_utc)


class Incidencia(Base):
    __tablename__ = "incidencias"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(20), unique=True, index=True)  # INC-2026-001
    habitacion = Column(String(20), nullable=False)
    tipo = Column(SAEnum(TipoEnum), nullable=True)        # nullable para solicitudes de limpieza
    descripcion = Column(Text, nullable=True)
    prioridad = Column(SAEnum(PrioridadEnum), default=PrioridadEnum.normal)
    estado = Column(SAEnum(EstadoEnum), default=EstadoEnum.recibido)

    origen = Column(SAEnum(OrigenEnum), default=OrigenEnum.staff)
    tipo_solicitud = Column(SAEnum(TipoSolicitudEnum), nullable=True)  # solo huéspedes
    tipo_limpieza = Column(SAEnum(TipoLimpiezaEnum), nullable=True)    # solo si tipo_solicitud == limpieza
    nombre_huesped = Column(String(100), nullable=True)
    idioma = Column(String(5), nullable=True)  # idioma en el que escribió el huésped (es/en)
    dispositivo_id = Column(String(64), nullable=True, index=True)  # ID local del navegador del huésped
    nota_cliente = Column(Text, nullable=True)  # nota visible para el huésped (distinta del chat interno)

    notas = Column(Text, nullable=True)
    notas_mantenimiento = Column(Text, nullable=True)
    notas_mantenimiento_autor_rol = Column(String(20), nullable=True)

    reporter_id = Column(Integer, ForeignKey("usuarios.id"))
    asignado_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)

    creado_en = Column(DateTime, default=ahora_utc)
    actualizado_en = Column(DateTime, default=ahora_utc, onupdate=ahora_utc)
    resuelto_en = Column(DateTime, nullable=True)

    reporter = relationship("Usuario", back_populates="incidencias", foreign_keys=[reporter_id])
    asignado = relationship("Usuario", foreign_keys=[asignado_id])
    cambios = relationship("CambioEstado", back_populates="incidencia", order_by="CambioEstado.fecha",
                           cascade="all, delete-orphan")


class CambioEstado(Base):
    __tablename__ = "cambios_estado"

    id = Column(Integer, primary_key=True, index=True)
    incidencia_id = Column(Integer, ForeignKey("incidencias.id"))
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    estado_anterior = Column(SAEnum(EstadoEnum), nullable=True)
    estado_nuevo = Column(SAEnum(EstadoEnum), nullable=False)
    nota = Column(Text, nullable=True)
    fecha = Column(DateTime, default=ahora_utc)

    incidencia = relationship("Incidencia", back_populates="cambios")
    usuario = relationship("Usuario", back_populates="cambios_estado")


class FotoIncidencia(Base):
    __tablename__ = "fotos_incidencia"

    id = Column(Integer, primary_key=True, index=True)
    incidencia_id = Column(Integer, ForeignKey("incidencias.id"))
    url = Column(String(500), nullable=False)
    subida_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    creada_en = Column(DateTime, default=ahora_utc)

    incidencia = relationship("Incidencia", backref=backref("fotos", cascade="all, delete-orphan"))
    subida_por = relationship("Usuario", foreign_keys=[subida_por_id])


class ComentarioInterno(Base):
    """Hilo de comentarios privado entre mantenimiento y admin, no visible para quien reporta."""
    __tablename__ = "comentarios_internos"

    id = Column(Integer, primary_key=True, index=True)
    incidencia_id = Column(Integer, ForeignKey("incidencias.id"))
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    texto = Column(Text, nullable=False)
    creado_en = Column(DateTime, default=ahora_utc)

    incidencia = relationship(
        "Incidencia", backref=backref("comentarios_internos", cascade="all, delete-orphan")
    )
    usuario = relationship("Usuario", foreign_keys=[usuario_id])


class DeviceToken(Base):
    """Token FCM de un dispositivo/navegador para enviarle notificaciones push."""
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    token = Column(String(500), unique=True, nullable=False)
    creado_en = Column(DateTime, default=ahora_utc)

    usuario = relationship("Usuario", foreign_keys=[usuario_id])


class PeticionHuesped(Base):
    """Peticiones recientes de cada habitación, para limitar el abuso (ver app/limite.py)."""
    __tablename__ = "peticiones_huesped"

    id = Column(Integer, primary_key=True)
    accion = Column(String(30), nullable=False)
    habitacion_id = Column(Integer, ForeignKey("habitaciones.id"), nullable=False)
    creado_en = Column(DateTime, nullable=False, index=True)


class IntentoAcceso(Base):
    """Intentos de contraseña fallidos recientes (ver app/acceso.py)."""
    __tablename__ = "intentos_acceso"

    id = Column(Integer, primary_key=True)
    clave = Column(String(64), nullable=False, index=True)
    creado_en = Column(DateTime, nullable=False, index=True)
