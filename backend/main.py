import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database.db import engine
from models.models import Base
from routers.auth_router    import router as auth_router
from routers.espacios_router import router as espacios_router
from routers.reservas_router import router as reservas_router
from routers.extras_router  import resenas_router, reportes_router

# Crear tablas al iniciar
Base.metadata.create_all(bind=engine)

# Demo / hostings con disco temporal: si la base está vacía, se siembra sola.
# Se activa con la variable de entorno ESPACIOFA_AUTO_SEED=1
if os.environ.get("ESPACIOFA_AUTO_SEED") == "1":
    from seed import sembrar_si_vacia
    sembrar_si_vacia()

app = FastAPI(
    title       = "EspacioFA — API",
    description = "Sistema de préstamo de espacios, Facultad de Administración",
    version     = "1.0.0",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
# Orígenes del frontend en desarrollo. Para agregar otros sin tocar el código:
#   ESPACIOFA_ORIGINS="https://mi-dominio.com,https://otro.com"
ORIGENES = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
]
ORIGENES += [o.strip() for o in os.environ.get("ESPACIOFA_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins     = ORIGENES,
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Rutas de la API ───────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(espacios_router)
app.include_router(reservas_router)
app.include_router(resenas_router)
app.include_router(reportes_router)


@app.get("/health", tags=["Root"])
def health():
    """Para que el hosting compruebe que el servidor está vivo."""
    return {"status": "ok"}


# ── Frontend ──────────────────────────────────────────────────────────────────
# Si existe la carpeta frontend (junto a backend), el mismo servidor la publica:
# así toda la app vive en un solo enlace. Debe ir AL FINAL, después de las rutas de la API.
FRONTEND_DIR = Path(os.environ.get("ESPACIOFA_FRONTEND_DIR") or Path(__file__).resolve().parent.parent / "frontend")

if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    @app.get("/", tags=["Root"])
    def root():
        return {"sistema": "EspacioFA", "version": "1.0.0", "docs": "/docs", "redoc": "/redoc"}
