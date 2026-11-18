// Facturas (RF-04, RF-06). Usa /establecimientos, /medidores y /facturas.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio, cargando,
  validarCampos, esEnteroPositivo, aNumero, esNumeroNoNegativo, cargarEstablecimientos, pref, hoyISO,
  fmtGs, fmtKwh, fmtFecha, fmtPeriodo, NULO, mostrarError,
} from '../util.js';

export async function render(raiz) {
  const todos = await cargarEstablecimientos('', true);
  const activos = todos.filter((e) => e.activo);
  const medidores = await api.get('/medidores');
  const nombreEst = new Map(todos.map((e) => [e.id, e.nombre]));
  const codigoMed = new Map(medidores.map((m) => [m.id, m.codigo]));
  const etiqueta = (e) => `${e.comercio_nombre} / ${e.nombre}`;

  /* Formulario */
  const selEst = selector();
  const selMed = selector();
  const numero = entrada('text', { maxlength: '50' });
  const periodo = entrada('month', { value: hoyISO().slice(0, 7) });
  const emision = entrada('date', { value: hoyISO() });
  const importe = entrada('text', { inputmode: 'numeric' });
  const kwh = entrada('text', { inputmode: 'decimal' });
  const err = alertaError();
  const btn = h('button', { type: 'submit' }, 'Registrar factura');
  llenarSelect(selEst, activos.map((e) => ({ valor: e.id, texto: etiqueta(e) })), { seleccionado: pref.get('fac_est') || undefined });
  function medidoresDe() {
    const propios = medidores.filter((m) => String(m.establecimiento_id) === selEst.value);
    llenarSelect(selMed, propios.map((m) => ({ valor: m.id, texto: m.codigo })), { vacio: 'Sin medidor asociado' });
  }
  selEst.addEventListener('change', () => { pref.set('fac_est', selEst.value); medidoresDe(); });
  medidoresDe();

  /* Listado */
  const fEst = selector();
  const fPeriodo = entrada('month');
  const lista = h('div');
  llenarSelect(fEst, todos.map((e) => ({ valor: e.id, texto: etiqueta(e) })), { vacio: 'Todos los establecimientos' });
  const listar = async () => {
    vaciar(lista); lista.append(cargando());
    try {
      const facs = await api.get('/facturas', { establecimiento_id: fEst.value, periodo: fPeriodo.value });
      vaciar(lista);
      if (!facs.length) { lista.append(vacio('No hay facturas para el filtro elegido.')); return; }
      const total = facs.reduce((s, f) => s + f.importe, 0);
      lista.append(tabla([
        { titulo: 'Período', f: (f) => fmtPeriodo(f.periodo) },
        { titulo: 'Número', f: (f) => f.numero },
        { titulo: 'Establecimiento', f: (f) => nombreEst.get(f.establecimiento_id) || f.establecimiento_id },
        { titulo: 'Medidor', f: (f) => f.medidor_id ? (codigoMed.get(f.medidor_id) || f.medidor_id) : NULO },
        { titulo: 'Emisión', f: (f) => fmtFecha(f.fecha_emision) },
        { titulo: 'Importe', clase: 'num', f: (f) => fmtGs(f.importe) },
        { titulo: 'kWh facturados', clase: 'num', f: (f) => fmtKwh(f.kwh_facturados) },
      ], facs, {
        resumen: 'Facturas registradas',
        pie: h('tr', null, h('td', { colspan: '5' }, `Total (${facs.length} factura${facs.length === 1 ? '' : 's'})`), h('td', { class: 'num' }, fmtGs(total)), h('td')),
      }));
    } catch (e) { vaciar(lista); lista.append(h('div', { class: 'error-form', role: 'alert' }, e.message)); }
  };
  fEst.addEventListener('change', listar);
  fPeriodo.addEventListener('change', listar);

  async function guardar(ev) {
    ev.preventDefault();
    let msg = validarCampos(['Establecimiento', selEst.value], ['Número de factura', numero.value], ['Período', periodo.value], ['Fecha de emisión', emision.value], ['Importe', importe.value]);
    const imp = importe.value.trim().replace(/\./g, '');
    if (!msg && !esEnteroPositivo(imp)) msg = 'El importe debe ser un número entero mayor que cero, en guaraníes y sin decimales.';
    if (!msg && kwh.value.trim() && !esNumeroNoNegativo(kwh.value)) msg = 'Los kWh facturados deben ser un número mayor o igual a cero.';
    if (msg) { mostrarError(err, msg); return; }
    const cuerpo = {
      establecimiento_id: Number(selEst.value), medidor_id: selMed.value ? Number(selMed.value) : null,
      numero: numero.value.trim(), periodo: periodo.value, fecha_emision: emision.value, importe: Number(imp),
      kwh_facturados: kwh.value.trim() ? aNumero(kwh.value) : null,
    };
    const ok = await enviar(btn, err, async () => { await api.post('/facturas', cuerpo); return true; });
    if (ok) { aviso('Factura registrada.'); numero.value = ''; importe.value = ''; kwh.value = ''; await listar(); }
  }

  raiz.append(
    h('h1', null, 'Facturas'),
    h('p', { class: 'descripcion' }, 'El número de factura no puede repetirse dentro de un mismo establecimiento.'),
    h('form', { class: 'panel', novalidate: true, onsubmit: guardar, 'aria-labelledby': 'tit-fac' },
      h('h2', { id: 'tit-fac' }, 'Nueva factura'), err,
      campo('Establecimiento', selEst), campo('Medidor (opcional)', selMed, 'Solo se ofrecen los medidores del establecimiento elegido.'),
      campo('Número de factura', numero), campo('Período facturado', periodo), campo('Fecha de emisión', emision),
      campo('Importe (Gs.)', importe, 'Número entero mayor que cero.'), campo('kWh facturados (opcional)', kwh), btn),
    h('section', { class: 'panel' }, h('h2', null, 'Facturas registradas'),
      h('div', { class: 'filtros' }, campo('Establecimiento', fEst), campo('Período (opcional)', fPeriodo)), lista));
  await listar();
}
