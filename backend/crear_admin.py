"""
Crea un usuario administrador. Es la única forma de crear admins ahora que
el registro público ya no permite elegir ese rol.

Uso (desde la carpeta espaciofa):
    python crear_admin.py
"""
import os
import sys
import getpass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import func
from database.db import SessionLocal, engine
from models.models import Base, Usuario
from auth import hash_password


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    nombre = input("Nombre completo: ").strip()
    correo = input("Correo: ").strip().lower()
    cuenta = input("Número de cuenta o empleado: ").strip()
    if not nombre or not correo or not cuenta:
        print("❌ Todos los campos son obligatorios.")
        return 1
    if "<" in nombre + cuenta or ">" in nombre + cuenta:
        print("❌ No se permiten los caracteres < y >.")
        return 1
    if db.query(Usuario).filter((func.lower(Usuario.correo) == correo) | (Usuario.num_cuenta == cuenta)).first():
        print("❌ Ya existe un usuario con ese correo o número de cuenta.")
        return 1

    p1 = getpass.getpass("Contraseña (mínimo 8 caracteres): ")
    p2 = getpass.getpass("Repite la contraseña: ")
    if p1 != p2 or len(p1) < 8 or len(p1.encode("utf-8")) > 72:
        print("❌ Las contraseñas no coinciden o no cumplen (8 a 72 caracteres).")
        return 1

    db.add(Usuario(nombre=nombre, correo=correo, password_hash=hash_password(p1),
                   num_cuenta=cuenta, rol="admin"))
    db.commit()
    print(f"✅ Administrador creado: {nombre} ({correo}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
