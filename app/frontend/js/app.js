// Enrutador por hash: #/tablero, #/comercios, etc.
import { api, registrarAlNoAutenticado } from './api.js';
import { h, vaciar, destruirGraficos, cargando } from './util.js';
import * as inicio from './pantallas/inicio.js';
import * as tablero from './pantallas/tablero.js';
import * as comercios from './pantallas/comercios.js';
import * as medidores from './pantallas/medidores.js';
import * as lecturas from './pantallas/lecturas.js';
import * as facturas from './pantallas/facturas.js';
import * as presupuestos from './pantallas/presupuestos.js';
import * as comparar from './pantallas/comparar.js';
import * as alertas from './pantallas/alertas.js';
import * as reportes from './pantallas/reportes.js';
import * as usuarios from './pantallas/usuarios.js';
import { guardarSesion, esAdmin, esDueno, sesion } from './sesion.js';

const rutas = { inicio, tablero, comercios, medidores, lecturas, facturas, presupuestos, comparar, alertas, reportes, usuarios };
const principal = document.getElementById('contenido');
let version = 0;

// Actualiza barra superior y menú según el usuario y su rol (ADR-006).
function aplicarSesion(s) {
  guardarSesion(s);
  const elUsuario = document.getElementById('barra-usuario');
  elUsuario.textContent = '';
  if (sesion.usuario) {
    const strong = document.createElement('strong');
    strong.textContent = sesion.usuario;
    elUsuario.append(strong);
    if (esDueno() && sesion.comercio_nombre) elUsuario.append(' · ' + sesion.comercio_nombre);
  }
  elUsuario.hidden = !sesion.usuario;
  document.getElementById('menu-usuarios').hidden = !esAdmin();
}

async function navegar() {
  let nombre = (location.hash.replace(/^#\/?/, '').split('?')[0]) || 'inicio';
  if (nombre === 'usuarios' && !esAdmin()) nombre = 'inicio'; // solo el administrador gestiona usuarios
  const pantalla = rutas[nombre] || inicio;
  const actual = rutas[nombre] ? nombre : 'inicio';
  const mi = ++version;
  document.querySelectorAll('#menu a').forEach((a) => {
    if (a.dataset.ruta === actual) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  });
  document.getElementById('menu').classList.remove('abierto');
  document.getElementById('menu-boton').setAttribute('aria-expanded', 'false');
  destruirGraficos();
  vaciar(principal);
  principal.append(cargando());
  try {
    const contenido = h('div', { class: 'pantalla' });
    await pantalla.render(contenido);
    if (mi !== version) return; // otra navegación ocurrió mientras tanto
    vaciar(principal);
    principal.append(contenido);
    document.title = (contenido.querySelector('h1')?.textContent || 'Gastos energéticos') + ' - Gastos energéticos';
  } catch (e) {
    if (mi !== version) return;
    if (e.estado === 401) return; // se muestra el inicio de sesión; luego se recarga esta pantalla
    vaciar(principal);
    principal.append(h('div', { class: 'error-form', role: 'alert' }, 'No se pudo cargar la pantalla: ' + (e.message || e)));
  }
}

document.getElementById('menu-boton').addEventListener('click', (ev) => {
  const menu = document.getElementById('menu');
  const abierto = menu.classList.toggle('abierto');
  ev.currentTarget.setAttribute('aria-expanded', String(abierto));
});
/* ---------- Inicio de sesión (ADR-005) ---------- */
const elLogin = document.getElementById('login');
const elBarra = document.querySelector('.barra');
const elCerrar = document.getElementById('cerrar-sesion');
const elError = document.getElementById('login-error');
const formLogin = document.getElementById('login-form');

const elCaptcha = document.getElementById('captcha-imagen');
const elCodigo = document.getElementById('login-captcha');

// Pide una imagen nueva; el código anterior deja de ser válido. Si el servidor no exige login, no hay imagen.
async function nuevoDesafio() {
  elCodigo.value = '';
  try {
    const d = await api.get('/sesion/desafio');
    if (d.imagen) elCaptcha.src = d.imagen; else elCaptcha.removeAttribute('src');
  } catch (e) {
    elCaptcha.removeAttribute('src');
  }
}

function mostrarLogin() {
  if (!elLogin.hidden) return;
  destruirGraficos();
  vaciar(principal);
  principal.hidden = true;
  elBarra.hidden = true;
  elLogin.hidden = false;
  elError.hidden = true;
  document.getElementById('login-clave').value = '';
  document.getElementById('login-sitio-web').value = '';
  nuevoDesafio();
  document.getElementById('login-usuario').focus();
}

function ocultarLogin(usuario) {
  elLogin.hidden = true;
  principal.hidden = false;
  elBarra.hidden = false;
  elCerrar.hidden = !usuario;
}

registrarAlNoAutenticado(mostrarLogin);

formLogin.addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const boton = document.getElementById('login-enviar');
  boton.disabled = true;
  try {
    const r = await api.post('/sesion', {
      usuario: document.getElementById('login-usuario').value.trim(),
      clave: document.getElementById('login-clave').value,
      captcha: elCodigo.value.trim(),
      sitio_web: document.getElementById('login-sitio-web').value,
    });
    ocultarLogin(r.usuario);
    aplicarSesion(r);
    navegar(); // vuelve a la pantalla en la que estaba (el hash no cambió)
  } catch (e) {
    elError.textContent = e.mensaje || e.message;
    elError.hidden = false;
    document.getElementById('login-clave').value = '';
    await nuevoDesafio(); // el código usado ya no sirve: cada intento fallido pide uno nuevo
    document.getElementById('login-clave').focus();
  } finally {
    boton.disabled = false;
  }
});

document.getElementById('captcha-otro').addEventListener('click', () => {
  nuevoDesafio();
  elCodigo.focus();
});

elCerrar.addEventListener('click', async () => {
  try { await api.del('/sesion'); } catch (e) { /* se muestra el login igualmente */ }
  elCerrar.hidden = true;
  aplicarSesion(null);
  mostrarLogin();
});

window.addEventListener('hashchange', () => { if (elLogin.hidden) navegar(); });

async function iniciar() {
  try {
    const s = await api.get('/sesion'); // si hay login y no hay sesión: 401
    elCerrar.hidden = !s.usuario;
    aplicarSesion(s);
    navegar();
  } catch (e) {
    if (e.estado === 401) mostrarLogin(); else navegar(); // otro error: la pantalla mostrará el mensaje
  }
}
iniciar();
