// Utilidades compartidas: DOM, formatos, formularios, selectores y gráficos.
import { api } from './api.js';

/* ---------- DOM ---------- */
// h('div', {class:'x', onclick: fn}, hijo1, 'texto', ...)
export function h(tag, attrs, ...hijos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'value') el.value = v;
    else if (v === true) el.setAttribute(k, '');
    else el.setAttribute(k, v);
  }
  agregar(el, hijos);
  return el;
}
function agregar(el, hijos) {
  for (const hijo of hijos.flat(Infinity)) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    el.append(hijo.nodeType ? hijo : document.createTextNode(String(hijo)));
  }
}
export function vaciar(el) { while (el.firstChild) el.firstChild.remove(); }

/* ---------- Formatos ---------- */
const nfEntero = new Intl.NumberFormat('es-PY', { maximumFractionDigits: 0 });
const nfDec = new Intl.NumberFormat('es-PY', { minimumFractionDigits: 0, maximumFractionDigits: 2 });
const nfPct = new Intl.NumberFormat('es-PY', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const MESES = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
export const NULO = '—';

export const nulo = (v) => v === null || v === undefined;
export const fmtGs = (v) => nulo(v) ? NULO : 'Gs. ' + nfEntero.format(v);
export const fmtKwh = (v) => nulo(v) ? NULO : nfDec.format(v) + ' kWh';
export const fmtNum = (v) => nulo(v) ? NULO : nfDec.format(v);
export function fmtPeriodo(p) {
  if (!p) return NULO;
  const [a, m] = p.split('-');
  return MESES[Number(m) - 1] + ' ' + a;
}
export function fmtFecha(f) {
  if (!f) return NULO;
  const [a, m, d] = f.slice(0, 10).split('-');
  return `${d}/${m}/${a}`;
}
export function fmtFechaHora(f) {
  if (!f) return NULO;
  return fmtFecha(f) + ' ' + f.slice(11, 16);
}
// Nodo con porcentaje, signo, color y texto (no solo color).
export function nodoPct(v, { conTexto = true } = {}) {
  if (nulo(v)) return h('span', { class: 'pct neutro' }, NULO);
  const signo = v > 0 ? '+' : '';
  const clase = v > 0 ? 'sube' : v < 0 ? 'baja' : 'neutro';
  const icono = v > 0 ? '▲ ' : v < 0 ? '▼ ' : '';
  const texto = v > 0 ? ' (aumento)' : v < 0 ? ' (disminución)' : ' (sin cambio)';
  return h('span', { class: 'pct ' + clase }, icono + signo + nfPct.format(v) + ' %', conTexto ? h('span', { class: 'solo-lectores' }, texto) : null);
}
export function nodoVarAbs(v) {
  if (nulo(v)) return NULO;
  return (v > 0 ? '+' : '') + fmtGs(v);
}
export function hoyISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
export function periodoDeFecha(f) { return f.slice(0, 7); }

/* ---------- Preferencias (localStorage con respaldo) ---------- */
export const pref = {
  get(k) { try { return localStorage.getItem('ge_' + k); } catch (e) { return null; } },
  set(k, v) { try { if (v === null || v === '') localStorage.removeItem('ge_' + k); else localStorage.setItem('ge_' + k, v); } catch (e) { /* sin almacenamiento */ } },
};

/* ---------- Avisos, carga y errores ---------- */
let temporizador;
export function aviso(texto) {
  const el = document.getElementById('aviso');
  el.textContent = texto;
  el.classList.add('visible');
  clearTimeout(temporizador);
  temporizador = setTimeout(() => el.classList.remove('visible'), 4000);
}
export function cargando(texto = 'Cargando…') {
  return h('p', { class: 'cargando', role: 'status' }, texto);
}
export function alertaError() {
  return h('div', { class: 'error-form', role: 'alert', hidden: true });
}
export function mostrarError(el, msg) {
  el.textContent = msg;
  el.hidden = !msg;
}
export function vacio(texto) { return h('p', { class: 'vacio' }, texto); }

// Ejecuta una acción de envío: deshabilita el botón, muestra errores de la API en `alerta`.
export async function enviar(boton, alerta, accion) {
  const textoOriginal = boton ? boton.textContent : '';
  if (boton) { boton.disabled = true; boton.textContent = 'Guardando…'; }
  mostrarError(alerta, '');
  try {
    return await accion();
  } catch (e) {
    mostrarError(alerta, e.message || 'Ocurrió un error inesperado.');
    alerta.scrollIntoView({ block: 'nearest' });
    return undefined;
  } finally {
    if (boton) { boton.disabled = false; boton.textContent = textoOriginal; }
  }
}

/* ---------- Formularios ---------- */
let contadorId = 0;
export const nuevoId = (p = 'f') => `${p}${++contadorId}`;

// Campo con etiqueta y ayuda opcional. `control` es un elemento ya creado.
export function campo(etiqueta, control, ayuda) {
  if (!control.id) control.id = nuevoId();
  const ayudaId = ayuda ? control.id + '-ayuda' : null;
  if (ayudaId) control.setAttribute('aria-describedby', ayudaId);
  return h('div', { class: 'campo' },
    h('label', { for: control.id }, etiqueta),
    control,
    ayuda ? h('small', { id: ayudaId, class: 'ayuda' }, ayuda) : null);
}
export const entrada = (tipo, attrs = {}) => h('input', { type: tipo, ...attrs });
export function selector(attrs = {}) { return h('select', attrs); }

// Rellena un <select> con items {valor, texto}.
export function llenarSelect(sel, items, { vacio: textoVacio, seleccionado } = {}) {
  const previo = seleccionado !== undefined ? String(seleccionado) : sel.value;
  vaciar(sel);
  if (textoVacio !== undefined) sel.append(h('option', { value: '' }, textoVacio));
  for (const it of items) sel.append(h('option', { value: String(it.valor) }, it.texto));
  if (previo && [...sel.options].some((o) => o.value === previo)) sel.value = previo;
}

// Validación del navegador de campos obligatorios; devuelve mensaje o ''.
export function validarCampos(...pares) {
  for (const [etiqueta, valor] of pares) {
    if (valor === null || valor === undefined || String(valor).trim() === '') return `El campo "${etiqueta}" es obligatorio.`;
  }
  return '';
}
export function esEnteroPositivo(texto) { return /^\d+$/.test(String(texto).trim()) && Number(texto) > 0; }
export function esNumeroNoNegativo(texto) {
  const t = String(texto).trim().replace(',', '.');
  return t !== '' && !isNaN(Number(t)) && Number(t) >= 0;
}
export const aNumero = (texto) => Number(String(texto).trim().replace(',', '.'));

/* ---------- Tablas ---------- */
// columnas: [{titulo, f: (fila) => nodo|texto, clase}]
export function tabla(columnas, filas, { pie, resumen } = {}) {
  const t = h('table', null,
    resumen ? h('caption', { class: 'solo-lectores' }, resumen) : null,
    h('thead', null, h('tr', null, columnas.map((c) => h('th', { scope: 'col', class: c.clase }, c.titulo)))),
    h('tbody', null, filas.map((fila) => h('tr', { class: fila._clase }, columnas.map((c) => h('td', { class: c.clase, 'data-titulo': c.titulo }, c.f(fila)))))),
    pie ? h('tfoot', null, pie) : null);
  return h('div', { class: 'tabla-contenedor', tabindex: '0', role: 'region', 'aria-label': resumen || 'Tabla de datos' }, t);
}

/* ---------- Selectores de comercio / establecimiento ---------- */
export async function cargarComercios(inactivos = false) {
  return api.get('/comercios', inactivos ? { incluir_inactivos: 1 } : {});
}
export async function cargarEstablecimientos(comercioId, inactivos = false) {
  const p = {};
  if (comercioId) p.comercio_id = comercioId;
  if (inactivos) p.incluir_inactivos = 1;
  return api.get('/establecimientos', p);
}
export const textoEst = (e) => e.nombre;

// Crea un par de selectores encadenados comercio -> establecimiento. Devuelve
// {selComercio, selEst, cargar(), campos}. `opciones.comercioVacio` agrega la opción "Todos".
export function parSelectores({ comercioVacio, estVacio, claveMemoria = 'sel', onCambio } = {}) {
  const selComercio = selector({ id: nuevoId('c') });
  const selEst = selector({ id: nuevoId('e') });
  const par = { selComercio, selEst, comercios: [], establecimientos: [] };
  async function cargarEst() {
    const comercioId = selComercio.value;
    par.establecimientos = comercioId || !comercioVacio ? await cargarEstablecimientos(comercioId) : await cargarEstablecimientos('');
    llenarSelect(selEst, par.establecimientos.map((e) => ({ valor: e.id, texto: e.nombre })), { vacio: estVacio, seleccionado: pref.get(claveMemoria + '_est') || undefined });
  }
  par.cargar = async () => {
    par.comercios = await cargarComercios();
    llenarSelect(selComercio, par.comercios.map((c) => ({ valor: c.id, texto: c.nombre })), { vacio: comercioVacio, seleccionado: pref.get('comercio') || undefined });
    await cargarEst();
  };
  selComercio.addEventListener('change', async () => {
    pref.set('comercio', selComercio.value);
    pref.set(claveMemoria + '_est', '');
    await cargarEst();
    pref.set(claveMemoria + '_est', selEst.value);
    if (onCambio) onCambio();
  });
  selEst.addEventListener('change', () => {
    pref.set(claveMemoria + '_est', selEst.value);
    if (onCambio) onCambio();
  });
  par.campoComercio = campo('Comercio', selComercio);
  par.campoEst = campo('Establecimiento', selEst);
  return par;
}

/* ---------- Gráficos ---------- */
const graficos = [];
export function destruirGraficos() { while (graficos.length) graficos.pop().destroy(); }
export function graficoDisponible() { return typeof window.Chart === 'function'; }
// Devuelve un contenedor con el canvas o un aviso si Chart.js no cargó.
export function crearGrafico(titulo, config, descripcion) {
  const caja = h('figure', { class: 'grafico' }, h('figcaption', null, titulo));
  if (!graficoDisponible()) {
    caja.append(h('p', { class: 'aviso-grafico' }, 'No se pudo cargar la biblioteca de gráficos (se requiere conexión a internet). Los mismos datos están en la tabla.'));
    return caja;
  }
  const canvas = h('canvas', { role: 'img', 'aria-label': descripcion || titulo });
  caja.append(h('div', { class: 'grafico-lienzo' }, canvas));
  graficos.push(new window.Chart(canvas, config));
  return caja;
}
export const COLORES = ['#1f6feb', '#d9822b', '#2e8b57', '#8e44ad', '#c0392b', '#16a0a0'];
