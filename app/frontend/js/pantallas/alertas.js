// Alertas (RF-09). Usa /alertas y POST /analisis/alertas/calcular.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio, cargando,
  cargarComercios, cargarEstablecimientos, pref, hoyISO, fmtPeriodo, fmtFechaHora, mostrarError,
} from '../util.js';

export async function render(raiz) {
  const comercios = await cargarComercios();
  const ests = await cargarEstablecimientos('', true);
  const selCom = selector();
  const selEst = selector();
  const periodo = entrada('month');
  const lista = h('div');
  const err = alertaError();
  const resultado = h('div', { role: 'status' });
  const btnCalc = h('button', { type: 'button' }, 'Calcular alertas del período');
  llenarSelect(selCom, comercios.map((c) => ({ valor: c.id, texto: c.nombre })), { vacio: 'Todos los comercios', seleccionado: '' });
  function llenarEst() {
    const dentro = ests.filter((e) => !selCom.value || String(e.comercio_id) === selCom.value);
    llenarSelect(selEst, dentro.map((e) => ({ valor: e.id, texto: e.nombre })), { vacio: 'Todos los establecimientos', seleccionado: '' });
  }
  llenarEst();
  selCom.addEventListener('change', () => { llenarEst(); listar(); });
  selEst.addEventListener('change', listar);
  periodo.addEventListener('change', listar);

  async function listar() {
    vaciar(lista); lista.append(cargando());
    try {
      const filas = await api.get('/alertas', { comercio_id: selCom.value, establecimiento_id: selEst.value, periodo: periodo.value });
      vaciar(lista);
      lista.append(filas.length ? tabla([
        { titulo: 'Período', f: (a) => fmtPeriodo(a.periodo) },
        { titulo: 'Establecimiento', f: (a) => a.establecimiento_nombre },
        { titulo: 'Tipo', f: (a) => h('span', { class: 'etiqueta-tipo ' + a.tipo.toLowerCase() }, a.tipo === 'PRESUPUESTO' ? 'Presupuesto superado' : 'Aumento sobre el umbral') },
        { titulo: 'Detalle', f: (a) => a.mensaje },
        { titulo: 'Generada', f: (a) => fmtFechaHora(a.generada_en) },
      ], filas, { resumen: 'Alertas generadas' }) : vacio('No hay alertas para el filtro elegido.'));
    } catch (e) { vaciar(lista); lista.append(h('div', { class: 'error-form', role: 'alert' }, e.message)); }
  }

  btnCalc.addEventListener('click', async () => {
    vaciar(resultado);
    if (!periodo.value) { mostrarError(err, 'Elija el período para el que se calcularán las alertas.'); return; }
    const cuerpo = { periodo: periodo.value };
    if (selEst.value) cuerpo.establecimiento_id = Number(selEst.value);
    const r = await enviar(btnCalc, err, () => api.post('/analisis/alertas/calcular', cuerpo));
    if (!r) return;
    const n = r.insertadas.length;
    const alcance = selEst.value ? 'el establecimiento elegido' : 'todos los establecimientos activos';
    resultado.append(h('p', { class: 'nota' }, n === 0
      ? `Cálculo terminado para ${fmtPeriodo(periodo.value)} (${alcance}): 0 alertas nuevas. Si ya existían, no se duplican.`
      : `Cálculo terminado para ${fmtPeriodo(periodo.value)} (${alcance}): ${n} alerta${n === 1 ? ' nueva' : 's nuevas'}.`));
    aviso(n + ' alerta(s) nueva(s).');
    await listar();
  });

  raiz.append(
    h('h1', null, 'Alertas'),
    h('p', { class: 'descripcion' }, 'Se genera una alerta de presupuesto cuando el gasto del período supera el presupuesto vigente, y una alerta de umbral cuando el gasto sube más que el porcentaje definido respecto del mes anterior. Cada alerta se guarda una sola vez por establecimiento, período y tipo.'),
    h('div', { class: 'panel filtros' }, campo('Comercio', selCom), campo('Establecimiento', selEst), campo('Período (para filtrar y calcular)', periodo), btnCalc),
    err, resultado, h('section', { class: 'panel' }, h('h2', null, 'Alertas registradas'), lista));
  await listar();
}
