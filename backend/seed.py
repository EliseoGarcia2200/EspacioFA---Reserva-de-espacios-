"""
Datos de demostración para EspacioFA.

Uso manual (dentro de la carpeta backend), solo en una base NUEVA:
    python seed.py

También se ejecuta solo al arrancar el servidor si defines ESPACIOFA_AUTO_SEED=1
(útil en hostings gratuitos donde el disco se borra al reiniciar).

Contraseñas:
- Si defines ESPACIOFA_ADMIN_PASSWORD / ESPACIOFA_DEMO_PASSWORD se usan esas
  (y NO se imprimen).
- Si no, se generan aleatorias y se muestran una sola vez.
- Si la base ya tiene usuarios, no se toca nada.
"""
import json
import os
import secrets
import sys
from datetime import date, time, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db import SessionLocal, engine
from models.models import Base, Usuario, Espacio, Reserva, Resena
from auth import hash_password


def _validar_password(valor: str, nombre: str) -> str:
    if len(valor) < 8 or len(valor.encode("utf-8")) > 72:
        raise ValueError(f"{nombre} debe tener entre 8 y 72 caracteres.")
    return valor


def sembrar_demo(db, pass_admin: str, pass_demo: str) -> dict:
    """Crea usuarios, espacios, reservas y reseñas de ejemplo. Devuelve un resumen."""
    usuarios = [
        Usuario(nombre="Administrador",    correo="admin@ejemplo.mx",     password_hash=hash_password(pass_admin), num_cuenta="ADMIN001",  rol="admin"),
        Usuario(nombre="Ana García López", correo="a.garcia@ejemplo.mx",  password_hash=hash_password(pass_demo),  num_cuenta="202012345", rol="docente"),
        Usuario(nombre="Roberto Luna",     correo="r.luna@ejemplo.mx",    password_hash=hash_password(pass_demo),  num_cuenta="202054321", rol="estudiante"),
        Usuario(nombre="Mtra. Pérez",      correo="m.perez@ejemplo.mx",   password_hash=hash_password(pass_demo),  num_cuenta="PROF002",   rol="docente"),
        Usuario(nombre="Pedro Sánchez",    correo="p.sanchez@ejemplo.mx", password_hash=hash_password(pass_demo),  num_cuenta="202067890", rol="estudiante"),
    ]
    db.add_all(usuarios)
    db.flush()

    def esp(nombre, tipo, edificio, cap, estado, amen, desc, area, encargado=None):
        return Espacio(nombre=nombre, tipo=tipo, edificio=edificio, capacidad=cap, estado=estado,
                       amenidades=json.dumps(amen), descripcion=desc, area_m2=area, encargado=encargado)

    espacios = [
        esp("Aula 101", "salon", "Edificio ADM2", 40, "disponible", ["proyector", "ac", "wifi"], "Aula con butacas individuales y proyector de techo.", 60, "Mtro. Pérez"),
        esp("Aula 204", "salon", "Edificio ADM5", 35, "disponible", ["proyector", "wifi"], "Aula ventilada en planta alta.", 52),
        esp("Aula 305", "salon", "Edificio ADM1", 40, "ocupado", ["proyector", "ac", "wifi"], "Aula equipada en planta alta.", 60),
        esp("Sala Ejecutiva 1", "sala", "Edificio ADM6", 12, "disponible", ["proyector", "videoconf", "ac"], "Sala para reuniones ejecutivas con videoconferencia.", 25),
        esp("Aula Inteligente", "salon", "Edificio ADM4", 30, "disponible", ["proyector", "ac", "wifi", "videoconf"], "Aula equipada con tecnología de punta.", 55),
        esp("Sala Reuniones 2", "sala", "Edificio ADM1", 8, "ocupado", ["ac"], "Sala pequeña de reuniones.", 18),
        esp("Auditorio Central Dr. Luis F. Aguilar", "auditorio", "Edificio ADM3", 200, "disponible", ["proyector", "ac", "videoconf", "audio"], "Auditorio principal para eventos y conferencias.", 400),
        esp("Lab Cómputo 3", "laboratorio", "Edificio ADM4", 30, "disponible", ["proyector", "wifi"], "Laboratorio de cómputo.", 55),
        esp("Sala de Directores", "sala", "Edificio ADM1", 25, "disponible", ["proyector", "ac", "wifi"], "Sala de juntas para consejos y comités.", 48),
        esp("Aula 201", "salon", "Edificio ADM6", 40, "disponible", ["proyector", "wifi"], "Aula en primer piso.", 58),
        esp("Aula 202", "salon", "Edificio ADM6", 35, "disponible", ["proyector", "wifi"], "Aula en primer piso.", 52),
        esp("Centro de Investigación y Biblioteca digital 'Frederick W. Taylor'", "laboratorio", "Edificio ADM3", 40, "mantenimiento", ["proyector", "ac", "wifi"], "Espacio de consulta e investigación.", 120),
    ]
    db.add_all(espacios)
    db.flush()
    E = {e.nombre: e for e in espacios}
    U = {u.correo: u for u in usuarios}

    hoy = date.today()
    ana, luna, perez, pedro = (U["a.garcia@ejemplo.mx"], U["r.luna@ejemplo.mx"],
                               U["m.perez@ejemplo.mx"], U["p.sanchez@ejemplo.mx"])
    datos = [
        (ana,   "Aula 101",          +5,  10, 12, "Clase o sesión académica", 28,  "confirmada", ["laptop"]),
        (ana,   "Sala Ejecutiva 1",  +3,  14, 15, "Reunión de trabajo",        6,   "pendiente",  []),
        (perez, "Auditorio Central Dr. Luis F. Aguilar", +10, 9, 13, "Evento o conferencia", 120, "pendiente", ["camara", "audio", "microfono"]),
        (pedro, "Lab Cómputo 3",     +13, 8,  10, "Examen o evaluación",       25,  "pendiente",  []),
        (perez, "Aula 204",          +15, 11, 13, "Tutoría o asesoría",        15,  "confirmada", ["adaptador_hdmi"]),
        (ana,   "Sala Reuniones 2",  -8,  16, 17, "Reunión de trabajo",        8,   "completada", []),
        (perez, "Aula 305",          -16, 10, 12, "Clase o sesión académica", 35,  "completada", ["proyector_portatil"]),
        (luna,  "Lab Cómputo 3",     -21, 9,  10, "Clase o sesión académica", 20,  "cancelada",  []),
    ]
    reservas = []
    for i, (usuario, nombre_esp, dias, h1, h2, motivo, asistentes, estado, recursos) in enumerate(datos):
        reservas.append(Reserva(
            folio=f"FA-{hoy.year}-{1001 + i}", usuario_id=usuario.id, espacio_id=E[nombre_esp].id,
            fecha=hoy + timedelta(days=dias), hora_inicio=time(h1, 0), hora_fin=time(h2, 0),
            motivo=motivo, num_asistentes=asistentes, estado=estado,
            recursos_extra=json.dumps(recursos) if recursos else None))
    db.add_all(reservas)
    db.flush()

    # Reseñas para las reservas completadas (se ven en el detalle de cada espacio)
    for r, calif, texto in [(reservas[5], 5, "Espacio limpio y bien equipado. El proceso de reserva fue muy sencillo."),
                            (reservas[6], 4, "Buena iluminación y proyector funcionando. Faltó un micrófono.")]:
        db.add(Resena(usuario_id=r.usuario_id, espacio_id=r.espacio_id, reserva_id=r.id,
                      calificacion=calif, comentario=texto))
    db.commit()
    return {"usuarios": len(usuarios), "espacios": len(espacios), "reservas": len(reservas)}


def sembrar_si_vacia() -> bool:
    """Siembra la demo solo si la base no tiene usuarios. Devuelve True si sembró."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Usuario).first():
            return False
        env_admin = os.environ.get("ESPACIOFA_ADMIN_PASSWORD")
        env_demo  = os.environ.get("ESPACIOFA_DEMO_PASSWORD")
        pass_admin = _validar_password(env_admin or secrets.token_urlsafe(10), "La contraseña del admin")
        pass_demo  = _validar_password(env_demo  or secrets.token_urlsafe(10), "La contraseña de los usuarios de ejemplo")
        resumen = sembrar_demo(db, pass_admin, pass_demo)
        print(f"✅ Base de datos poblada: {resumen['usuarios']} usuarios | {resumen['espacios']} espacios | {resumen['reservas']} reservas")
        print("🔑 Usuarios de ejemplo (correo ... contraseña):")
        print(f"   Admin    →  admin@ejemplo.mx     ...  {'(la de ESPACIOFA_ADMIN_PASSWORD)' if env_admin else pass_admin}")
        print(f"   Docente  →  a.garcia@ejemplo.mx  ...  {'(la de ESPACIOFA_DEMO_PASSWORD)' if env_demo else pass_demo}")
        print(f"   Alumno   →  r.luna@ejemplo.mx    ...  {'(la de ESPACIOFA_DEMO_PASSWORD)' if env_demo else pass_demo}")
        return True
    finally:
        db.close()


def main() -> int:
    try:
        sembro = sembrar_si_vacia()
    except ValueError as e:
        print(f"❌ {e}")
        return 1
    if not sembro:
        print("⚠️  La base de datos ya tiene usuarios. No se hizo ningún cambio.")
        print("    (seed.py es solo para una base nueva. Para cambiar una contraseña usa cambiar_password.py)")
        return 0
    print("\nAnótalas: no se vuelven a mostrar. Cambia la del admin cuando quieras con: python cambiar_password.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
