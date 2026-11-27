# EspacioFA — Sistema de reserva de espacios

Aplicación web para consultar la disponibilidad y reservar los espacios de una facultad
(salones, salas de juntas, auditorios y laboratorios), con un panel de administración para
aprobar solicitudes, gestionar los espacios y generar reportes en PDF.

Proyecto académico desarrollado de forma individual: API REST en **Python / FastAPI** y
frontend en **HTML, CSS y JavaScript** puro (sin frameworks).

<!-- CAPTURAS: guarda tus imágenes en docs/ y quita estos comentarios.
![Catálogo de espacios](docs/catalogo.png)
![Formulario de reserva](docs/reserva.png)
![Panel de administración](docs/admin.png)
![Reporte en PDF](docs/reporte-pdf.png)
-->

## Características

**Para quien reserva**
- Catálogo con búsqueda y filtros por tipo, estado, capacidad y edificio (vista de cuadrícula o lista).
- Detalle de cada espacio: amenidades, políticas de uso, calendario con horarios libres/ocupados y espacios similares.
- Reserva de **hasta 5 fechas en una sola solicitud** (un folio por fecha) y selección de recursos adicionales (audio, cámara, laptop, etc.).
- "Mis reservas": historial, filtros y cancelación.
- Tres temas visuales (oscuro, claro y esmeralda).

**Para administración**
- Dashboard con resumen, solicitudes pendientes y estado de los espacios.
- Solicitudes: aprobar o rechazar, con los recursos solicitados a la vista.
- Gestión de espacios: crear, editar, eliminar y cambiar el estado (disponible / ocupado / mantenimiento).
- Reportes con gráficas: general, **por día** y **por periodo** (semana, quincena o mes), descargables en **PDF**
  e incluyendo una lista de preparación de recursos.
- Las reservas cuya fecha ya pasó cambian solas a "completada".

**Reglas de reserva (validadas en el servidor)**
Horario de 07:00 a 21:00 · duración máxima de 4 horas · al menos 1 hora de anticipación ·
sin traslapes · asistentes dentro de la capacidad del espacio.

## Tecnologías

| Capa | Herramientas |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic, SQLite |
| Seguridad | JWT (python-jose), contraseñas con bcrypt (passlib), control de roles |
| Frontend | HTML5, CSS3, JavaScript, Chart.js, jsPDF + AutoTable, Tabler Icons |

## Estructura

```
├── README.md
├── .gitignore
├── backend/
│   ├── main.py               # app FastAPI, CORS y registro de routers
│   ├── auth.py               # JWT, hash de contraseñas y permisos por rol
│   ├── seed.py               # datos de demostración (solo para una base nueva)
│   ├── crear_admin.py        # crea un usuario administrador
│   ├── cambiar_password.py   # cambia la contraseña de un usuario
│   ├── requirements.txt
│   ├── database/db.py        # conexión a SQLite
│   ├── models/models.py      # tablas (SQLAlchemy)
│   ├── schemas/schemas.py    # validación de datos de entrada y salida
│   └── routers/              # auth, espacios, reservas, reseñas y reportes
└── frontend/
    ├── index.html  catalogo.html  detalle.html  reserva.html
    ├── mis-reservas.html  login.html  registro.html  admin.html
    ├── js/                   # auth.js (sesión y llamadas a la API), temas.js
    └── img/                  # logo e imágenes de los espacios
```

## Instalación y ejecución

Requisitos: **Python 3.10 o superior** y Git.

### 1. Backend

```powershell
cd backend
python -m venv venv
venv\Scripts\Activate.ps1          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python seed.py                     # solo la primera vez: crea datos de demostración
python -m uvicorn main:app --reload
```

- API: http://127.0.0.1:8000 · Documentación interactiva (Swagger): http://127.0.0.1:8000/docs
- `seed.py` imprime **una sola vez** las contraseñas generadas del administrador y de los usuarios de ejemplo. Anótalas.
- Si PowerShell bloquea la activación del entorno: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 2. Frontend (en otra terminal)

```powershell
cd frontend
python -m http.server 5500
```

Abre http://localhost:5500. Usa el puerto **5500**: es el origen que el backend permite por CORS.

## Usuarios y roles

| Rol | Cómo se obtiene | Permisos |
|---|---|---|
| estudiante / docente / administrativo | Registro desde la web (`registro.html`) | Consultar, reservar y cancelar sus reservas |
| admin | Solo con `python crear_admin.py` (o el seed) | Todo lo anterior + panel de administración |

```powershell
python crear_admin.py          # crear otro administrador
python cambiar_password.py     # cambiar la contraseña de cualquier usuario
```

El registro público **no permite elegir el rol admin**.

## API (resumen)

| Método | Ruta | Acceso |
|---|---|---|
| POST | `/auth/registro`, `/auth/login` | Público |
| GET | `/espacios/`, `/espacios/{id}`, `/espacios/{id}/disponibilidad`, `/espacios/{id}/resenas` | Público |
| POST / PATCH / DELETE | `/espacios/`, `/espacios/{id}` | Admin |
| POST | `/reservas/` | Usuario autenticado |
| GET | `/reservas/mis-reservas`, `/reservas/{id}` | Dueño de la reserva o admin |
| GET | `/reservas/` | Admin |
| PATCH | `/reservas/{id}/estado` | Admin (cualquier estado) · usuario (solo cancelar la suya) |
| POST | `/resenas/` | Usuario con una reserva completada |
| GET | `/reportes/general`, `/reportes/dia`, `/reportes/periodo` | Admin |

## Seguridad

- Autenticación con **JWT** (8 h) y contraseñas con **bcrypt**; nunca se guardan en texto plano.
- La clave que firma los tokens se **genera aleatoriamente** en `backend/.secret_key` (o se toma de la variable de entorno `ESPACIOFA_SECRET_KEY`). No está en el código ni en el repositorio.
- Bloqueo temporal del login tras 5 intentos fallidos (por IP y correo).
- Roles verificados en el servidor; el rol de administrador no se puede elegir al registrarse.
- Validación de datos con Pydantic: contraseñas de 8 a 72 caracteres, rechazo de `<` y `>` en textos libres, límites de tamaño y reglas de reserva comprobadas también en el servidor.

## Configuración

- **Dirección de la API:** `API_BASE` al inicio de `frontend/js/auth.js` (por defecto `http://127.0.0.1:8000`).
- **CORS:** lista `allow_origins` en `backend/main.py`. Agrega ahí el dominio si lo publicas.
- **Imágenes de espacios:** `frontend/img/espacios/Nombre_del_Espacio.png` (por ejemplo `Aula_101.png`);
  si no existe, se usa la del edificio (`Edificio_ADM4.png`) y, si tampoco, un ícono.
- **Recursos adicionales:** se agregan como casillas en `reserva.html` y, opcionalmente, su nombre legible en
  `RECURSOS_ETIQUETAS` (`admin.html` y `mis-reservas.html`).

## Mejoras pendientes

- Notificaciones por correo al aprobar o rechazar una solicitud.
- Formulario para escribir reseñas (hoy el backend las acepta y el detalle las muestra).
- Subir las imágenes de los espacios desde el panel de gestión.
- Escapar todo el texto dinámico en las páginas públicas del frontend (ya está en el panel de administración).
- Pruebas automatizadas y despliegue (el backend necesitaría hosting y una base como PostgreSQL).

## Autor

**José Eliseo García Alvarez** — Ingeniería en Ciencias de la Computación, BUAP.
