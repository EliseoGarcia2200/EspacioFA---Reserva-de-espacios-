from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import date, time, datetime
from enum import Enum


# ─── Validaciones de seguridad ────────────────────────────────────────────────

def _sin_html(v):
    """Rechaza < y > en textos libres (evita que se guarde código HTML/JS)."""
    if v is not None and ("<" in v or ">" in v):
        raise ValueError("No se permiten los caracteres < y >")
    return v

def _password_valida(v: str) -> str:
    if len(v) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    if len(v.encode("utf-8")) > 72:
        raise ValueError("La contraseña es demasiado larga (máximo 72 bytes)")
    return v


# ─── Enums ────────────────────────────────────────────────────────────────────

class RolEnum(str, Enum):
    estudiante     = "estudiante"
    docente        = "docente"
    administrativo = "administrativo"
    admin          = "admin"

class RolRegistroEnum(str, Enum):
    """Roles que una persona puede elegir al registrarse. 'admin' NO está incluido."""
    estudiante     = "estudiante"
    docente        = "docente"
    administrativo = "administrativo"

class TipoEspacioEnum(str, Enum):
    salon      = "salon"
    sala       = "sala"
    auditorio  = "auditorio"
    laboratorio = "laboratorio"

class EstadoEspacioEnum(str, Enum):
    disponible   = "disponible"
    ocupado      = "ocupado"
    mantenimiento = "mantenimiento"

class EstadoReservaEnum(str, Enum):
    pendiente   = "pendiente"
    confirmada  = "confirmada"
    cancelada   = "cancelada"
    completada  = "completada"


# ─── Usuarios ─────────────────────────────────────────────────────────────────

class UsuarioCreate(BaseModel):
    nombre:     str = Field(min_length=2, max_length=100)
    correo:     EmailStr
    password:   str
    num_cuenta: str = Field(min_length=1, max_length=20)
    rol:        RolRegistroEnum = RolRegistroEnum.estudiante

    @field_validator("correo")
    @classmethod
    def correo_en_minusculas(cls, v):
        return v.lower()

    @field_validator("password")
    @classmethod
    def validar_password(cls, v):
        return _password_valida(v)

    @field_validator("nombre", "num_cuenta")
    @classmethod
    def validar_texto(cls, v):
        return _sin_html(v)

class UsuarioOut(BaseModel):
    id:         int
    nombre:     str
    correo:     str
    num_cuenta: str
    rol:        str
    creado_en:  datetime

    model_config = {"from_attributes": True}

class LoginRequest(BaseModel):
    correo:   EmailStr
    password: str = Field(max_length=200)

    @field_validator("correo")
    @classmethod
    def correo_en_minusculas(cls, v):
        return v.lower()

class Token(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    usuario:      UsuarioOut


# ─── Espacios ─────────────────────────────────────────────────────────────────

class EspacioCreate(BaseModel):
    nombre:      str = Field(min_length=1, max_length=100)
    tipo:        TipoEspacioEnum
    edificio:    str = Field(min_length=1, max_length=50)
    capacidad:   int = Field(ge=1, le=5000)
    estado:      EstadoEspacioEnum = EstadoEspacioEnum.disponible
    amenidades:  Optional[List[str]] = []
    descripcion: Optional[str] = None
    encargado:   Optional[str] = None
    area_m2:     Optional[int] = Field(default=None, ge=1)

    @field_validator("nombre", "edificio", "descripcion", "encargado")
    @classmethod
    def validar_texto(cls, v):
        return _sin_html(v)

class EspacioUpdate(BaseModel):
    nombre:      Optional[str] = None
    tipo:        Optional[TipoEspacioEnum] = None
    edificio:    Optional[str] = None
    capacidad:   Optional[int] = Field(default=None, ge=1, le=5000)
    estado:      Optional[EstadoEspacioEnum] = None
    amenidades:  Optional[List[str]] = None
    descripcion: Optional[str] = None
    encargado:   Optional[str] = None
    area_m2:     Optional[int] = None

    @field_validator("nombre", "edificio", "descripcion", "encargado")
    @classmethod
    def validar_texto(cls, v):
        return _sin_html(v)


class EspacioOut(BaseModel):
    id:          int
    nombre:      str
    tipo:        str
    edificio:    str
    capacidad:   int
    estado:      str
    amenidades:  Optional[str]
    descripcion: Optional[str]
    encargado:   Optional[str]
    area_m2:     Optional[int]
    creado_en:   datetime

    model_config = {"from_attributes": True}


# ─── Reservas ─────────────────────────────────────────────────────────────────

class ReservaCreate(BaseModel):
    espacio_id:     int
    fecha:          date
    hora_inicio:    time
    hora_fin:       time
    motivo:         str = Field(min_length=1, max_length=100)
    num_asistentes: int = Field(ge=1, le=5000)
    descripcion:    Optional[str] = Field(default=None, max_length=1000)
    recursos_extra: Optional[List[str]] = []

    @field_validator("motivo", "descripcion")
    @classmethod
    def validar_texto(cls, v):
        return _sin_html(v)

    @field_validator("recursos_extra")
    @classmethod
    def validar_recursos(cls, v):
        v = v or []
        if len(v) > 20:
            raise ValueError("Demasiados recursos seleccionados")
        for item in v:
            if len(item) > 50:
                raise ValueError("Nombre de recurso demasiado largo")
            _sin_html(item)
        return v

    @field_validator("hora_fin")
    @classmethod
    def validar_horario(cls, hora_fin, info):
        hora_inicio = info.data.get("hora_inicio")
        if hora_inicio and hora_fin <= hora_inicio:
            raise ValueError("La hora de fin debe ser posterior a la de inicio")
        return hora_fin

class ReservaUpdate(BaseModel):
    estado: EstadoReservaEnum

class ReservaOut(BaseModel):
    id:             int
    folio:          str
    usuario_id:     int
    espacio_id:     int
    fecha:          date
    hora_inicio:    time
    hora_fin:       time
    motivo:         str
    num_asistentes: int
    estado:         str
    descripcion:    Optional[str]
    recursos_extra: Optional[str]
    creado_en:      datetime

    model_config = {"from_attributes": True}

class ReservaDetalle(ReservaOut):
    usuario: UsuarioOut
    espacio: EspacioOut

    model_config = {"from_attributes": True}


# ─── Disponibilidad ───────────────────────────────────────────────────────────

class SlotDisponibilidad(BaseModel):
    hora:        str
    disponible:  bool

class DisponibilidadOut(BaseModel):
    espacio_id: int
    fecha:      date
    slots:      List[SlotDisponibilidad]


# ─── Reseñas ──────────────────────────────────────────────────────────────────

class ResenaCreate(BaseModel):
    reserva_id:  int
    calificacion: int
    comentario:  Optional[str] = Field(default=None, max_length=1000)

    @field_validator("comentario")
    @classmethod
    def validar_comentario(cls, v):
        return _sin_html(v)

    @field_validator("calificacion")
    @classmethod
    def validar_calificacion(cls, v):
        if not 1 <= v <= 5:
            raise ValueError("La calificación debe ser entre 1 y 5")
        return v

class ResenaOut(BaseModel):
    id:           int
    usuario_id:   int
    espacio_id:   int
    reserva_id:   int
    calificacion: int
    comentario:   Optional[str]
    creado_en:    datetime
    usuario:      UsuarioOut

    model_config = {"from_attributes": True}


# ─── Reportes ─────────────────────────────────────────────────────────────────

class ReporteEspacio(BaseModel):
    espacio_id:   int
    nombre:       str
    total_reservas: int
    ocupacion_pct:  float
    calificacion_promedio: Optional[float]

class ReporteGeneral(BaseModel):
    total_reservas:   int
    pendientes:       int
    confirmadas:      int
    canceladas:       int
    espacios_totales: int
    disponibles:      int
    ocupacion_promedio: float
    reservas_por_espacio: List[ReporteEspacio]
