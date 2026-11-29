"""
Cambia la contraseña de un usuario existente (por ejemplo, la del admin).

Uso (desde la carpeta espaciofa, con el entorno donde instalaste los requirements):
    python cambiar_password.py
"""
import os
import sys
import getpass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import func
from database.db import SessionLocal
from models.models import Usuario
from auth import hash_password


def main():
    correo = input("Correo del usuario: ").strip()
    db = SessionLocal()
    usuario = db.query(Usuario).filter(func.lower(Usuario.correo) == correo.lower()).first()
    if not usuario:
        print("❌ No existe un usuario con ese correo.")
        return 1

    p1 = getpass.getpass("Nueva contraseña (mínimo 8 caracteres): ")
    p2 = getpass.getpass("Repite la contraseña: ")
    if p1 != p2:
        print("❌ Las contraseñas no coinciden.")
        return 1
    if len(p1) < 8:
        print("❌ Debe tener al menos 8 caracteres.")
        return 1
    if len(p1.encode("utf-8")) > 72:
        print("❌ Es demasiado larga (máximo 72 bytes).")
        return 1

    usuario.password_hash = hash_password(p1)
    db.commit()
    print(f"✅ Contraseña actualizada para {usuario.nombre} ({usuario.correo}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
