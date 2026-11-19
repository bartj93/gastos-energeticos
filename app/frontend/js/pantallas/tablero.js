// Tablero (RF-06, RF-10). Usa /analisis/consumo, /presupuestos, /alertas.
import { api } from '../api.js';
import {
  h, vaciar, parSelectores, campo, entrada, tabla, cargando, vacio, alertaError, mostrarError,
  fmtGs, fmtKwh, fmtPeriodo, nodoPct, crearGrafico, NULO, nulo,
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
  const par = parSelectores({ claveMemoria: 'tablero', onCambio: () => { desde.value = ''; hasta.value = ''; actualizar(); } });
  const desde = entrada('month');
  const hasta = entrada('month');
  const salida = h('div', { class: 'pantalla-datos' });
  const error = alertaError();
  const boton = h('button', { type: 'button', onclick: () => actualizar() }, 'Actualizar');

  raiz.append(
    h('h1', null, 'Tablero'),
    h('p', { class: 'descripcion' }, 'Permite observar el gasto y el consumo de un establecimiento por mes.'),
    h('div', { class: 'panel filtros no-imprimir' }, par.campoComercio, par.campoEst,
      campo('Desde (período)', desde), campo('Hasta (período)', hasta), boton),
    error, salida);

  await par.cargar();

  async function actualizar() {
    mostrarError(error, '');
    vaciar(salida);
    if (!par.selEst.value) {
      salida.append(vacio('No hay establecimientos activos para mostrar. Cree uno en la pantalla Comercios.'));
      return;
    }
    salida.append(cargando());
    const estId = par.selEst.value;
    try {
      let filas;
      if (desde.value && hasta.value) {
        filas = await api.get('/analisis/consumo', { establecimiento_id: estId, desde: desde.value, hasta: hasta.value });
      } else {
        filas = await api.get('/analisis/consumo', { establecimiento_id: estId });
        filas = filas.slice(-6); // por defecto, los últimos 6 meses con datos
        if (filas.length) { desde.value = filas[0].periodo; hasta.value = filas[filas.length - 1].periodo; }
      }
      const alertas = await api.get('/alertas', { establecimiento_id: estId });
      vaciar(salida);
      if (!filas.length) { salida.append(vacio('No hay facturas ni lecturas en el rango elegido.')); return; }
      const ultimo = filas[filas.length - 1];
      const anterior = filas.length > 1 ? filas[filas.length - 2] : null;
      const presu = await api.get('/presupuestos', { establecimiento_id: estId, periodo: ultimo.periodo });
      let variacion = null;
      if (anterior && anterior.gasto_total > 0) variacion = Math.round((ultimo.gasto_total - anterior.gasto_total) / anterior.gasto_total * 10000) / 100;
      const alertasUltimo = alertas.filter((a) => a.periodo === ultimo.periodo).length;
      // Períodos con facturas pero sin consumo calculable (falta una lectura del mes o la anterior).
      const sinLectura = filas.filter((f) => f.cantidad_facturas > 0 && nulo(f.consumo_kwh));

      salida.append(
        h('div', { class: 'cuadricula' },
          tarjeta('Gasto del último período (' + fmtPeriodo(ultimo.periodo) + ')', fmtGs(ultimo.gasto_total), ultimo.cantidad_facturas + ' factura(s)'),
          tarjeta('Variación respecto del anterior', variacion === null ? NULO : nodoPct(variacion),
            anterior ? 'Frente a ' + fmtPeriodo(anterior.periodo) : 'No hay un período anterior en el rango'),
          tarjeta('Presupuesto vigente', fmtGs(presu.presupuesto_vigente),
            presu.origen === 'periodo' ? 'Definido para el período' : presu.origen === 'defecto' ? 'Valor por defecto del establecimiento' : 'Sin presupuesto definido'),
          tarjeta('Alertas', String(alertasUltimo), 'en ' + fmtPeriodo(ultimo.periodo) + ' (' + alertas.length + ' en total)')),
        h('div', { class: 'cuadricula-2' },
          crearGrafico('Gasto mensual', {
            type: 'bar',
            data: { labels: filas.map((f) => fmtPeriodo(f.periodo)), datasets: [{ label: 'Gasto (Gs.)', data: filas.map((f) => f.gasto_total), backgroundColor: COLORES[0] }] },
            options: opciones('Gs.'),
          }, 'Gráfico de barras del gasto mensual en guaraníes'),
          crearGrafico('Consumo mensual (kWh)', {
            type: 'line',
            data: {
              labels: filas.map((f) => fmtPeriodo(f.periodo)),
              datasets: [
                { label: 'Consumo medido (lecturas)', data: filas.map((f) => f.consumo_kwh), borderColor: COLORES[1], backgroundColor: 'rgba(14, 124, 134, 0.08)', fill: true, pointBackgroundColor: COLORES[1], tension: 0.2, spanGaps: false },
                { label: 'kWh facturados', data: filas.map((f) => f.kwh_facturados_total), borderColor: COLORES[3], backgroundColor: COLORES[3], borderDash: [6, 4], pointStyle: 'rectRot', tension: 0.2, spanGaps: false },
              ],
            },
            options: opciones('kWh'),
          }, 'Gráfico de líneas del consumo medido por lecturas y de los kWh facturados por mes')),
        sinLectura.length
          ? h('p', { class: 'nota' }, 'Sin consumo medido en ' + sinLectura.map((f) => fmtPeriodo(f.periodo)).join(', ')
            + ': el consumo de un mes se calcula como la diferencia entre una lectura del medidor de ese mes y la lectura anterior. Registre la lectura en la pantalla Lecturas. Mientras tanto, el gráfico muestra los kWh informados en las facturas.')
          : '', // append() nativo escribiría "null" como texto
        h('section', { class: 'panel' },
          h('h2', null, 'Detalle por período'),
          tabla([
            { titulo: 'Período', f: (f) => fmtPeriodo(f.periodo) },
            { titulo: 'Gasto', clase: 'num', f: (f) => fmtGs(f.gasto_total) },
            { titulo: 'Consumo', clase: 'num', f: (f) => fmtKwh(f.consumo_kwh) },
            { titulo: 'Costo estimado', clase: 'num', f: (f) => !nulo(f.costo_estimado) ? fmtGs(f.costo_estimado)
              : nulo(f.consumo_kwh) ? NULO + ' (sin consumo medido)' : NULO + ' (sin factura de referencia)' },
          ], filas, { resumen: 'Gasto, consumo y costo estimado por período' }),
          h('p', { class: 'nota' }, 'El costo estimado se calcula con el precio medio por kWh de la última factura que informa kWh, multiplicado por el consumo medido entre lecturas. Es una aproximación para observar tendencias, no un importe facturado.')));
    } catch (e) {
      vaciar(salida);
      mostrarError(error, e.message);
    }
  }
  await actualizar();
}

function tarjeta(etiqueta, valor, detalle) {
  return h('div', { class: 'tarjeta' }, h('div', { class: 'etiqueta' }, etiqueta), h('div', { class: 'valor' }, valor), h('div', { class: 'detalle' }, detalle));
}
function opciones(unidad) {
  return {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: true } },
    scales: { y: { beginAtZero: true, title: { display: true, text: unidad } } },
  };
}
