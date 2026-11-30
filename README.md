# EspacioFA — Sistema de reserva de espacios

Aplicación web para consultar la disponibilidad y reservar los espacios de una facultad
(salones, salas de juntas, auditorios y laboratorios), con un panel de administración para
aprobar solicitudes, gestionar los espacios y generar reportes en PDF.

Proyecto académico desarrollado de forma individual: API REST en **Python / FastAPI** y
frontend en **HTML, CSS y JavaScript** puro (sin frameworks).

> **Demo en vivo:** https://espaciofa.onrender.com
> El servidor gratuito se duerme tras 15 minutos sin visitas: la primera carga puede tardar cerca de un minuto
> pero los registros se conservan en PostgreSQL, independientemente del almacenamiento temporal de Render.

## Capturas

| Catálogo | Reserva con varias fechas |
|---|---|
| ![Catálogo de espacios](docs/catalogo.png) | ![Formulario de reserva](docs/reserva.png) |
| **Panel de administración** | **Reporte en PDF** |
| ![Panel de administración](docs/admin.png) | ![Reporte en PDF](docs/reporte-pdf.png) |

## Características

**Para quien reserva**
- Registro de usuarios e inicio de sesión.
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
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Base de datos | PostgreSQL (Neon), psycopg2-binary; SQLite opcional para desarrollo local |
| Despliegue | Render, GitHub |
| Seguridad | JWT (python-jose), contraseñas con bcrypt (passlib), control de roles |
| Frontend | HTML5, CSS3, JavaScript, Chart.js, jsPDF + AutoTable, Tabler Icons |

## Estructura

```
├── README.md
├── .gitignore
├── render.yaml              # configuración del despliegue
├── docs/                    # capturas de pantalla
├── backend/
│   ├── main.py               # app FastAPI, CORS y registro de routers
│   ├── auth.py               # JWT, hash de contraseñas y permisos por rol
│   ├── seed.py               # datos de demostración (solo para una base nueva)
│   ├── crear_admin.py        # crea un usuario administrador
│   ├── cambiar_password.py   # cambia la contraseña de un usuario
│   ├── requirements.txt
│   ├── database/db.py        # conexión a PostgreSQL o SQLite local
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

Requisitos: **Python 3.11** (versión configurada en Render: 3.11.9), Git y una instancia PostgreSQL para trabajar con datos persistentes.

### 1. Backend

```powershell
cd backend
python -m venv venv
venv\Scripts\Activate.ps1          # Linux/macOS: source venv/bin/activate
python -m pip install -r requirements.txt
```

Configura una base PostgreSQL de desarrollo. En PowerShell, introduce su URL sin mostrarla en pantalla:

```powershell
$env:DATABASE_URL = [System.Net.NetworkCredential]::new("", (Read-Host "DATABASE_URL" -AsSecureString)).Password
```

En Linux/macOS (Bash): `read -rs DATABASE_URL; export DATABASE_URL`.

La URL tiene el formato `postgresql://usuario:contraseña@servidor/base?sslmode=require`. No publiques las credenciales. Si omites la variable, el código utiliza SQLite local; esta alternativa no debe usarse en Render.

Para inicializar una base de desarrollo vacía con datos de ejemplo:

```powershell
python seed.py                     # solo la primera vez: crea datos de demostración
python -m uvicorn main:app --reload
```

- API: http://127.0.0.1:8000 · Documentación interactiva (Swagger): http://127.0.0.1:8000/docs
- `seed.py` imprime **una sola vez** las contraseñas generadas del administrador y de los usuarios de ejemplo. Anótalas.
- Si PowerShell bloquea la activación del entorno, puedes usar directamente `venv\Scripts\python.exe` en lugar de `python`.

### 2. Frontend (en otra terminal)

```powershell
cd frontend
python -m http.server 5500
```

Abre http://localhost:5500. Usa el puerto **5500**: es el origen que el backend permite por CORS.

### Todo en un solo servidor (opcional)

Si existe la carpeta `frontend` junto a `backend`, el propio backend la publica. Basta con:

```powershell
cd backend
python -m uvicorn main:app --reload
```

y abrir http://127.0.0.1:8000 (sin segundo servidor ni puerto 5500). La dirección de la API se detecta sola.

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

### Cambiar una contraseña en PostgreSQL

Desde `backend/`, configura `DATABASE_URL` en la terminal con la URL de la base que deseas administrar (para producción, la misma base y rama de Neon que usa Render). Ejecuta:

```powershell
python cambiar_password.py
```

Introduce el correo del usuario y la nueva contraseña dos veces. El cambio se guarda directamente en la base remota; no requiere un commit ni un nuevo despliegue. Verifica que estás apuntando a la base correcta antes de modificar usuarios. Al terminar, elimina la variable temporal con `Remove-Item Env:DATABASE_URL` (en Bash: `unset DATABASE_URL`).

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
- La clave que firma los tokens se **genera aleatoriamente** en `backend/.secret_key` (o se toma de la variable de entorno `ESPACIOFA_SECRET_KEY`). En producción debe configurarse como variable de entorno y nunca publicarse en el repositorio. Si una clave se expuso anteriormente, debe rotarse.
- Bloqueo temporal del login tras 5 intentos fallidos (por IP y correo).
- Roles verificados en el servidor; el rol de administrador no se puede elegir al registrarse.
- Validación de datos con Pydantic: contraseñas de al menos 8 caracteres (límite de bcrypt: 72 bytes), rechazo de `<` y `>` en textos libres, límites de tamaño y reglas de reserva comprobadas también en el servidor.

## Arquitectura y persistencia

```mermaid
flowchart LR
    U[Usuario / navegador] --> F[Render: frontend y API FastAPI]
    F --> S[SQLAlchemy + psycopg2]
    S --> P[(PostgreSQL en Neon)]
    G[GitHub] -->|Despliegue| F
```

Render aloja la aplicación y Neon aloja la base de datos. La aplicación obtiene la conexión mediante `DATABASE_URL`. SQLAlchemy verifica las conexiones antes de reutilizarlas (`pool_pre_ping`) y recicla conexiones antiguas (`pool_recycle=300`).

El servicio gratuito de Render puede suspenderse tras 15 minutos sin actividad; la primera visita posterior puede tardar en cargar. Los datos guardados en PostgreSQL no dependen del disco local de Render y se conservan al reiniciar o desplegar la aplicación, mientras la base remota siga disponible.

## Publicar en internet (Render + Neon)

### 1. Base de datos

1. Crear un proyecto en [Neon](https://console.neon.tech/).
2. Seleccionar **Connect** y copiar la cadena de conexión de PostgreSQL.
3. Guardarla como `DATABASE_URL` en las variables de entorno del servicio web de Render.

### 2. Servicio web

Para un servicio nuevo, utilizar **New → Blueprint** en [Render](https://dashboard.render.com/) y seleccionar el repositorio. El archivo `render.yaml` define la configuración. Para un servicio existente, revisar **Settings** y **Environment**, sin crear otro servicio.

| Parámetro | Valor |
|---|---|
| Runtime | Python |
| Root Directory | Raíz del repositorio (campo vacío) |
| Build Command | `pip install -r backend/requirements.txt` |
| Start Command | `cd backend && python -m uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"` |
| Health Check Path | `/health` |

Configurar `DATABASE_URL`, `ESPACIOFA_SECRET_KEY`, `ESPACIOFA_AUTO_SEED` y, si se desean datos de demostración, `ESPACIOFA_ADMIN_PASSWORD` y `ESPACIOFA_DEMO_PASSWORD`. El Blueprint genera una clave secreta automáticamente. El backend crea las tablas al arrancar; la siembra automática solo se activa con `ESPACIOFA_AUTO_SEED=1` y no sustituye una migración de datos existentes.

### 3. Actualizaciones desde GitHub

```bash
git status
git add README.md
git commit -m "Actualizar documentacion de PostgreSQL y Render"
git push origin main
```

Para cambios de código, añadir también los archivos correspondientes. Render despliega automáticamente si Auto-Deploy está habilitado; de lo contrario, usar **Manual Deploy → Deploy latest commit**.

### 4. Verificación

- Consultar `/health` y `/docs` en la aplicación publicada.
- Registrar un usuario de prueba y comprobar su existencia en **Tables** de Neon.
- Reiniciar o desplegar nuevamente el servicio y verificar que el usuario puede iniciar sesión.
- Revisar los logs ante errores de conexión. Si se añadió el diagnóstico del motor, debe mostrar `Base de datos utilizada: postgresql`.

**Migración:** crear las tablas en PostgreSQL no transfiere automáticamente los registros históricos de SQLite. Si se necesitan, conservar un respaldo y realizar una migración explícita. No ejecutar la siembra manual sobre una base de producción con datos reales.

## Configuración

Variables de entorno del backend:

| Variable | Para qué sirve |
|---|---|
| `DATABASE_URL` | URL de PostgreSQL; necesaria en producción. Sin ella se utiliza SQLite local |
| `PYTHON_VERSION` | Versión de Python en Render (3.11.9) |
| `ESPACIOFA_SECRET_KEY` | Clave que firma los tokens (si no existe, se genera en `backend/.secret_key`) |
| `ESPACIOFA_AUTO_SEED` | `1` = si la base está vacía, cargar datos de demostración al arrancar |
| `ESPACIOFA_ADMIN_PASSWORD`, `ESPACIOFA_DEMO_PASSWORD` | Contraseñas que usa la siembra (si no existen, se generan al azar) |
| `ESPACIOFA_ORIGINS` | Orígenes CORS extra, separados por comas |
| `ESPACIOFA_FRONTEND_DIR` | Carpeta del frontend si no está junto a `backend` |

- **Dirección de la API:** `API_BASE` al inicio de `frontend/js/auth.js`. En el puerto 5500 apunta a `http://127.0.0.1:8000`; en cualquier otro caso usa el mismo dominio.
- **CORS:** lista en `backend/main.py` (más la variable `ESPACIOFA_ORIGINS`).
- **Imágenes de espacios:** `frontend/img/espacios/Nombre_del_Espacio.png` (por ejemplo `Aula_101.png`);
  si no existe, se usa la del edificio (`Edificio_ADM4.png`) y, si tampoco, un ícono.
- **Recursos adicionales:** se agregan como casillas en `reserva.html` y, opcionalmente, su nombre legible en
  `RECURSOS_ETIQUETAS` (`admin.html` y `mis-reservas.html`).

### Archivos que no deben publicarse

Verificar que `.gitignore` (sin guion bajo inicial) excluya al menos:

```gitignore
.env
.env.*
!.env.example
.secret_key
*.db
*.sqlite
*.sqlite3
__pycache__/
venv/
```

Si estos archivos ya estaban rastreados, retirarlos del índice de Git y rotar las credenciales expuestas. Ignorarlos no elimina versiones anteriores del historial.

## Mejoras pendientes

- Notificaciones por correo al aprobar o rechazar una solicitud.
- Formulario para escribir reseñas (hoy el backend las acepta y el detalle las muestra).
- Subir las imágenes de los espacios desde el panel de gestión.
- Escapar todo el texto dinámico en las páginas públicas del frontend (ya está en el panel de administración).
- Pruebas automatizadas de la API, integración con PostgreSQL y verificación de persistencia tras despliegues.

## Autor

**José Eliseo García Alvarez** — Ingeniería en Ciencias de la Computación, BUAP.
