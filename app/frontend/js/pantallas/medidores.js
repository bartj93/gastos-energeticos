// Medidores (RF-02). Usa /establecimientos y /medidores.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio,
  validarCampos, cargarEstablecimientos, pref, NULO, cargando, mostrarError,
} from '../util.js';

export async function render(raiz) {
  const ests = await cargarEstablecimientos('');
  const todos = await cargarEstablecimientos('', true);
  const selFiltro = selector();
  const selNuevo = selector();
  const codigo = entrada('text', { maxlength: '50' });
  const descripcion = entrada('text', { maxlength: '200' });
  const err = alertaError();
  const btn = h('button', { type: 'submit' }, 'Crear medidor');
  const lista = h('div');
  const chk = h('input', { type: 'checkbox', id: 'chk-inact-med', onchange: () => listar() });
  const items = (arr) => arr.map((e) => ({ valor: e.id, texto: `${e.comercio_nombre} / ${e.nombre}` }));
  llenarSelect(selFiltro, items(todos), { vacio: 'Todos los establecimientos' });
  llenarSelect(selNuevo, items(ests), { seleccionado: pref.get('med_est') || undefined });
  selFiltro.addEventListener('change', listar);
  selNuevo.addEventListener('change', () => pref.set('med_est', selNuevo.value));

  const nombreDe = new Map(todos.map((e) => [e.id, `${e.comercio_nombre} / ${e.nombre}`]));

  async function listar() {
    vaciar(lista); lista.append(cargando());
    try {
      const p = { establecimiento_id: selFiltro.value };
      if (chk.checked) p.incluir_inactivos = 1;
      const meds = await api.get('/medidores', p);
      vaciar(lista);
      lista.append(meds.length ? tabla([
        { titulo: 'Código', f: (m) => m.codigo },
        { titulo: 'Establecimiento', f: (m) => nombreDe.get(m.establecimiento_id) || m.establecimiento_id },
        { titulo: 'Descripción', f: (m) => m.descripcion || NULO },
        { titulo: 'Estado', f: (m) => m.activo ? 'Activo' : h('span', { class: 'etiqueta-tipo inactivo' }, 'Inactivo') },
      ], meds, { resumen: 'Medidores' }) : vacio('No hay medidores para el filtro elegido.'));
    } catch (e) { vaciar(lista); lista.append(h('div', { class: 'error-form', role: 'alert' }, e.message)); }
  }

  async function guardar(ev) {
    ev.preventDefault();
    const msg = validarCampos(['Establecimiento', selNuevo.value], ['Código del medidor', codigo.value]);
    if (msg) { mostrarError(err, msg); return; }
    const ok = await enviar(btn, err, async () => {
      await api.post('/medidores', { establecimiento_id: Number(selNuevo.value), codigo: codigo.value.trim(), descripcion: descripcion.value.trim() || null });
      return true;
    });
    if (ok) { aviso('Medidor creado.'); codigo.value = ''; descripcion.value = ''; await listar(); }
  }

  raiz.append(
    h('h1', null, 'Medidores'),
    h('p', { class: 'descripcion' }, 'Cada medidor pertenece a un establecimiento y su código es único en todo el sistema.'),
    h('form', { class: 'panel', novalidate: true, onsubmit: guardar, 'aria-labelledby': 'tit-med' },
      h('h2', { id: 'tit-med' }, 'Nuevo medidor'), err,
      campo('Establecimiento', selNuevo), campo('Código', codigo, 'Debe ser único.'), campo('Descripción (opcional)', descripcion), btn),
    h('section', { class: 'panel' }, h('h2', null, 'Medidores registrados'),
      h('div', { class: 'filtros' }, campo('Filtrar por establecimiento', selFiltro),
        h('div', { class: 'casilla' }, chk, h('label', { for: 'chk-inact-med' }, 'Mostrar inactivos'))),
      lista));
  await listar();
}
