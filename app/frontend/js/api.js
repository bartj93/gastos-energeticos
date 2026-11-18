// Cliente de la API (ADR-004). Todas las llamadas pasan por aquí.

export class ApiError extends Error {
  constructor(estado, codigo, mensaje) {
    super(mensaje);
    this.estado = estado;
    this.codigo = codigo;
  }
}

// app.js registra aquí qué hacer cuando una llamada devuelve 401 (mostrar el inicio de sesión).
let alNoAutenticado = null;
export function registrarAlNoAutenticado(fn) { alNoAutenticado = fn; }

function armarUrl(ruta, params) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) {
    if (v !== undefined && v !== null && v !== '') q.set(k, v);
  }
  const s = q.toString();
  return '/api' + ruta + (s ? '?' + s : '');
}

async function pedir(metodo, ruta, { params, cuerpo } = {}) {
  let resp;
  try {
    resp = await fetch(armarUrl(ruta, params), {
      method: metodo,
      headers: cuerpo !== undefined ? { 'Content-Type': 'application/json' } : {},
      body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
    });
  } catch (e) {
    throw new ApiError(0, 'sin_conexion', 'No se pudo conectar con el servidor. Verifique que esté en ejecución.');
  }
  let datos = null;
  try { datos = await resp.json(); } catch (e) { /* respuesta sin JSON */ }
  if (resp.status === 401 && ruta !== '/sesion' && alNoAutenticado) alNoAutenticado();
  if (!resp.ok) {
    const codigo = (datos && datos.error) || 'error';
    const mensaje = (datos && datos.mensaje) || 'Ocurrió un error inesperado.';
    throw new ApiError(resp.status, codigo, mensaje);
  }
  return datos;
}

export const api = {
  get: (ruta, params) => pedir('GET', ruta, { params }),
  post: (ruta, cuerpo) => pedir('POST', ruta, { cuerpo }),
  put: (ruta, cuerpo) => pedir('PUT', ruta, { cuerpo }),
  del: (ruta) => pedir('DELETE', ruta),
  urlCsv: (params) => armarUrl('/reportes/csv', params),
};
