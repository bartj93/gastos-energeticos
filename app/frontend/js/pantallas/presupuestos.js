// Presupuestos (RF-08). Usa /establecimientos y /presupuestos.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio, cargando,
  validarCampos, esEnteroPositivo, cargarEstablecimientos, pref, hoyISO, fmtGs, fmtPeriodo, mostrarError,
} from '../util.js';

export async function render(raiz) {
  const activos = await cargarEstablecimientos('');
  const sel = selector();
  const periodo = entrada('month', { value: hoyISO().slice(0, 7) });
  const monto = entrada('text', { inputmode: 'numeric' });
  const err = alertaError();
  const btn = h('button', { type: 'submit' }, 'Guardar presupuesto');
  const vigente = h('div', { class: 'nota', role: 'status' });
  const lista = h('div');
  llenarSelect(sel, activos.map((e) => ({ valor: e.id, texto: `${e.comercio_nombre} / ${e.nombre}` })), { seleccionado: pref.get('pre_est') || undefined });

  async function mostrarVigente() {
    vaciar(vigente);
    if (!sel.value || !periodo.value) return;
    try {
      const p = await api.get('/presupuestos', { establecimiento_id: sel.value, periodo: periodo.value });
      const origen = p.origen === 'periodo' ? 'definido para este período' : p.origen === 'defecto' ? 'tomado del presupuesto por defecto del establecimiento' : null;
      vigente.append(p.presupuesto_vigente === null
        ? `Presupuesto vigente de ${fmtPeriodo(periodo.value)}: sin presupuesto definido. No se evaluará la alerta por presupuesto.`
        : `Presupuesto vigente de ${fmtPeriodo(periodo.value)}: ${fmtGs(p.presupuesto_vigente)} (${origen}).`);
    } catch (e) { vigente.append(e.message); }
  }
  async function listar() {
    vaciar(lista);
    if (!sel.value) { lista.append(vacio('No hay establecimientos activos.')); return; }
    lista.append(cargando());
    try {
      const filas = await api.get('/presupuestos', { establecimiento_id: sel.value });
      vaciar(lista);
      lista.append(filas.length ? tabla([
        { titulo: 'Período', f: (f) => fmtPeriodo(f.periodo) },
        { titulo: 'Monto', clase: 'num', f: (f) => fmtGs(f.monto) },
      ], filas, { resumen: 'Presupuestos definidos por período' }) : vacio('Este establecimiento no tiene presupuestos definidos por período.'));
    } catch (e) { vaciar(lista); lista.append(h('div', { class: 'error-form', role: 'alert' }, e.message)); }
  }
  const refrescar = () => Promise.all([mostrarVigente(), listar()]);
  sel.addEventListener('change', () => { pref.set('pre_est', sel.value); refrescar(); });
  periodo.addEventListener('change', mostrarVigente);

  async function guardar(ev) {
    ev.preventDefault();
    let msg = validarCampos(['Establecimiento', sel.value], ['Período', periodo.value], ['Monto', monto.value]);
    const m = monto.value.trim().replace(/\./g, '');
    if (!msg && !esEnteroPositivo(m)) msg = 'El monto debe ser un número entero mayor que cero, en guaraníes.';
    if (msg) { mostrarError(err, msg); return; }
    const ok = await enviar(btn, err, async () => {
      await api.put('/presupuestos', { establecimiento_id: Number(sel.value), periodo: periodo.value, monto: Number(m) });
      return true;
    });
    if (ok) { aviso('Presupuesto guardado.'); monto.value = ''; await refrescar(); }
  }

  raiz.append(
    h('h1', null, 'Presupuestos'),
    h('p', { class: 'descripcion' }, 'El presupuesto de un período tiene prioridad; si no existe, se usa el presupuesto mensual por defecto del establecimiento.'),
    h('form', { class: 'panel', novalidate: true, onsubmit: guardar, 'aria-labelledby': 'tit-pre' },
      h('h2', { id: 'tit-pre' }, 'Definir presupuesto de un período'), err,
      campo('Establecimiento', sel), campo('Período', periodo), vigente, campo('Monto del presupuesto (Gs.)', monto, 'Reemplaza el valor del período si ya existía.'), btn),
    h('section', { class: 'panel' }, h('h2', null, 'Presupuestos definidos'), lista));
  await refrescar();
}
