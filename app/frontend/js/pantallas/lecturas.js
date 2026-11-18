// Lecturas (RF-03, RF-05). Usa /establecimientos, /medidores y /lecturas.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio, cargando,
  validarCampos, esNumeroNoNegativo, aNumero, cargarEstablecimientos, pref, hoyISO,
  fmtKwh, fmtFecha, fmtPeriodo, NULO, nulo, mostrarError,
} from '../util.js';

export async function render(raiz) {
  const ests = await cargarEstablecimientos('', true);
  const medidores = await api.get('/medidores', { incluir_inactivos: 1 });
  const nombreEst = new Map(ests.map((e) => [e.id, e.nombre]));
  const activosEst = new Set(ests.filter((e) => e.activo).map((e) => e.id));
  const selMed = selector();
  // Para registrar solo se aceptan medidores activos de establecimientos activos.
  const disponibles = medidores.filter((m) => m.activo && activosEst.has(m.establecimiento_id));
  llenarSelect(selMed, medidores.map((m) => ({ valor: m.id, texto: `${m.codigo} (${nombreEst.get(m.establecimiento_id) || '?'})${m.activo ? '' : ' - inactivo'}` })),
    { seleccionado: pref.get('lec_med') || undefined });
  const fecha = entrada('date', { value: hoyISO() });
  const valor = entrada('text', { inputmode: 'decimal' });
  const reinicio = h('input', { type: 'checkbox', id: 'chk-reinicio' });
  const obs = entrada('text', { maxlength: '200' });
  const err = alertaError();
  const btn = h('button', { type: 'submit' }, 'Registrar lectura');
  const lista = h('div');

  async function listar() {
    vaciar(lista);
    if (!selMed.value) { lista.append(vacio('No hay medidores. Cree uno en la pantalla Medidores.')); return; }
    lista.append(cargando());
    try {
      const lecs = await api.get('/lecturas', { medidor_id: selMed.value });
      vaciar(lista);
      lista.append(lecs.length ? tabla([
        { titulo: 'Fecha', f: (l) => fmtFecha(l.fecha) },
        { titulo: 'Valor acumulado', clase: 'num', f: (l) => fmtKwh(l.valor_kwh) },
        { titulo: 'Consumo calculado', clase: 'num', f: (l) => nulo(l.consumo_kwh) ? NULO + ' (primera lectura)' : fmtKwh(l.consumo_kwh) },
        { titulo: 'Período', f: (l) => fmtPeriodo(l.periodo) },
        { titulo: 'Reinicio', f: (l) => l.es_reinicio ? 'Sí' : 'No' },
        { titulo: 'Observación', f: (l) => l.observacion || NULO },
      ], lecs, { resumen: 'Historial de lecturas del medidor' }) : vacio('Este medidor todavía no tiene lecturas.'));
    } catch (e) { vaciar(lista); lista.append(h('div', { class: 'error-form', role: 'alert' }, e.message)); }
  }
  selMed.addEventListener('change', () => { pref.set('lec_med', selMed.value); mostrarError(err, ''); listar(); });

  async function guardar(ev) {
    ev.preventDefault();
    let msg = validarCampos(['Medidor', selMed.value], ['Fecha', fecha.value], ['Valor acumulado', valor.value]);
    if (!msg && !esNumeroNoNegativo(valor.value)) msg = 'El valor acumulado debe ser un número mayor o igual a cero.';
    if (!msg && !disponibles.some((m) => String(m.id) === selMed.value)) msg = 'El medidor elegido está inactivo; no admite lecturas nuevas.';
    if (msg) { mostrarError(err, msg); return; }
    const ok = await enviar(btn, err, async () => {
      await api.post('/lecturas', { medidor_id: Number(selMed.value), fecha: fecha.value, valor_kwh: aNumero(valor.value), es_reinicio: reinicio.checked, observacion: obs.value.trim() || null });
      return true;
    });
    if (ok) { aviso('Lectura registrada.'); valor.value = ''; obs.value = ''; reinicio.checked = false; await listar(); }
  }

  raiz.append(
    h('h1', null, 'Lecturas de medidor'),
    h('p', { class: 'descripcion' }, 'El consumo de cada lectura se calcula como la diferencia con la lectura anterior del mismo medidor.'),
    h('div', { class: 'panel' }, campo('Medidor', selMed)),
    h('form', { class: 'panel', novalidate: true, onsubmit: guardar, 'aria-labelledby': 'tit-lec' },
      h('h2', { id: 'tit-lec' }, 'Nueva lectura'), err,
      campo('Fecha de la lectura', fecha),
      campo('Valor acumulado (kWh)', valor, 'Es el valor que muestra el medidor, no el consumo del mes. No puede ser menor que la lectura anterior.'),
      h('div', { class: 'casilla' }, reinicio, h('label', { for: 'chk-reinicio' }, 'Reinicio de medidor')),
      h('small', { class: 'ayuda' }, 'Marque esta casilla si el medidor volvió a cero o fue reemplazado: el consumo de esta lectura será su valor acumulado.'),
      campo('Observación (opcional)', obs), btn),
    h('section', { class: 'panel' }, h('h2', null, 'Historial'), lista));
  await listar();
}
