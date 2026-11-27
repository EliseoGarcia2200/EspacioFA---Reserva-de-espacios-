import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from database.db import get_db
from models.models import Espacio, Reserva, Resena
from schemas.schemas import EspacioCreate, EspacioUpdate, EspacioOut, DisponibilidadOut, SlotDisponibilidad
from auth import get_current_user, require_admin
from models.models import Usuario
from datetime import date, time

router = APIRouter(prefix="/espacios", tags=["Espacios"])

SLOTS_HORARIO = [
    "07:00", "08:00", "09:00", "10:00", "11:00",
    "12:00", "13:00", "14:00", "15:00", "16:00",
    "17:00", "18:00", "19:00", "20:00"
]


@router.get("/", response_model=List[EspacioOut])
def listar_espacios(
    tipo:      Optional[str] = Query(None),
    estado:    Optional[str] = Query(None),
    capacidad: Optional[int] = Query(None, description="Capacidad mínima requerida"),
    db: Session = Depends(get_db)
):
    """Lista todos los espacios con filtros opcionales."""
    query = db.query(Espacio)
    if tipo:
        query = query.filter(Espacio.tipo == tipo)
    if estado:
        query = query.filter(Espacio.estado == estado)
    if capacidad:
        query = query.filter(Espacio.capacidad >= capacidad)
    return query.all()


@router.get("/{espacio_id}", response_model=EspacioOut)
def obtener_espacio(espacio_id: int, db: Session = Depends(get_db)):
    """Retorna el detalle de un espacio específico."""
    espacio = db.query(Espacio).filter(Espacio.id == espacio_id).first()
    if not espacio:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    return espacio


@router.get("/{espacio_id}/disponibilidad", response_model=DisponibilidadOut)
def consultar_disponibilidad(
    espacio_id: int,
    fecha: date = Query(..., description="Fecha en formato YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    """Consulta los slots disponibles de un espacio en una fecha dada."""
    espacio = db.query(Espacio).filter(Espacio.id == espacio_id).first()
    if not espacio:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")

    # Obtener reservas confirmadas ese día
    reservas_del_dia = db.query(Reserva).filter(
        Reserva.espacio_id == espacio_id,
        Reserva.fecha == fecha,
        Reserva.estado.in_(["pendiente", "confirmada"])
    ).all()

    slots = []
    for slot in SLOTS_HORARIO:
        hora = time(int(slot.split(":")[0]), 0)
        ocupado = any(
            r.hora_inicio <= hora < r.hora_fin
            for r in reservas_del_dia
        )
        slots.append(SlotDisponibilidad(hora=slot, disponible=not ocupado))

    return DisponibilidadOut(espacio_id=espacio_id, fecha=fecha, slots=slots)


@router.get("/{espacio_id}/resenas")
def obtener_resenas(espacio_id: int, db: Session = Depends(get_db)):
    """Retorna las reseñas de un espacio con su calificación promedio."""
    resenas = db.query(Resena).filter(Resena.espacio_id == espacio_id).all()
    promedio = db.query(func.avg(Resena.calificacion)).filter(
        Resena.espacio_id == espacio_id
    ).scalar()
    return {
        "espacio_id":  espacio_id,
        "total":       len(resenas),
        "promedio":    round(promedio, 1) if promedio else None,
        "resenas":     resenas
    }


@router.post("/", response_model=EspacioOut, status_code=201)
def crear_espacio(
    data: EspacioCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """Crea un nuevo espacio. Solo administradores."""
    espacio = Espacio(
        nombre      = data.nombre,
        tipo        = data.tipo,
        edificio    = data.edificio,
        capacidad   = data.capacidad,
        estado      = data.estado,
        amenidades  = json.dumps(data.amenidades) if data.amenidades else None,
        descripcion = data.descripcion,
        encargado   = data.encargado,
        area_m2     = data.area_m2,
    )
    db.add(espacio)
    db.commit()
    db.refresh(espacio)
    return espacio


@router.patch("/{espacio_id}", response_model=EspacioOut)
def actualizar_espacio(
    espacio_id: int,
    data: EspacioUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """Actualiza un espacio. Solo administradores."""
    espacio = db.query(Espacio).filter(Espacio.id == espacio_id).first()
    if not espacio:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")

    campos = data.model_dump(exclude_unset=True)
    if "amenidades" in campos:
        campos["amenidades"] = json.dumps(campos["amenidades"])
    for campo, valor in campos.items():
        setattr(espacio, campo, valor)

    db.commit()
    db.refresh(espacio)
    return espacio


@router.delete("/{espacio_id}", status_code=204)
def eliminar_espacio(
    espacio_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """Elimina un espacio. Solo administradores."""
    espacio = db.query(Espacio).filter(Espacio.id == espacio_id).first()
    if not espacio:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    db.delete(espacio)
    db.commit()
