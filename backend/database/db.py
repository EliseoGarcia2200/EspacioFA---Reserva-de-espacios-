import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Base de datos:
#  - Sin configurar nada: SQLite en un archivo local (espaciofa.db). Ideal para desarrollo.
#  - Con la variable de entorno DATABASE_URL: PostgreSQL (por ejemplo Neon), para que los datos
#    sobrevivan cuando un hosting gratuito apaga y reinicia el servidor.
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip() or "sqlite:///./espaciofa.db"

# Algunos proveedores entregan "postgres://", pero SQLAlchemy espera "postgresql://"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}  # necesario para SQLite
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,   # comprueba la conexión antes de usarla (Neon se suspende tras 5 min de inactividad)
        pool_recycle=300,     # renueva conexiones viejas
    )

print("Base de datos utilizada:", engine.dialect.name, flush=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency para obtener sesión de base de datos."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
