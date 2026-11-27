import json
import random
import string
from datetime import date, datetime, time, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from database.db import get_db
from models.models import Reserva, Espacio
from schemas.schemas import ReservaCreate, ReservaUpdate, ReservaOut, ReservaDetalle
from auth import get_current_user, require_admin
from models.models import Usuario

router = APIRouter(prefix="/reservas", tags=["Reservas"])


def generar_folio() -> str:
    año = datetime.now().year
    sufijo = "".join(random.choices(string.digits, k=4))
    return f"FA-{año}-{sufijo}"


def validar_disponibilidad(db: Session, espacio_id: int, fecha: date, hora_inicio, hora_fin, excluir_id: int = None):
    """Verifica que no haya traslape de horario en el espacio."""
    query = db.query(Reserva).filter(
        Reserva.espacio_id == espacio_id,
        Reserva.fecha == fecha,
        Reserva.estado.in_(["pendiente", "confirmada"]),
        Reserva.hora_inicio < hora_fin,
        Reserva.hora_fin > hora_inicio,
    )
    if excluir_id:
        query = query.filter(Reserva.id != excluir_id)
    return query.first() is None


def auto_completar_reservas(db: Session):
    """
    Revisa todas las reservas confirmadas o pendientes cuya fecha ya pasó
    y las marca automáticamente como completadas.
    Se llama antes de cada consulta de reservas.
    """
    hoy = date.today()
    vencidas = db.query(Reserva).filter(
        Reserva.fecha < hoy,
        Reserva.estado.in_(["confirmada", "pendiente"])
    ).all()
    if vencidas:
        for r in vencidas:
            r.estado = "completada"
        db.commit()


@router.post("/", response_model=ReservaOut, status_code=201)
def crear_reserva(
    data: ReservaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Crea una reserva. Valida disponibilidad y capacidad."""
    espacio = db.query(Espacio).filter(Espacio.id == data.espacio_id).first()
    if not espacio:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    if espacio.estado == "mantenimiento":
        raise HTTPException(status_code=400, detail="El espacio está en mantenimiento")

    # Reglas de uso (se validan aquí y no solo en el navegador, que se puede saltar)
    if data.hora_inicio < time(7, 0) or data.hora_fin > time(21, 0):
        raise HTTPException(status_code=400, detail="Las reservas deben estar entre las 07:00 y las 21:00")
    inicio_dt = datetime.combine(data.fecha, data.hora_inicio)
    fin_dt    = datetime.combine(data.fecha, data.hora_fin)
    if fin_dt - inicio_dt > timedelta(hours=4):
        raise HTTPException(status_code=400, detail="La duración máxima de una reserva es de 4 horas")
    if inicio_dt < datetime.now() + timedelta(hours=1):
        raise HTTPException(status_code=400, detail="Reserva con al menos 1 hora de anticipación")
    if data.num_asistentes > espacio.capacidad:
        raise HTTPException(
            status_code=400,
            detail=f"El número de asistentes excede la capacidad del espacio ({espacio.capacidad})"
        )

    disponible = validar_disponibilidad(
        db, data.espacio_id, data.fecha, data.hora_inicio, data.hora_fin
    )
    if not disponible:
        raise HTTPException(
            status_code=409,
            detail="El espacio ya tiene una reserva en ese horario"
        )

    reserva = Reserva(
        folio          = generar_folio(),
        usuario_id     = usuario.id,
        espacio_id     = data.espacio_id,
        fecha          = data.fecha,
        hora_inicio    = data.hora_inicio,
        hora_fin       = data.hora_fin,
        motivo         = data.motivo,
        num_asistentes = data.num_asistentes,
        descripcion    = data.descripcion,
        recursos_extra = json.dumps(data.recursos_extra) if data.recursos_extra else None,
        estado         = "pendiente",
    )
    db.add(reserva)
    db.commit()
    db.refresh(reserva)
    return reserva


@router.get("/mis-reservas", response_model=List[ReservaDetalle])
def mis_reservas(
    estado: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Retorna las reservas del usuario autenticado."""
    auto_completar_reservas(db)
    query = (
        db.query(Reserva)
        .options(joinedload(Reserva.espacio), joinedload(Reserva.usuario))
        .filter(Reserva.usuario_id == usuario.id)
    )
    if estado:
        query = query.filter(Reserva.estado == estado)
    return query.order_by(Reserva.fecha.desc()).all()


@router.get("/", response_model=List[ReservaDetalle])
def listar_todas(
    estado:     Optional[str] = Query(None),
    espacio_id: Optional[int] = Query(None),
    fecha:      Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """Lista todas las reservas. Solo administradores."""
    auto_completar_reservas(db)
    query = db.query(Reserva)
    if estado:
        query = query.filter(Reserva.estado == estado)
    if espacio_id:
        query = query.filter(Reserva.espacio_id == espacio_id)
    if fecha:
        query = query.filter(Reserva.fecha == fecha)
    return query.order_by(Reserva.creado_en.desc()).all()


@router.get("/{reserva_id}", response_model=ReservaDetalle)
def obtener_reserva(
    reserva_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Retorna el detalle de una reserva (propia o admin)."""
    auto_completar_reservas(db)
    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    if reserva.usuario_id != usuario.id and usuario.rol != "admin":
        raise HTTPException(status_code=403, detail="Sin acceso a esta reserva")
    return reserva


@router.patch("/{reserva_id}/estado", response_model=ReservaOut)
def actualizar_estado(
    reserva_id: int,
    data: ReservaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """
    Actualiza el estado de una reserva.
    - Admin: puede confirmar, cancelar o completar cualquier reserva.
    - Usuario: solo puede cancelar sus propias reservas pendientes/confirmadas.
    """
    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")

    if usuario.rol != "admin":
        if reserva.usuario_id != usuario.id:
            raise HTTPException(status_code=403, detail="Sin acceso a esta reserva")
        if data.estado != "cancelada":
            raise HTTPException(status_code=403, detail="Solo puedes cancelar tus reservas")
        if reserva.estado not in ["pendiente", "confirmada"]:
            raise HTTPException(status_code=400, detail="No se puede cancelar una reserva en este estado")

    reserva.estado = data.estado
    db.commit()
    db.refresh(reserva)
    return reserva
