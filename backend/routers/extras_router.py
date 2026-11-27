from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.db import get_db
from models.models import Resena, Reserva, Espacio, Usuario
from schemas.schemas import ResenaCreate, ResenaOut, ReporteGeneral, ReporteEspacio
from auth import get_current_user, require_admin
import json
from typing import List
from datetime import date, time, datetime, timedelta

# ─── Reseñas ──────────────────────────────────────────────────────────────────

resenas_router = APIRouter(prefix="/resenas", tags=["Reseñas"])


@resenas_router.post("/", response_model=ResenaOut, status_code=201)
def crear_resena(
    data: ResenaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Crea una reseña para una reserva completada."""
    reserva = db.query(Reserva).filter(Reserva.id == data.reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    if reserva.usuario_id != usuario.id:
        raise HTTPException(status_code=403, detail="No puedes reseñar esta reserva")
    if reserva.estado != "completada":
        raise HTTPException(status_code=400, detail="Solo puedes reseñar reservas completadas")
    if db.query(Resena).filter(Resena.reserva_id == data.reserva_id).first():
        raise HTTPException(status_code=400, detail="Ya existe una reseña para esta reserva")

    resena = Resena(
        usuario_id   = usuario.id,
        espacio_id   = reserva.espacio_id,
        reserva_id   = data.reserva_id,
        calificacion = data.calificacion,
        comentario   = data.comentario,
    )
    db.add(resena)
    db.commit()
    db.refresh(resena)
    return resena


# ─── Reportes ─────────────────────────────────────────────────────────────────

reportes_router = APIRouter(prefix="/reportes", tags=["Reportes"])


def _lista_recursos(valor) -> list:
    """Convierte el texto JSON guardado en la base ('["camara","audio"]') en una lista."""
    try:
        datos = json.loads(valor) if valor else []
    except (ValueError, TypeError):
        return []
    return [str(x) for x in datos] if isinstance(datos, list) else []



@reportes_router.get("/general", response_model=ReporteGeneral)
def reporte_general(
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """Reporte general del sistema. Solo administradores."""
    total      = db.query(Reserva).count()
    pendientes = db.query(Reserva).filter(Reserva.estado == "pendiente").count()
    confirmadas = db.query(Reserva).filter(Reserva.estado == "confirmada").count()
    canceladas  = db.query(Reserva).filter(Reserva.estado == "cancelada").count()

    espacios_totales = db.query(Espacio).count()
    disponibles      = db.query(Espacio).filter(Espacio.estado == "disponible").count()

    # Ocupación promedio: reservas confirmadas / (espacios * días hábiles del mes)
    ocupacion = round((confirmadas / max(total, 1)) * 100, 1)

    # Reservas por espacio
    por_espacio = (
        db.query(Espacio, func.count(Reserva.id).label("total"))
        .outerjoin(Reserva, Reserva.espacio_id == Espacio.id)
        .group_by(Espacio.id)
        .all()
    )

    reservas_por_espacio = []
    for espacio, count in por_espacio:
        promedio_cal = db.query(func.avg(Resena.calificacion)).filter(
            Resena.espacio_id == espacio.id
        ).scalar()
        reservas_por_espacio.append(ReporteEspacio(
            espacio_id             = espacio.id,
            nombre                 = espacio.nombre,
            total_reservas         = count,
            ocupacion_pct          = round((count / max(total, 1)) * 100, 1),
            calificacion_promedio  = round(promedio_cal, 1) if promedio_cal else None,
        ))

    return ReporteGeneral(
        total_reservas         = total,
        pendientes             = pendientes,
        confirmadas            = confirmadas,
        canceladas             = canceladas,
        espacios_totales       = espacios_totales,
        disponibles            = disponibles,
        ocupacion_promedio     = ocupacion,
        reservas_por_espacio   = reservas_por_espacio,
    )


@reportes_router.get("/dia")
def reporte_por_dia(
    fecha: date = Query(..., description="Fecha en formato YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """
    Reporte detallado de un día específico:
    - Lista de todas las reservas de ese día (tipo agenda)
    - Ocupación por hora (para graficar)
    """
    reservas_dia = (
        db.query(Reserva)
        .filter(Reserva.fecha == fecha, Reserva.estado != "cancelada")
        .order_by(Reserva.hora_inicio)
        .all()
    )

    # Agenda con datos del espacio y usuario incluidos
    agenda = []
    for r in reservas_dia:
        espacio = db.query(Espacio).filter(Espacio.id == r.espacio_id).first()
        usuario = db.query(Usuario).filter(Usuario.id == r.usuario_id).first()
        agenda.append({
            "id":             r.id,
            "folio":          r.folio,
            "espacio_id":     r.espacio_id,
            "espacio_nombre": espacio.nombre if espacio else "—",
            "espacio_tipo":   espacio.tipo if espacio else "—",
            "edificio":       espacio.edificio if espacio else "—",
            "usuario_nombre": usuario.nombre if usuario else "—",
            "hora_inicio":    r.hora_inicio.strftime("%H:%M"),
            "hora_fin":       r.hora_fin.strftime("%H:%M"),
            "motivo":         r.motivo,
            "num_asistentes": r.num_asistentes,
            "estado":         r.estado,
            "recursos":       _lista_recursos(r.recursos_extra),
        })

    # Ocupación por hora (07:00 a 20:00) — cuántas reservas activas hay en cada hora
    horas = [f"{h:02d}:00" for h in range(7, 21)]
    ocupacion_por_hora = []
    total_espacios = db.query(Espacio).count() or 1
    for h_str in horas:
        h = time(int(h_str.split(":")[0]), 0)
        count = sum(1 for r in reservas_dia if r.hora_inicio <= h < r.hora_fin)
        ocupacion_por_hora.append({
            "hora":  h_str,
            "count": count,
            "pct":   round((count / total_espacios) * 100, 1),
        })

    # Distribución por tipo de espacio ese día
    por_tipo = {}
    for r in reservas_dia:
        espacio = db.query(Espacio).filter(Espacio.id == r.espacio_id).first()
        tipo = espacio.tipo if espacio else "otro"
        por_tipo[tipo] = por_tipo.get(tipo, 0) + 1

    canceladas_dia = db.query(Reserva).filter(
        Reserva.fecha == fecha, Reserva.estado == "cancelada"
    ).count()

    return {
        "fecha":               str(fecha),
        "total_reservas":      len(reservas_dia),
        "canceladas":          canceladas_dia,
        "agenda":              agenda,
        "ocupacion_por_hora":  ocupacion_por_hora,
        "distribucion_tipo":   por_tipo,
    }


@reportes_router.get("/periodo")
def reporte_por_periodo(
    inicio: date = Query(..., description="Primer día del periodo (YYYY-MM-DD)"),
    fin:    date = Query(..., description="Último día del periodo, inclusive (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_admin)
):
    """
    Reporte de un rango de fechas (semana, quincena, mes, etc.). Máximo 62 días.
    - Conteo por estado (incluye canceladas)
    - Reservas activas (no canceladas) por día, con días sin reservas en cero
    - Distribución por tipo de espacio, ranking de espacios y ocupación por hora
    - Agenda completa del periodo
    """
    if fin < inicio:
        raise HTTPException(status_code=400, detail="La fecha final no puede ser anterior a la inicial")
    if (fin - inicio).days > 61:
        raise HTTPException(status_code=400, detail="El periodo máximo es de 62 días")

    filas = (
        db.query(Reserva, Espacio, Usuario)
        .join(Espacio, Reserva.espacio_id == Espacio.id)
        .join(Usuario, Reserva.usuario_id == Usuario.id)
        .filter(Reserva.fecha >= inicio, Reserva.fecha <= fin)
        .order_by(Reserva.fecha, Reserva.hora_inicio)
        .all()
    )

    def horas_de(r):
        a = datetime.combine(r.fecha, r.hora_inicio)
        b = datetime.combine(r.fecha, r.hora_fin)
        return max((b - a).total_seconds() / 3600, 0)

    por_estado = {"pendiente": 0, "confirmada": 0, "completada": 0, "cancelada": 0}
    agenda = []
    activas = []
    for r, e, u in filas:
        por_estado[r.estado] = por_estado.get(r.estado, 0) + 1
        agenda.append({
            "id":             r.id,
            "folio":          r.folio,
            "fecha":          str(r.fecha),
            "espacio_nombre": e.nombre,
            "espacio_tipo":   e.tipo,
            "edificio":       e.edificio,
            "usuario_nombre": u.nombre,
            "hora_inicio":    r.hora_inicio.strftime("%H:%M"),
            "hora_fin":       r.hora_fin.strftime("%H:%M"),
            "motivo":         r.motivo,
            "num_asistentes": r.num_asistentes,
            "estado":         r.estado,
            "recursos":       _lista_recursos(r.recursos_extra),
        })
        if r.estado != "cancelada":
            activas.append((r, e))

    # Reservas activas por día (con ceros)
    conteo_dia = {}
    for r, _e in activas:
        conteo_dia[str(r.fecha)] = conteo_dia.get(str(r.fecha), 0) + 1
    por_dia = []
    d = inicio
    while d <= fin:
        por_dia.append({"fecha": str(d), "count": conteo_dia.get(str(d), 0)})
        d += timedelta(days=1)

    # Distribución por tipo y ranking de espacios
    por_tipo = {}
    ranking = {}
    for r, e in activas:
        por_tipo[e.tipo] = por_tipo.get(e.tipo, 0) + 1
        item = ranking.setdefault(e.id, {"espacio_id": e.id, "nombre": e.nombre, "edificio": e.edificio,
                                         "reservas": 0, "horas": 0.0})
        item["reservas"] += 1
        item["horas"] += horas_de(r)
    top_espacios = sorted(ranking.values(), key=lambda x: (-x["reservas"], -x["horas"]))
    for item in top_espacios:
        item["horas"] = round(item["horas"], 1)

    # Ocupación por hora acumulada en todo el periodo
    ocupacion_por_hora = []
    for h in range(7, 21):
        t = time(h, 0)
        ocupacion_por_hora.append({
            "hora":  f"{h:02d}:00",
            "count": sum(1 for r, _e in activas if r.hora_inicio <= t < r.hora_fin),
        })

    return {
        "inicio":             str(inicio),
        "fin":                str(fin),
        "dias":               (fin - inicio).days + 1,
        "total_reservas":     len(filas),
        "total_activas":      len(activas),
        "horas_reservadas":   round(sum(horas_de(r) for r, _e in activas), 1),
        "por_estado":         por_estado,
        "por_dia":            por_dia,
        "distribucion_tipo":  por_tipo,
        "top_espacios":       top_espacios,
        "ocupacion_por_hora": ocupacion_por_hora,
        "agenda":             agenda,
    }
