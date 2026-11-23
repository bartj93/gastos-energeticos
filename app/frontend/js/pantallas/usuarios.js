// Usuarios por comercio (ADR-006). Solo ADMIN. Usa /usuarios y /comercios.
import { api } from '../api.js';
import {
  h, vaciar, campo, entrada, selector, llenarSelect, tabla, alertaError, enviar, aviso, vacio,
  validarCampos, fmtFecha, mostrarError,
} from '../util.js';

const ROLES = { ADMIN: 'Administrador', DUENO: 'Dueño de comercio' };

export async function render(raiz) {
  let editando = null; // usuario en edición o null
  let comercios = [];

  const nombre = entrada('text', { maxlength: '50', autocomplete: 'off', autocapitalize: 'none' });
  const clave = entrada('password', { autocomplete: 'new-password', minlength: '8' });
  const rol = selector();
  llenarSelect(rol, [{ valor: 'DUENO', texto: ROLES.DUENO }, { valor: 'ADMIN', texto: ROLES.ADMIN }]);
  const selCom = selector();
  const chkActivo = h('input', { type: 'checkbox', id: 'usr-activo', checked: true });
  const filaActivo = h('div', { class: 'casilla', hidden: true }, chkActivo, h('label', { for: 'usr-activo' }, 'Usuario activo'));
  const err = alertaError();
  const btn = h('button', { type: 'submit' }, 'Crear usuario');
  const btnCancel = h('button', { type: 'button', class: 'secundario', hidden: true, onclick: () => reset() }, 'Cancelar edición');
  const ayudaClave = h('small', { class: 'ayuda' }, 'Mínimo 8 caracteres.');
  const campoClave = campo('Contraseña', clave);
  campoClave.append(ayudaClave);
  const campoCom = campo('Comercio', selCom, 'El dueño solo verá los datos de este comercio.');
  const campoNombre = campo('Nombre de usuario', nombre, 'Mínimo 3 caracteres. No se puede cambiar después.');

  function alternarComercio() { campoCom.hidden = rol.value !== 'DUENO'; }
  rol.addEventListener('change', alternarComercio);

  function reset() {
    editando = null; nombre.value = ''; nombre.disabled = false; clave.value = ''; rol.value = 'DUENO';
    chkActivo.checked = true; filaActivo.hidden = true; btn.textContent = 'Crear usuario'; btnCancel.hidden = true;
    ayudaClave.textContent = 'Mínimo 8 caracteres.'; titulo.textContent = 'Crear usuario';
    mostrarError(err, ''); alternarComercio();
  }

  async function guardar(ev) {
    ev.preventDefault();
    const esDueno = rol.value === 'DUENO';
    let msg = editando ? '' : validarCampos(['Nombre de usuario', nombre.value], ['Contraseña', clave.value]);
    if (!msg && !editando && nombre.value.trim().length < 3) msg = 'El nombre de usuario debe tener al menos 3 caracteres.';
    if (!msg && clave.value && clave.value.length < 8) msg = 'La contraseña debe tener al menos 8 caracteres.';
    if (!msg && esDueno && !selCom.value) msg = 'Seleccione el comercio del dueño. Si no hay comercios, créelo primero en Comercios.';
    if (msg) { mostrarError(err, msg); return; }
    const comercioId = esDueno ? Number(selCom.value) : null;
    const ok = await enviar(btn, err, async () => {
      if (editando) {
        const cuerpo = { rol: rol.value, comercio_id: comercioId, activo: chkActivo.checked };
        if (clave.value) cuerpo.clave = clave.value;
        await api.put('/usuarios/' + editando.id, cuerpo);
      } else {
        await api.post('/usuarios', { nombre_usuario: nombre.value.trim(), clave: clave.value, rol: rol.value, comercio_id: comercioId });
      }
      return true;
    });
    if (ok) { aviso('Usuario guardado.'); reset(); await cargarLista(); }
  }

  const titulo = h('h2', { id: 'tit-usr' }, 'Crear usuario');
  const form = h('form', { class: 'panel', novalidate: true, onsubmit: guardar, 'aria-labelledby': 'tit-usr' },
    titulo, err, campoNombre, campoClave, campo('Rol', rol), campoCom, filaActivo,
    h('div', { class: 'acciones' }, btn, btnCancel));

  /* ----- Lista ----- */
  const lista = h('div');
  const errLista = alertaError();

  async function cambiarEstado(u, activar) {
    if (!activar && !confirm(`¿Desactivar al usuario "${u.nombre_usuario}"? Perderá el acceso, pero se conserva su registro.`)) return;
    mostrarError(errLista, '');
    try {
      if (activar) await api.put('/usuarios/' + u.id, { activo: true });
      else await api.del('/usuarios/' + u.id);
      aviso(activar ? 'Usuario activado.' : 'Usuario desactivado.');
      await cargarLista();
    } catch (e) { mostrarError(errLista, e.message); }
  }
  function editar(u) {
    editando = u; nombre.value = u.nombre_usuario; nombre.disabled = true; clave.value = '';
    rol.value = u.rol; if (u.comercio_id) selCom.value = String(u.comercio_id);
    chkActivo.checked = !!u.activo; filaActivo.hidden = false;
    btn.textContent = 'Guardar cambios'; btnCancel.hidden = false; titulo.textContent = 'Editar usuario';
    ayudaClave.textContent = 'Dejar vacío para no cambiarla. Si la cambia, mínimo 8 caracteres.';
    mostrarError(err, ''); alternarComercio();
    form.scrollIntoView(); clave.focus();
  }

  async function cargarLista() {
    vaciar(lista);
    try {
      const [usuarios, coms] = await Promise.all([api.get('/usuarios'), api.get('/comercios')]);
      comercios = coms.filter((c) => c.activo);
      llenarSelect(selCom, comercios.map((c) => ({ valor: c.id, texto: c.nombre })), { vacio: comercios.length ? 'Seleccione un comercio' : 'No hay comercios activos' });
      alternarComercio();
      lista.append(usuarios.length ? tabla([
        { titulo: 'Usuario', f: (u) => u.nombre_usuario },
        { titulo: 'Rol', f: (u) => ROLES[u.rol] || u.rol },
        { titulo: 'Comercio', f: (u) => u.comercio_nombre || (u.rol === 'ADMIN' ? 'Todos' : '—') },
        { titulo: 'Estado', f: (u) => u.activo ? 'Activo' : h('span', { class: 'etiqueta-tipo inactivo' }, 'Inactivo') },
        { titulo: 'Creado', f: (u) => fmtFecha(u.creado_en) },
        { titulo: 'Acciones', f: (u) => h('div', { class: 'acciones' },
          h('button', { type: 'button', class: 'secundario chico', onclick: () => editar(u) }, 'Editar'),
          u.activo
            ? h('button', { type: 'button', class: 'peligro chico', onclick: () => cambiarEstado(u, false) }, 'Desactivar')
            : h('button', { type: 'button', class: 'secundario chico', onclick: () => cambiarEstado(u, true) }, 'Activar')) },
      ], usuarios, { resumen: 'Usuarios del sistema' }) : vacio('Todavía no hay usuarios creados. El administrador de la configuración del servidor no aparece en esta lista.'));
    } catch (e) {
      lista.append(h('div', { class: 'error-form', role: 'alert' }, 'No se pudo cargar la lista de usuarios: ' + (e.message || e)));
    }
  }

  raiz.append(
    h('h1', null, 'Usuarios'),
    h('p', { class: 'descripcion' }, 'Un dueño de comercio solo ve los datos de su comercio. El administrador ve todos los comercios y crea los usuarios.'),
    form,
    h('section', { class: 'panel' }, h('h2', null, 'Usuarios registrados'), errLista, lista));
  alternarComercio();
  await cargarLista();
}
