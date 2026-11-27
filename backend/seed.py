"""
Script de seed — pobla una base de datos NUEVA con datos de demostración.
Uso (dentro de la carpeta backend):  python seed.py

- Crea un administrador y cuatro usuarios de ejemplo con contraseñas ALEATORIAS,
  que se muestran una sola vez al terminar (anótalas).
- Si ya hay usuarios en la base, no hace nada (no pisa tus datos).
- Para elegir tú la contraseña del admin:  $env:ESPACIOFA_ADMIN_PASSWORD="tu-clave"  (PowerShell)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database.db import SessionLocal, engine
from models.models import Base, Usuario, Espacio, Reserva
from auth import hash_password
from datetime import date, time, timedelta
import random, string, secrets

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(Usuario).first():
    print("⚠️  La base de datos ya tiene usuarios. No se hizo ningún cambio.")
    print("    (seed.py es solo para una base nueva. Para cambiar una contraseña usa cambiar_password.py)")
    db.close()
    sys.exit(0)

# Contraseñas aleatorias de un solo uso (nunca se guardan en el código)
PASS_ADMIN = os.environ.get("ESPACIOFA_ADMIN_PASSWORD") or secrets.token_urlsafe(10)
PASS_DEMO  = secrets.token_urlsafe(10)
if len(PASS_ADMIN) < 8:
    sys.exit("La contraseña del admin debe tener al menos 8 caracteres.")


def folio():
    return "FA-2025-" + "".join(random.choices(string.digits, k=4))


# ── Usuarios ──────────────────────────────────────────────────────────────────
usuarios = [
    Usuario(nombre="Administrador",     correo="admin@ejemplo.mx",         password_hash=hash_password(PASS_ADMIN),  num_cuenta="ADMIN001", rol="admin"),
    Usuario(nombre="Ana García López",  correo="a.garcia@ejemplo.mx",      password_hash=hash_password(PASS_DEMO),   num_cuenta="202012345", rol="docente"),
    Usuario(nombre="Roberto Luna",      correo="r.luna@ejemplo.mx",        password_hash=hash_password(PASS_DEMO),   num_cuenta="202054321", rol="estudiante"),
    Usuario(nombre="Mtra. Pérez",       correo="m.perez@ejemplo.mx",       password_hash=hash_password(PASS_DEMO),   num_cuenta="PROF002",   rol="docente"),
    Usuario(nombre="Pedro Sánchez",     correo="p.sanchez@ejemplo.mx",     password_hash=hash_password(PASS_DEMO),   num_cuenta="202067890", rol="estudiante"),
]
db.add_all(usuarios)
db.flush()

# ── Espacios ──────────────────────────────────────────────────────────────────
import json
espacios = [
    Espacio(nombre="Aula 101",        tipo="salon",       edificio="Edificio A", capacidad=40,  estado="disponible",   amenidades=json.dumps(["proyector","ac","wifi"]),         descripcion="Aula con butacas individuales y proyector de techo.", encargado="Mtro. Pérez", area_m2=60),
    Espacio(nombre="Aula 204",        tipo="salon",       edificio="Edificio A", capacidad=35,  estado="disponible",   amenidades=json.dumps(["proyector","wifi"]),               descripcion="Aula ventilada en planta alta.", area_m2=52),
    Espacio(nombre="Aula 305",        tipo="salon",       edificio="Edificio A", capacidad=40,  estado="ocupado",      amenidades=json.dumps(["proyector","ac","wifi"]),           descripcion="Aula equipada planta alta.", area_m2=60),
    Espacio(nombre="Sala Ejecutiva 1",tipo="sala",        edificio="Edificio B", capacidad=12,  estado="disponible",   amenidades=json.dumps(["proyector","videoconf","ac"]),      descripcion="Sala para reuniones ejecutivas con videoconferencia.", area_m2=25),
    Espacio(nombre="Sala Reuniones 2",tipo="sala",        edificio="Edificio B", capacidad=8,   estado="ocupado",      amenidades=json.dumps(["ac"]),                              descripcion="Sala pequeña de reuniones.", area_m2=18),
    Espacio(nombre="Auditorio Central",tipo="auditorio",  edificio="Edificio C", capacidad=200, estado="disponible",   amenidades=json.dumps(["proyector","ac","videoconf","audio"]),descripcion="Auditorio principal para eventos y conferencias.", area_m2=400),
    Espacio(nombre="Lab Cómputo 3",   tipo="laboratorio", edificio="Edificio D", capacidad=30,  estado="mantenimiento",amenidades=json.dumps(["proyector","wifi"]),               descripcion="Laboratorio de cómputo.", area_m2=55),
    Espacio(nombre="Lab Idiomas",     tipo="laboratorio", edificio="Edificio D", capacidad=25,  estado="disponible",   amenidades=json.dumps(["proyector","ac","wifi"]),           descripcion="Laboratorio de idiomas con equipos multimedia.", area_m2=48),
]
db.add_all(espacios)
db.flush()

# ── Reservas ──────────────────────────────────────────────────────────────────
hoy = date.today()
reservas_data = [
    Reserva(folio=folio(), usuario_id=usuarios[1].id, espacio_id=espacios[0].id, fecha=hoy+timedelta(days=5),  hora_inicio=time(10,0), hora_fin=time(12,0), motivo="Clase de Administración",     num_asistentes=28, estado="confirmada"),
    Reserva(folio=folio(), usuario_id=usuarios[1].id, espacio_id=espacios[3].id, fecha=hoy+timedelta(days=3),  hora_inicio=time(14,0), hora_fin=time(15,0), motivo="Reunión de trabajo",           num_asistentes=6,  estado="pendiente"),
    Reserva(folio=folio(), usuario_id=usuarios[3].id, espacio_id=espacios[5].id, fecha=hoy+timedelta(days=10), hora_inicio=time(9,0),  hora_fin=time(13,0), motivo="Conferencia de egresados",    num_asistentes=120,estado="pendiente"),
    Reserva(folio=folio(), usuario_id=usuarios[4].id, espacio_id=espacios[7].id, fecha=hoy+timedelta(days=13), hora_inicio=time(8,0),  hora_fin=time(10,0), motivo="Examen parcial",              num_asistentes=25, estado="pendiente"),
    Reserva(folio=folio(), usuario_id=usuarios[3].id, espacio_id=espacios[1].id, fecha=hoy+timedelta(days=15), hora_inicio=time(11,0), hora_fin=time(13,0), motivo="Tutoría grupal",              num_asistentes=15, estado="confirmada"),
    Reserva(folio=folio(), usuario_id=usuarios[1].id, espacio_id=espacios[4].id, fecha=hoy-timedelta(days=8),  hora_inicio=time(16,0), hora_fin=time(17,0), motivo="Reunión de academia",         num_asistentes=8,  estado="completada"),
    Reserva(folio=folio(), usuario_id=usuarios[3].id, espacio_id=espacios[2].id, fecha=hoy-timedelta(days=16), hora_inicio=time(10,0), hora_fin=time(12,0), motivo="Clase de Estadística",        num_asistentes=35, estado="completada"),
    Reserva(folio=folio(), usuario_id=usuarios[2].id, espacio_id=espacios[7].id, fecha=hoy-timedelta(days=21), hora_inicio=time(9,0),  hora_fin=time(10,0), motivo="Clase de inglés",             num_asistentes=20, estado="cancelada"),
]
db.add_all(reservas_data)
db.commit()

print("✅ Base de datos poblada correctamente.")
print(f"   {len(usuarios)} usuarios  |  {len(espacios)} espacios  |  {len(reservas_data)} reservas")
print("\n🔑 Credenciales (se muestran UNA sola vez, anótalas):")
print(f"   Admin    →  admin@ejemplo.mx      /  {PASS_ADMIN}")
print(f"   Docente  →  a.garcia@ejemplo.mx   /  {PASS_DEMO}")
print(f"   Alumno   →  r.luna@ejemplo.mx     /  {PASS_DEMO}")
print("\nCambia la contraseña del admin cuando quieras con:  python cambiar_password.py")
db.close()
