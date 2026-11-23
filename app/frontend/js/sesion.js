// Estado de la sesión (ADR-006): usuario, rol y comercio. Lo llena app.js con GET/POST /api/sesion.
export const sesion = { usuario: null, rol: 'ADMIN', comercio_id: null, comercio_nombre: null };

export function guardarSesion(s) {
  const d = s || {};
  sesion.usuario = d.usuario || null;
  sesion.rol = d.rol === 'DUENO' ? 'DUENO' : 'ADMIN'; // sin rol (backend antiguo o sin login): ADMIN
  sesion.comercio_id = d.comercio_id ?? null;
  sesion.comercio_nombre = d.comercio_nombre ?? null;
}
export const esAdmin = () => sesion.rol === 'ADMIN';
export const esDueno = () => sesion.rol === 'DUENO';
