// Comercios y establecimientos (RF-01). Usa /comercios y /establecimientos.
import { api } from '../api.js';
import { esDueno } from '../sesion.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio,
  validarCampos, esEnteroPositivo, aNumero, fmtGs, fmtNum, NULO, nulo, mostrarError,
} from '../util.js';

export async function render(raiz) {
  const dueno = esDueno(); // el dueño no crea ni da de baja comercios (ADR-006)
  let inactivos = false;
  let editandoCom = null;
  let editandoEst = null;

  /* ----- Formulario de comercio ----- */
  const nombreCom = entrada('text', { maxlength: '100', required: true });
  const errCom = alertaError();
  const btnCom = h('button', { type: 'submit' }, 'Crear comercio');
  const btnCancelCom = h('button', { type: 'button', class: 'secundario', hidden: true, onclick: () => resetCom() }, 'Cancelar edición');
  const formCom = h('form', { novalidate: true, onsubmit: guardarCom, 'aria-labelledby': 'tit-com' },
    h('h2', { id: 'tit-com' }, 'Comercio'), errCom, campo('Nombre del comercio', nombreCom),
    h('div', { class: 'acciones' }, btnCom, btnCancelCom));

  function resetCom() {
    editandoCom = null; nombreCom.value = ''; btnCom.textContent = 'Crear comercio'; btnCancelCom.hidden = true; mostrarError(errCom, '');
  }
  async function guardarCom(ev) {
    ev.preventDefault();
    const msg = validarCampos(['Nombre del comercio', nombreCom.value]);
    if (msg) { mostrarError(errCom, msg); return; }
    const ok = await enviar(btnCom, errCom, async () => {
      if (editandoCom) await api.put('/comercios/' + editandoCom, { nombre: nombreCom.value.trim() });
      else await api.post('/comercios', { nombre: nombreCom.value.trim() });
      return true;
    });
    if (ok) { aviso('Comercio guardado.'); resetCom(); await cargarListas(); }
  }

  /* ----- Formulario de establecimiento ----- */
  const selCom = selector();
  const nombreEst = entrada('text', { maxlength: '100' });
  const sucursal = entrada('text', { maxlength: '100' });
  const presupuesto = entrada('text', { inputmode: 'numeric' });
  const umbral = entrada('text', { inputmode: 'decimal', value: '20' });
  const errEst = alertaError();
  const btnEst = h('button', { type: 'submit' }, 'Crear establecimiento');
  const btnCancelEst = h('button', { type: 'button', class: 'secundario', hidden: true, onclick: () => resetEst() }, 'Cancelar edición');
  const formEst = h('form', { novalidate: true, onsubmit: guardarEst, 'aria-labelledby': 'tit-est' },
    h('h2', { id: 'tit-est' }, 'Establecimiento o sucursal'), errEst,
    campo('Comercio', selCom),
    campo('Nombre del establecimiento', nombreEst),
    campo('Sucursal (opcional)', sucursal),
    campo('Presupuesto mensual por defecto, en Gs. (opcional)', presupuesto, 'Se usa cuando no hay un presupuesto definido para el período.'),
    campo('Umbral de aumento (%)', umbral, 'Se genera una alerta si el gasto sube más que este porcentaje respecto del mes anterior. Por defecto, 20.'),
    h('div', { class: 'acciones' }, btnEst, btnCancelEst));

  function resetEst() {
    editandoEst = null; nombreEst.value = ''; sucursal.value = ''; presupuesto.value = ''; umbral.value = '20';
    selCom.disabled = dueno; btnEst.textContent = 'Crear establecimiento'; btnCancelEst.hidden = true; mostrarError(errEst, '');
  }
  async function guardarEst(ev) {
    ev.preventDefault();
    let msg = validarCampos(['Comercio', selCom.value], ['Nombre del establecimiento', nombreEst.value], ['Umbral de aumento', umbral.value]);
    const pres = presupuesto.value.trim().replace(/\./g, '');
    if (!msg && pres && !esEnteroPositivo(pres)) msg = 'El presupuesto debe ser un número entero mayor que cero (sin decimales).';
    const um = aNumero(umbral.value);
    if (!msg && (isNaN(um) || um <= 0 || um > 999.99)) msg = 'El umbral debe ser un número mayor que cero.';
    if (msg) { mostrarError(errEst, msg); return; }
    const cuerpo = {
      nombre: nombreEst.value.trim(),
      sucursal: sucursal.value.trim() || null,
      presupuesto_mensual: pres ? Number(pres) : null,
      umbral_pct_aumento: um,
    };
    const ok = await enviar(btnEst, errEst, async () => {
      if (editandoEst) await api.put('/establecimientos/' + editandoEst, cuerpo);
      else await api.post('/establecimientos', { ...cuerpo, comercio_id: Number(selCom.value) });
      return true;
    });
    if (ok) { aviso('Establecimiento guardado.'); resetEst(); await cargarListas(); }
  }

  /* ----- Listas ----- */
  const lista = h('div');
  const errLista = alertaError();
  const chkInactivos = h('input', { type: 'checkbox', id: 'chk-inactivos', onchange: (e) => { inactivos = e.target.checked; cargarListas(); } });

  async function cambiarEstado(tipo, obj, activar) {
    if (!activar && !confirm(`¿Dar de baja "${obj.nombre}"? Conservará su historial pero no aparecerá en nuevos registros.`)) return;
    mostrarError(errLista, '');
    try {
      if (activar) await api.put(`/${tipo}/${obj.id}`, { activo: true });
      else await api.del(`/${tipo}/${obj.id}`);
      aviso(activar ? 'Reactivado.' : 'Dado de baja.');
      await cargarListas();
    } catch (e) { mostrarError(errLista, e.message); }
  }
  function botonesEstado(tipo, obj, editar) {
    return h('div', { class: 'acciones' },
      h('button', { type: 'button', class: 'secundario chico', onclick: editar }, 'Editar'),
      obj.activo
        ? h('button', { type: 'button', class: 'peligro chico', onclick: () => cambiarEstado(tipo, obj, false) }, 'Dar de baja')
        : h('button', { type: 'button', class: 'secundario chico', onclick: () => cambiarEstado(tipo, obj, true) }, 'Reactivar'));
  }

  async function cargarListas() {
    const p = inactivos ? { incluir_inactivos: 1 } : {};
    const [comercios, ests] = await Promise.all([api.get('/comercios', p), api.get('/establecimientos', p)]);
    llenarSelect(selCom, comercios.filter((c) => c.activo).map((c) => ({ valor: c.id, texto: c.nombre })));
    if (dueno && !editandoEst) selCom.disabled = true;
    vaciar(lista);
    if (!comercios.length) { lista.append(vacio('Todavía no hay comercios registrados.')); return; }
    for (const c of comercios) {
      const propios = ests.filter((e) => e.comercio_id === c.id);
      lista.append(h('section', { class: 'panel comercio-bloque' },
        h('header', null,
          h('h3', null, c.nombre, ' ', c.activo ? null : h('span', { class: 'etiqueta-tipo inactivo' }, 'Inactivo')),
          dueno ? null : botonesEstado('comercios', c, () => {
            editandoCom = c.id; nombreCom.value = c.nombre; btnCom.textContent = 'Guardar cambios'; btnCancelCom.hidden = false;
            formCom.scrollIntoView(); nombreCom.focus();
          })),
        propios.length ? tabla([
          { titulo: 'Establecimiento', f: (e) => [e.nombre, e.activo ? null : [' ', h('span', { class: 'etiqueta-tipo inactivo' }, 'Inactivo')]] },
          { titulo: 'Sucursal', f: (e) => e.sucursal || NULO },
          { titulo: 'Presupuesto por defecto', clase: 'num', f: (e) => fmtGs(e.presupuesto_mensual) },
          { titulo: 'Umbral', clase: 'num', f: (e) => fmtNum(e.umbral_pct_aumento) + ' %' },
          { titulo: 'Acciones', f: (e) => botonesEstado('establecimientos', e, () => {
            editandoEst = e.id; selCom.value = String(e.comercio_id); selCom.disabled = true;
            nombreEst.value = e.nombre; sucursal.value = e.sucursal || ''; presupuesto.value = nulo(e.presupuesto_mensual) ? '' : String(e.presupuesto_mensual);
            umbral.value = String(e.umbral_pct_aumento).replace('.', ','); btnEst.textContent = 'Guardar cambios'; btnCancelEst.hidden = false;
            formEst.scrollIntoView(); nombreEst.focus();
          }) },
        ], propios, { resumen: 'Establecimientos de ' + c.nombre }) : vacio('Sin establecimientos.')));
    }
  }

  raiz.append(
    h('h1', null, 'Comercios y establecimientos'),
    h('p', { class: 'descripcion' }, dueno
      ? 'Aquí administra los establecimientos o sucursales de su comercio. Dar de baja conserva el historial.'
      : 'Un comercio agrupa sus establecimientos o sucursales. Dar de baja conserva el historial.'),
    dueno
      ? h('div', { class: 'panel' }, formEst)
      : h('div', { class: 'cuadricula-2' }, h('div', { class: 'panel' }, formCom), h('div', { class: 'panel' }, formEst)),
    h('div', { class: 'casilla' }, chkInactivos, h('label', { for: 'chk-inactivos' }, 'Mostrar inactivos')),
    errLista, lista);
  await cargarListas();
}
