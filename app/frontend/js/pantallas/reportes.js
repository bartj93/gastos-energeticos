// Reportes (RF-11). Usa /reportes/consolidado y /reportes/csv.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, validarCampos, cargarComercios,
  cargando, vacio, fmtGs, fmtKwh, fmtPeriodo, fmtFecha, hoyISO, mostrarError, NULO,
} from '../util.js';

export async function render(raiz) {
  const comercios = await cargarComercios();
  const hoy = hoyISO();
  const [a, m] = hoy.split('-').map(Number);
  const inicio = new Date(a, m - 6, 1); // últimos 6 meses
  const desde = entrada('month', { value: `${inicio.getFullYear()}-${String(inicio.getMonth() + 1).padStart(2, '0')}` });
  const hasta = entrada('month', { value: hoy.slice(0, 7) });
  const selCom = selector();
  llenarSelect(selCom, comercios.map((c) => ({ valor: c.id, texto: c.nombre })), { vacio: 'Todos los comercios', seleccionado: '' });
  const err = alertaError();
  const salida = h('div');
  const btnVer = h('button', { type: 'submit' }, 'Generar reporte');
  const btnImp = h('button', { type: 'button', class: 'secundario', disabled: true, onclick: () => window.print() }, 'Imprimir');
  const enlaceCsv = h('a', { class: 'boton secundario', href: '#', 'aria-disabled': 'true' }, 'Descargar CSV');

  function parametros() { return { desde: desde.value, hasta: hasta.value, comercio_id: selCom.value }; }
  function validar() {
    let msg = validarCampos(['Desde', desde.value], ['Hasta', hasta.value]);
    if (!msg && desde.value > hasta.value) msg = 'El período "Desde" no puede ser posterior a "Hasta".';
    return msg;
  }
  function actualizarCsv() {
    enlaceCsv.href = validar() ? '#' : api.urlCsv(parametros());
  }
  [desde, hasta, selCom].forEach((c) => c.addEventListener('change', actualizarCsv));
  enlaceCsv.addEventListener('click', (ev) => {
    const msg = validar();
    if (msg) { ev.preventDefault(); mostrarError(err, msg); }
  });
  actualizarCsv();

  async function generar(ev) {
    ev.preventDefault();
    const msg = validar();
    mostrarError(err, msg);
    if (msg) return;
    btnVer.disabled = true;
    vaciar(salida); salida.append(cargando());
    try {
      const filas = await api.get('/reportes/consolidado', parametros());
      vaciar(salida);
      const comercio = selCom.value ? selCom.options[selCom.selectedIndex].text : 'Todos los comercios';
      salida.append(
        h('div', { class: 'solo-impresion' },
          h('h1', null, 'Reporte consolidado de gasto energético'),
          h('p', null, `Comercio: ${comercio}. Rango: ${fmtPeriodo(desde.value)} a ${fmtPeriodo(hasta.value)}. Fecha de emisión: ${fmtFecha(hoy)}.`)),
        filas.length ? tabla([
          { titulo: 'Comercio', f: (f) => f.comercio },
          { titulo: 'Establecimiento', f: (f) => f.establecimiento },
          { titulo: 'Período', f: (f) => fmtPeriodo(f.periodo) },
          { titulo: 'Gasto', clase: 'num', f: (f) => fmtGs(f.gasto_total) },
          { titulo: 'Consumo', clase: 'num', f: (f) => fmtKwh(f.consumo_kwh) },
          { titulo: 'Costo estimado', clase: 'num', f: (f) => fmtGs(f.costo_estimado) },
          { titulo: 'Presupuesto vigente', clase: 'num', f: (f) => fmtGs(f.presupuesto_vigente) },
          { titulo: 'Alertas', clase: 'num', f: (f) => String(f.cantidad_alertas) },
        ], filas, { resumen: 'Reporte consolidado' }) : vacio('No hay datos en el rango elegido.'),
        h('p', { class: 'nota' }, 'El costo estimado usa el precio medio por kWh de la última factura que informa kWh. Un guion indica que no hay dato disponible.'));
      btnImp.disabled = !filas.length;
    } catch (e) { vaciar(salida); mostrarError(err, e.message); btnImp.disabled = true; }
    finally { btnVer.disabled = false; }
  }

  raiz.append(
    h('h1', null, 'Reportes'),
    h('p', { class: 'descripcion no-imprimir' }, 'Reporte consolidado por comercio, establecimiento y período, para imprimir o descargar como CSV.'),
    h('form', { class: 'panel filtros', novalidate: true, onsubmit: generar },
      campo('Desde (período)', desde), campo('Hasta (período)', hasta), campo('Comercio (opcional)', selCom), btnVer),
    h('div', { class: 'acciones' }, btnImp, enlaceCsv),
    err, salida);
}
