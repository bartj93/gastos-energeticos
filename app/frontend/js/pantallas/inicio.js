// Inicio: resumen general y accesos rápidos. Solo lectura; usa /comercios, /establecimientos, /medidores, /facturas y /alertas.
import { api } from '../api.js';
import { esAdmin } from '../sesion.js';
import { h, vacio, alertaError, mostrarError, fmtGs, fmtPeriodo, fmtFechaHora, NULO } from '../util.js';

const ACCESOS_REGISTRO = [
  ['comercios', 'Comercios', 'Registre comercios y sus establecimientos o sucursales.'],
  ['medidores', 'Medidores', 'Asocie medidores a cada establecimiento.'],
  ['lecturas', 'Lecturas', 'Cargue las lecturas del medidor en kWh.'],
  ['facturas', 'Facturas', 'Registre las facturas de energía por período.'],
  ['presupuestos', 'Presupuestos', 'Defina el presupuesto mensual de cada establecimiento.'],
];
const ACCESOS_ANALISIS = [
  ['tablero', 'Tablero', 'Permite observar el gasto y el consumo por mes.'],
  ['comparar', 'Comparar', 'Compare períodos o sucursales de un comercio.'],
  ['alertas', 'Alertas', 'Revise los avisos por presupuesto y por umbral.'],
  ['reportes', 'Reportes', 'Consulte el reporte consolidado y expórtelo en CSV.'],
];

const ACCESOS_ADMIN = [
  ['usuarios', 'Usuarios', 'Cree usuarios y asigne a cada dueño su comercio.'],
];

function tarjeta(etiqueta, valor, detalle) {
  return h('div', { class: 'tarjeta' }, h('div', { class: 'etiqueta' }, etiqueta), h('div', { class: 'valor' }, valor), h('div', { class: 'detalle' }, detalle));
}
function acceso([ruta, titulo, texto]) {
  return h('a', { class: 'acceso', href: '#/' + ruta }, h('span', { class: 'acceso-titulo' }, titulo), h('span', { class: 'acceso-texto' }, texto));
}
function grupo(titulo, items) {
  return h('div', { class: 'acceso-grupo' }, h('h3', null, titulo), h('div', { class: 'accesos' }, items.map(acceso)));
}
const maximo = (xs) => xs.reduce((m, x) => (m === null || x > m ? x : m), null);

export async function render(raiz) {
  const err = alertaError();
  const resumen = h('div', { class: 'cuadricula inicio-resumen' });
  const alertasPanel = h('div');

  raiz.append(
    h('h1', null, 'Inicio'),
    h('p', { class: 'descripcion' }, 'Resumen general y accesos rápidos.'),
    h('section', { class: 'inicio-bienvenida', 'aria-labelledby': 'inicio-bienvenida-t' },
      h('h2', { id: 'inicio-bienvenida-t' }, 'Control del gasto eléctrico de sus comercios'),
      h('p', null, 'Facilita registrar facturas y lecturas del medidor, y permite observar cómo varía el gasto entre meses y sucursales.'),
      h('div', { class: 'inicio-acciones' },
        h('a', { class: 'boton', href: '#/facturas' }, 'Registrar una factura'),
        h('a', { class: 'boton secundario', href: '#/tablero' }, 'Ver el tablero'))),
    err,
    h('section', { 'aria-labelledby': 'inicio-resumen-t' }, h('h2', { id: 'inicio-resumen-t' }, 'Resumen general'), resumen),
    h('section', { class: 'panel', 'aria-labelledby': 'inicio-alertas-t' }, h('h2', { id: 'inicio-alertas-t' }, 'Alertas recientes'), alertasPanel),
    h('section', { 'aria-labelledby': 'inicio-accesos-t' },
      h('h2', { id: 'inicio-accesos-t' }, 'Accesos rápidos'),
      grupo('Registrar datos', ACCESOS_REGISTRO),
      grupo('Analizar', ACCESOS_ANALISIS),
      esAdmin() ? grupo('Administrar', ACCESOS_ADMIN) : null),
    h('section', { class: 'panel', 'aria-labelledby': 'inicio-pasos-t' },
      h('h2', { id: 'inicio-pasos-t' }, 'Cómo empezar'),
      h('ol', { class: 'inicio-pasos' },
        h('li', null, 'Registre el comercio y sus establecimientos o sucursales.'),
        h('li', null, 'Registre los medidores de cada establecimiento.'),
        h('li', null, 'Cargue las lecturas y las facturas.'),
        h('li', null, 'Revise el tablero, las alertas y los reportes.'))));

  try {
    const [comercios, ests, medidores, facturas, alertas] = await Promise.all([
      api.get('/comercios'), api.get('/establecimientos'), api.get('/medidores'), api.get('/facturas'), api.get('/alertas'),
    ]);
    const ultimoPeriodo = maximo(facturas.map((f) => f.periodo));
    const gasto = ultimoPeriodo ? facturas.filter((f) => f.periodo === ultimoPeriodo).reduce((s, f) => s + Number(f.importe), 0) : null;
    const periodoAlertas = maximo(alertas.map((a) => a.periodo));
    const nAlertas = periodoAlertas ? alertas.filter((a) => a.periodo === periodoAlertas).length : 0;
    resumen.append(
      tarjeta(ultimoPeriodo ? 'Gasto facturado en ' + fmtPeriodo(ultimoPeriodo) : 'Gasto facturado',
        gasto === null ? NULO : fmtGs(gasto), gasto === null ? 'Todavía no hay facturas registradas' : 'Suma de las facturas de todos los comercios'),
      tarjeta('Comercios activos', String(comercios.filter((c) => c.activo).length), 'Registrados en el sistema'),
      tarjeta('Establecimientos activos', String(ests.filter((e) => e.activo).length), 'Locales o sucursales'),
      tarjeta('Medidores activos', String(medidores.filter((m) => m.activo).length), 'Asociados a un establecimiento'),
      tarjeta(periodoAlertas ? 'Alertas de ' + fmtPeriodo(periodoAlertas) : 'Alertas', periodoAlertas ? String(nAlertas) : NULO,
        periodoAlertas ? 'Último período con alertas' : 'No hay alertas generadas'));
    const recientes = [...alertas].sort((a, b) => String(b.generada_en).localeCompare(String(a.generada_en))).slice(0, 5);
    alertasPanel.append(recientes.length
      ? h('ul', { class: 'inicio-alertas' }, recientes.map((a) => h('li', null,
          h('div', { class: 'inicio-alerta-cab' },
            h('strong', null, fmtPeriodo(a.periodo) + ' · ' + a.establecimiento_nombre),
            h('span', { class: 'etiqueta-tipo ' + a.tipo.toLowerCase() }, a.tipo === 'PRESUPUESTO' ? 'Presupuesto superado' : 'Aumento sobre el umbral')),
          h('p', null, a.mensaje),
          h('small', { class: 'ayuda' }, 'Generada ' + fmtFechaHora(a.generada_en)))))
      : vacio('No hay alertas generadas.'),
      h('p', null, h('a', { href: '#/alertas' }, 'Ver todas las alertas')));
  } catch (e) {
    if (e.estado === 401) throw e;
    mostrarError(err, e.message || 'No se pudo cargar el resumen.');
    alertasPanel.append(vacio('No se pudieron cargar las alertas.'));
  }
}
