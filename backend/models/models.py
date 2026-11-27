from sqlalchemy import Column, Integer, String, Date, Time, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.db import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id            = Column(Integer, primary_key=True, index=True)
    nombre        = Column(String(100), nullable=False)
    correo        = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    num_cuenta    = Column(String(20), unique=True, nullable=False)
    rol           = Column(String(20), nullable=False, default="estudiante")
    # rol: estudiante | docente | administrativo | admin
    creado_en     = Column(DateTime(timezone=True), server_default=func.now())

    reservas = relationship("Reserva", back_populates="usuario")
    resenas  = relationship("Resena",  back_populates="usuario")


class Espacio(Base):
    __tablename__ = "espacios"

    id          = Column(Integer, primary_key=True, index=True)
    nombre      = Column(String(100), nullable=False)
    tipo        = Column(String(30), nullable=False)
    # tipo: salon | sala | auditorio | laboratorio
    edificio    = Column(String(50), nullable=False)
    capacidad   = Column(Integer, nullable=False)
    estado      = Column(String(20), nullable=False, default="disponible")
    # estado: disponible | ocupado | mantenimiento
    amenidades  = Column(Text, nullable=True)   # JSON string: ["proyector","ac","wifi"]
    descripcion = Column(Text, nullable=True)
    encargado   = Column(String(100), nullable=True)
    area_m2     = Column(Integer, nullable=True)
    creado_en   = Column(DateTime(timezone=True), server_default=func.now())

    reservas           = relationship("Reserva",          back_populates="espacio", cascade="all, delete-orphan")
    horarios_bloqueados = relationship("HorarioBloqueado", back_populates="espacio", cascade="all, delete-orphan")
    resenas            = relationship("Resena",            back_populates="espacio", cascade="all, delete-orphan")


class Reserva(Base):
    __tablename__ = "reservas"

    id             = Column(Integer, primary_key=True, index=True)
    folio          = Column(String(20), unique=True, index=True, nullable=False)
    usuario_id     = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    espacio_id     = Column(Integer, ForeignKey("espacios.id"), nullable=False)
    fecha          = Column(Date, nullable=False)
    hora_inicio    = Column(Time, nullable=False)
    hora_fin       = Column(Time, nullable=False)
    motivo         = Column(String(100), nullable=False)
    num_asistentes = Column(Integer, nullable=False)
    estado         = Column(String(20), nullable=False, default="pendiente")
    # estado: pendiente | confirmada | cancelada | completada
    descripcion    = Column(Text, nullable=True)
    recursos_extra = Column(Text, nullable=True)  # JSON string: ["audio","microfono"]
    creado_en      = Column(DateTime(timezone=True), server_default=func.now())

    usuario = relationship("Usuario", back_populates="reservas")
    espacio = relationship("Espacio", back_populates="reservas")
    resena  = relationship("Resena",  back_populates="reserva", uselist=False, cascade="all, delete-orphan")


class HorarioBloqueado(Base):
    __tablename__ = "horarios_bloqueados"

    id          = Column(Integer, primary_key=True, index=True)
    espacio_id  = Column(Integer, ForeignKey("espacios.id"), nullable=False)
    fecha       = Column(Date, nullable=False)
    hora_inicio = Column(Time, nullable=False)
    hora_fin    = Column(Time, nullable=False)
    motivo      = Column(String(100), nullable=True)

    espacio = relationship("Espacio", back_populates="horarios_bloqueados")


class Resena(Base):
    __tablename__ = "resenas"

    id           = Column(Integer, primary_key=True, index=True)
    usuario_id   = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    espacio_id   = Column(Integer, ForeignKey("espacios.id"), nullable=False)
    reserva_id   = Column(Integer, ForeignKey("reservas.id"), nullable=False)
    calificacion = Column(Integer, nullable=False)   # 1-5
    comentario   = Column(Text, nullable=True)
    creado_en    = Column(DateTime(timezone=True), server_default=func.now())

    usuario = relationship("Usuario", back_populates="resenas")
    espacio = relationship("Espacio", back_populates="resenas")
    reserva = relationship("Reserva", back_populates="resena")
