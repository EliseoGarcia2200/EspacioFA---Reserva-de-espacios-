import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.db import engine
from models.models import Base
from routers.auth_router    import router as auth_router
from routers.espacios_router import router as espacios_router
from routers.reservas_router import router as reservas_router
from routers.extras_router  import resenas_router, reportes_router

# Crear tablas al iniciar
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title       = "EspacioFA — API",
    description = "Sistema de préstamo de espacios, Facultad de Administración",
    version     = "1.0.0",
)

# CORS — permite peticiones desde el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# Registrar routers
app.include_router(auth_router)
app.include_router(espacios_router)
app.include_router(reservas_router)
app.include_router(resenas_router)
app.include_router(reportes_router)




# AL FINAL DEL ARCHIVO:
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))

app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")