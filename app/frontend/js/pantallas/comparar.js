// Comparar (RF-07). Usa /analisis/comparar (tipo=periodos y tipo=sucursales).
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, validarCampos, cargarComercios,
  cargarEstablecimientos, pref, fmtGs, fmtKwh, fmtPeriodo, nodoPct, nodoVarAbs, crearGrafico, destruirGraficos,
  NULO, mostrarError, vacio,
} from '../util.js';

// Paleta de gráficos de la identidad visual (azul eléctrico, verde azulado, gris).
const COLORES = ['#1b4fd6', '#0e7c86', '#b45309', '#6941c6', '#157347', '#98a2b3'];
// Tipografía, texto y cuadrícula de los gráficos según la identidad visual.
function estiloGraficos() {
  const C = window.Chart;
  if (!C) return;
  C.defaults.font.family = '"IBM Plex Sans", system-ui, sans-serif';
  C.defaults.color = '#475467';
  C.defaults.borderColor = '#eef1f5';
  C.defaults.plugins.legend.labels.boxWidth = 24;
  C.defaults.plugins.legend.labels.boxHeight = 8;
}

export async function render(raiz) {
  estiloGraficos();
  const comercios = await cargarComercios();
  const ests = await cargarEstablecimientos('');
  let modo = 'periodos';

  const tabPer = h('button', { type: 'button', role: 'tab', 'aria-selected': 'true', onclick: () => cambiar('periodos') }, 'Entre períodos');
  const tabSuc = h('button', { type: 'button', class: 'secundario', role: 'tab', 'aria-selected': 'false', onclick: () => cambiar('sucursales') }, 'Entre sucursales');
  const salida = h('div');
  const err = alertaError();

  /* Controles de períodos */
  const selEst = selector();
  const pa = entrada('month');
  const pb = entrada('month');
  llenarSelect(selEst, ests.map((e) => ({ valor: e.id, texto: `${e.comercio_nombre} / ${e.nombre}` })), { seleccionado: pref.get('cmp_est') || undefined });
  const btnPer = h('button', { type: 'submit' }, 'Comparar');
  const formPer = h('form', { class: 'panel filtros', novalidate: true, onsubmit: compararPeriodos },
    campo('Establecimiento', selEst), campo('Período A (base)', pa), campo('Período B (comparado)', pb), btnPer);

  /* Controles de sucursales */
  const selCom = selector();
  const pc = entrada('month');
  llenarSelect(selCom, comercios.map((c) => ({ valor: c.id, texto: c.nombre })), { seleccionado: pref.get('comercio') || undefined });
  const btnSuc = h('button', { type: 'submit' }, 'Comparar');
  const formSuc = h('form', { class: 'panel filtros', novalidate: true, onsubmit: compararSucursales, hidden: true },
    campo('Comercio', selCom), campo('Período', pc), btnSuc);

  function cambiar(m) {
    modo = m;
    formPer.hidden = m !== 'periodos'; formSuc.hidden = m !== 'sucursales';
    tabPer.setAttribute('aria-selected', String(m === 'periodos')); tabSuc.setAttribute('aria-selected', String(m === 'sucursales'));
    tabPer.classList.toggle('secundario', m !== 'periodos'); tabSuc.classList.toggle('secundario', m !== 'sucursales');
    vaciar(salida); mostrarError(err, ''); destruirGraficos();
  }

  async function compararPeriodos(ev) {
    ev.preventDefault();
    const msg = validarCampos(['Establecimiento', selEst.value], ['Período A', pa.value], ['Período B', pb.value]);
    if (msg) { mostrarError(err, msg); return; }
    pref.set('cmp_est', selEst.value);
    const r = await enviar(btnPer, err, () => api.get('/analisis/comparar', { tipo: 'periodos', establecimiento_id: selEst.value, periodo_a: pa.value, periodo_b: pb.value }));
    if (!r) return;
    vaciar(salida); destruirGraficos();
    salida.append(h('section', { class: 'panel' }, h('h2', null, `${fmtPeriodo(r.periodo_a)} frente a ${fmtPeriodo(r.periodo_b)}`),
      tabla([
        { titulo: 'Concepto', f: (f) => f.c },
        { titulo: fmtPeriodo(r.periodo_a), clase: 'num', f: (f) => f.a },
        { titulo: fmtPeriodo(r.periodo_b), clase: 'num', f: (f) => f.b },
        { titulo: 'Variación absoluta', clase: 'num', f: (f) => f.abs },
        { titulo: 'Variación %', clase: 'num', f: (f) => f.pct },
      ], [
        { c: 'Gasto', a: fmtGs(r.gasto_a), b: fmtGs(r.gasto_b), abs: nodoVarAbs(r.variacion_abs), pct: nodoPct(r.variacion_pct) },
        { c: 'Consumo', a: fmtKwh(r.consumo_a), b: fmtKwh(r.consumo_b), abs: r.consumo_a == null || r.consumo_b == null ? NULO : fmtKwh(Math.round((r.consumo_b - r.consumo_a) * 100) / 100), pct: nodoPct(r.variacion_consumo_pct) },
      ], { resumen: 'Comparación entre dos períodos' }),
      h('p', { class: 'nota' }, 'La variación porcentual se calcula respecto del período A. Si el período A no tiene gasto, no hay base de comparación y se muestra "—".')));
  }

  async function compararSucursales(ev) {
    ev.preventDefault();
    const msg = validarCampos(['Comercio', selCom.value], ['Período', pc.value]);
    if (msg) { mostrarError(err, msg); return; }
    pref.set('comercio', selCom.value);
    const filas = await enviar(btnSuc, err, () => api.get('/analisis/comparar', { tipo: 'sucursales', comercio_id: selCom.value, periodo: pc.value }));
    if (!filas) return;
    vaciar(salida); destruirGraficos();
    if (!filas.length) { salida.append(vacio('El comercio no tiene establecimientos para comparar.')); return; }
    salida.append(
      h('section', { class: 'panel' }, h('h2', null, 'Sucursales en ' + fmtPeriodo(pc.value)),
        tabla([
          { titulo: 'Sucursal', f: (f) => f.sucursal || f.nombre },
          { titulo: 'Gasto del período', clase: 'num', f: (f) => fmtGs(f.gasto_periodo) },
          { titulo: 'Gasto anterior', clase: 'num', f: (f) => fmtGs(f.gasto_anterior) },
          { titulo: 'Variación absoluta', clase: 'num', f: (f) => nodoVarAbs(f.variacion_abs) },
          { titulo: 'Variación %', clase: 'num', f: (f) => nodoPct(f.variacion_pct) },
          { titulo: 'Consumo', clase: 'num', f: (f) => fmtKwh(f.consumo_kwh) },
        ], filas, { resumen: 'Comparación entre sucursales' })),
      h('section', { class: 'panel' }, crearGrafico('Gasto por sucursal: mes anterior y período elegido', {
        type: 'bar',
        data: {
          labels: filas.map((f) => f.sucursal || f.nombre),
          datasets: [
            { label: 'Gasto anterior (Gs.)', data: filas.map((f) => f.gasto_anterior), backgroundColor: COLORES[5] },
            { label: 'Gasto del período (Gs.)', data: filas.map((f) => f.gasto_periodo), backgroundColor: COLORES[0] },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, title: { display: true, text: 'Gs.' } } } },
      }, 'Gráfico de barras agrupadas del gasto por sucursal')));
  }

  raiz.append(
    h('h1', null, 'Comparar'),
    h('p', { class: 'descripcion' }, 'Compara el gasto entre dos períodos de un establecimiento o entre las sucursales de un comercio.'),
    h('div', { class: 'acciones', role: 'tablist', 'aria-label': 'Tipo de comparación' }, tabPer, tabSuc),
    err, formPer, formSuc, salida);
}
