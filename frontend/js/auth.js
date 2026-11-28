/**
 * auth.js — Manejo de autenticación JWT
 * Incluir en todas las páginas: <script src="js/auth.js"></script>
 */

// Dirección de la API:
//  - Desarrollo: página en el puerto 5500 (python -m http.server / Live Server) o abierta como archivo
//    -> el backend está en http://127.0.0.1:8000
//  - Sitio publicado (o abierto desde el propio backend): la API está en el mismo dominio -> ruta relativa
const API_BASE = (["5500", "5501"].includes(location.port) || location.protocol === "file:")
  ? "http://127.0.0.1:8000"
  : "";
const TOKEN_KEY = "espaciofa_token";
const USER_KEY  = "espaciofa_user";

// ── Guardar y leer sesión ─────────────────────────────────────────────────────

function guardarSesion(token, usuario) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(usuario));
}

function obtenerToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function obtenerUsuario() {
  const data = localStorage.getItem(USER_KEY);
  return data ? JSON.parse(data) : null;
}

function cerrarSesion() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  window.location.href = "login.html";
}

function estaAutenticado() {
  return !!obtenerToken();
}

function esAdmin() {
  const user = obtenerUsuario();
  return user && user.rol === "admin";
}

// ── Proteger páginas ──────────────────────────────────────────────────────────

/**
 * Llama esto en páginas que requieren login.
 * Si no hay sesión, redirige a login.html.
 */
function requireAuth() {
  if (!estaAutenticado()) {
    window.location.href = "login.html";
  }
}

/**
 * Llama esto en páginas exclusivas de admin.
 */
function requireAdmin() {
  requireAuth();
  if (!esAdmin()) {
    window.location.href = "index.html";
  }
}

/**
 * Convierte el "detail" que manda FastAPI en un texto legible.
 * Los errores de validación (422) llegan como lista de objetos.
 */
function mensajeDeError(detail) {
  if (!detail) return "";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map(d => String(d.msg || "").replace(/^Value error,\s*/, ""))
      .filter(Boolean)
      .join(". ");
  }
  return "";
}

// ── Llamadas a la API ─────────────────────────────────────────────────────────

/**
 * Fetch con token JWT incluido automáticamente.
 * Uso: await apiFetch("/espacios/") 
 */
async function apiFetch(endpoint, options = {}) {
  const token = obtenerToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { "Authorization": `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  // Si el token expiró o es inválido, cerrar sesión
  if (response.status === 401) {
    cerrarSesion();
    return null;
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(mensajeDeError(error.detail) || `Error ${response.status}`);
  }

  // 204 No Content no tiene body
  if (response.status === 204) return null;

  return response.json();
}

// ── Endpoints principales ─────────────────────────────────────────────────────

const API = {
  // Auth
  login: (correo, password) =>
    apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ correo, password }),
    }),

  registro: (datos) =>
    apiFetch("/auth/registro", {
      method: "POST",
      body: JSON.stringify(datos),
    }),

  // Espacios
  getEspacios: (filtros = {}) => {
    const params = new URLSearchParams(filtros).toString();
    return apiFetch(`/espacios/${params ? "?" + params : ""}`);
  },

  getEspacio: (id) => apiFetch(`/espacios/${id}`),

  getDisponibilidad: (id, fecha) =>
    apiFetch(`/espacios/${id}/disponibilidad?fecha=${fecha}`),

  getResenas: (id) => apiFetch(`/espacios/${id}/resenas`),

  // Reservas
  crearReserva: (datos) =>
    apiFetch("/reservas/", {
      method: "POST",
      body: JSON.stringify(datos),
    }),

  misReservas: (estado = "") =>
    apiFetch(`/reservas/mis-reservas${estado ? "?estado=" + estado : ""}`),

  todasReservas: (filtros = {}) => {
    const params = new URLSearchParams(filtros).toString();
    return apiFetch(`/reservas/${params ? "?" + params : ""}`);
  },

  actualizarEstadoReserva: (id, estado) =>
    apiFetch(`/reservas/${id}/estado`, {
      method: "PATCH",
      body: JSON.stringify({ estado }),
    }),

  // Reportes
  reporteGeneral: () => apiFetch("/reportes/general"),
  reporteDia: (fecha) => apiFetch(`/reportes/dia?fecha=${fecha}`),
  reportePeriodo: (inicio, fin) => apiFetch(`/reportes/periodo?inicio=${inicio}&fin=${fin}`),
};

// ── Actualizar navbar con datos del usuario ───────────────────────────────────

/**
 * Inyecta el nombre del usuario y botón de cerrar sesión en el navbar.
 * El navbar debe tener un elemento con id="navbar-usuario"
 */
function inicializarNavbar() {
  const contenedor = document.getElementById("navbar-usuario");
  if (!contenedor) return;

  const usuario = obtenerUsuario();
  if (!usuario) {
    contenedor.innerHTML = `
      <a href="login.html" class="btn-outline">Iniciar sesión</a>
      <a href="login.html" class="btn-primary">Reservar ahora</a>
    `;
    return;
  }

  const iniciales = usuario.nombre.split(" ").map(n => n[0]).join("").slice(0, 2).toUpperCase();
  contenedor.innerHTML = `
    <div style="display:flex; gap:8px; align-items:center;">
      ${esAdmin() ? '<a href="admin.html" class="btn-outline" style="font-size:12px;">Panel admin</a>' : ""}
      <div style="width:28px; height:28px; border-radius:50%; background:#E6F1FB;
           display:flex; align-items:center; justify-content:center;
           font-size:11px; font-weight:500; color:#185FA5;">${iniciales}</div>
      <span style="font-size:13px; color:var(--color-text-primary);">${usuario.nombre.split(" ")[0]}</span>
      <button onclick="cerrarSesion()" class="btn-outline" style="font-size:12px; padding:5px 10px;">
        Salir
      </button>
    </div>
  `;
}
