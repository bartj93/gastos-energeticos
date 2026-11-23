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
  /* ----- Presupuesto base (por defecto) del establecimiento ----- */
  const baseActual = h('p', { class: 'nota', role: 'status' });
  const baseMonto = entrada('text', { inputmode: 'numeric' });
  const baseErr = alertaError();
  const baseGuardar = h('button', { type: 'submit' }, 'Guardar presupuesto base');
  const baseQuitar = h('button', { type: 'button', class: 'secundario', onclick: () => cambiarBase(null, baseQuitar) }, 'Quitar presupuesto base');
  function mostrarBase() {
    vaciar(baseActual);
    const e = activos.find((x) => String(x.id) === sel.value);
    const v = e ? e.presupuesto_mensual : null;
    baseActual.append('Presupuesto base actual: ' + (v === null || v === undefined ? 'Sin presupuesto base' : fmtGs(v)));
    baseQuitar.disabled = v === null || v === undefined;
    baseMonto.value = '';
  }
  async function cambiarBase(valor, boton) {
    if (!sel.value) { mostrarError(baseErr, 'No hay un establecimiento seleccionado.'); return; }
    const ok = await enviar(boton, baseErr, async () => {
      const r = await api.put('/establecimientos/' + sel.value, { presupuesto_mensual: valor });
      const e = activos.find((x) => String(x.id) === sel.value);
      if (e) e.presupuesto_mensual = r && 'presupuesto_mensual' in r ? r.presupuesto_mensual : valor;
      return true;
    });
    if (ok) { aviso(valor === null ? 'Presupuesto base quitado.' : 'Presupuesto base guardado.'); mostrarBase(); await mostrarVigente(); }
  }
  function guardarBase(ev) {
    ev.preventDefault();
    const m = baseMonto.value.trim().replace(/\./g, '');
    const msg = validarCampos(['Presupuesto base', m]) || (esEnteroPositivo(m) ? '' : 'El presupuesto base debe ser un número entero mayor que cero, en guaraníes.');
    if (msg) { mostrarError(baseErr, msg); return; }
    cambiarBase(Number(m), baseGuardar);
  }

  const refrescar = () => { mostrarBase(); return Promise.all([mostrarVigente(), listar()]); };
  sel.addEventListener('change', () => { pref.set('pre_est', sel.value); mostrarError(baseErr, ''); refrescar(); });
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
    h('div', { class: 'panel' }, campo('Establecimiento', sel)),
    h('form', { class: 'panel', novalidate: true, onsubmit: guardarBase, 'aria-labelledby': 'tit-base' },
      h('h2', { id: 'tit-base' }, 'Presupuesto base del establecimiento'), baseErr, baseActual,
      campo('Nuevo presupuesto base (Gs.)', baseMonto, 'Se usa en los meses que no tienen un presupuesto propio.'),
      h('div', { class: 'acciones' }, baseGuardar, baseQuitar)),
    h('form', { class: 'panel', novalidate: true, onsubmit: guardar, 'aria-labelledby': 'tit-pre' },
      h('h2', { id: 'tit-pre' }, 'Presupuesto de un mes en particular'), err,
      campo('Período', periodo), vigente, campo('Monto del presupuesto (Gs.)', monto, 'Reemplaza el valor del período si ya existía.'), btn),
    h('section', { class: 'panel' }, h('h2', null, 'Presupuestos definidos'), lista));
  await refrescar();
}
