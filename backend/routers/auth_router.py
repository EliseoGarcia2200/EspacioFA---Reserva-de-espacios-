import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from database.db import get_db
from models.models import Usuario
from schemas.schemas import UsuarioCreate, UsuarioOut, LoginRequest, Token
from auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Autenticación"])

# ── Protección contra adivinar contraseñas ────────────────────────────────────
# Máximo de intentos fallidos por (IP + correo) dentro de una ventana de tiempo.
# Se guarda en memoria: si se reinicia el servidor, el conteo se reinicia.
INTENTOS_MAX = 5
VENTANA_SEG  = 5 * 60
_fallos: dict[str, deque] = defaultdict(deque)


def _clave_intentos(request: Request, correo: str) -> str:
    ip = request.client.host if request.client else "desconocida"
    return f"{ip}|{correo.lower()}"


def _revisar_bloqueo(clave: str) -> None:
    ahora = time.monotonic()
    intentos = _fallos[clave]
    while intentos and ahora - intentos[0] > VENTANA_SEG:
        intentos.popleft()
    if not intentos:
        _fallos.pop(clave, None)
    if len(intentos) >= INTENTOS_MAX:
        espera = int(VENTANA_SEG - (ahora - intentos[0])) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Demasiados intentos fallidos. Intenta de nuevo en {max(espera // 60, 1)} minuto(s).",
            headers={"Retry-After": str(espera)},
        )


@router.post("/registro", response_model=UsuarioOut, status_code=201)
def registrar_usuario(data: UsuarioCreate, db: Session = Depends(get_db)):
    """
    Registra un nuevo usuario. El rol 'admin' NO se puede elegir aquí
    (el esquema solo acepta estudiante, docente o administrativo).
    Los administradores se crean desde seed.py o con crear_admin.py.
    """
    if data.rol.value == "admin":          # defensa extra por si cambia el esquema
        raise HTTPException(status_code=403, detail="Rol no permitido")
    if db.query(Usuario).filter(func.lower(Usuario.correo) == data.correo).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")
    if db.query(Usuario).filter(Usuario.num_cuenta == data.num_cuenta).first():
        raise HTTPException(status_code=400, detail="El número de cuenta ya existe")

    usuario = Usuario(
        nombre        = data.nombre,
        correo        = data.correo,
        password_hash = hash_password(data.password),
        num_cuenta    = data.num_cuenta,
        rol           = data.rol.value,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/login", response_model=Token)
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Autentica al usuario y retorna un token JWT."""
    clave = _clave_intentos(request, data.correo)
    _revisar_bloqueo(clave)

    usuario = db.query(Usuario).filter(func.lower(Usuario.correo) == data.correo).first()
    if not usuario or not verify_password(data.password, usuario.password_hash):
        _fallos[clave].append(time.monotonic())
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos"
        )
    _fallos.pop(clave, None)               # login correcto: se borra el historial de fallos
    token = create_access_token({"sub": str(usuario.id), "rol": usuario.rol})
    return {"access_token": token, "token_type": "bearer", "usuario": usuario}
