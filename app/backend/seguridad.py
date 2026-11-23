"""Inicio de sesion simple, proteccion de /api/* y encabezados de seguridad (ADR-005).

Un unico usuario de prueba compartido: ``APP_USUARIO`` y ``APP_CLAVE_HASH`` (hash de
werkzeug). La sesion es una cookie firmada de Flask con ``SECRET_KEY``.

Limitacion de intentos: se guarda en memoria del proceso. Se reinicia al reiniciar
el servicio y, con varios workers de gunicorn, el limite se cuenta por worker
(con 2 workers, hasta 10 intentos por minuto en total).
"""
import hmac
import os
import threading
import time
from collections import defaultdict, deque

from flask import jsonify, request, session
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash

import captcha

MAX_INTENTOS = 5
VENTANA_SEG = 60
DURACION_SESION_SEG = 8 * 3600

# Rutas /api/* accesibles sin sesion.
_RUTAS_PUBLICAS_GET = {"/api/salud"}
_RUTA_SESION = "/api/sesion"
_RUTA_DESAFIO = "/api/sesion/desafio"

CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
       "frame-ancestors 'none'")


def _verdadero(valor):
    return str(valor).strip().lower() in ("1", "true", "si", "sí", "yes", "on")


class Config:
    """Lee la configuracion de seguridad (variables de entorno, con `extra` como
    sobrescritura para las pruebas) y valida que no se publique sin proteccion."""

    def __init__(self, extra=None):
        extra = extra or {}

        def c(clave):
            if clave in extra:
                return extra[clave] or ""
            return os.environ.get(clave) or ""

        self.usuario = c("APP_USUARIO")
        self.clave_hash = c("APP_CLAVE_HASH")
        self.secret_key = c("SECRET_KEY")
        bandera = c("LOGIN_REQUERIDO")
        self.login_requerido = _verdadero(bandera) if bandera != "" else bool(self.usuario)
        self.produccion = bool(c("RENDER")) or _verdadero(c("PRODUCCION"))
        self.salud_verifica_bd = _verdadero(c("SALUD_VERIFICA_BD") or "1")

        if self.login_requerido:
            faltan = [n for n, v in (("APP_USUARIO", self.usuario),
                                     ("APP_CLAVE_HASH", self.clave_hash),
                                     ("SECRET_KEY", self.secret_key)) if not v]
            if faltan:
                raise RuntimeError(
                    "El inicio de sesion esta activo pero faltan variables de entorno: %s. "
                    "Definalas, o use LOGIN_REQUERIDO=0 solo para ejecucion local." % ", ".join(faltan))
        if self.produccion and not self.login_requerido:
            raise RuntimeError(
                "Entorno de produccion sin inicio de sesion: defina APP_USUARIO, APP_CLAVE_HASH y "
                "SECRET_KEY. No se publica la aplicacion sin proteccion.")


class LimitadorIntentos:
    """Intentos fallidos por IP en una ventana deslizante (en memoria)."""

    def __init__(self, maximo=MAX_INTENTOS, ventana=VENTANA_SEG):
        self.maximo, self.ventana = maximo, ventana
        self._fallos = defaultdict(deque)
        self._lock = threading.Lock()

    def _limpiar(self, ip, ahora):
        cola = self._fallos[ip]
        while cola and ahora - cola[0] > self.ventana:
            cola.popleft()
        return cola

    def bloqueado(self, ip):
        with self._lock:
            return len(self._limpiar(ip, time.monotonic())) >= self.maximo

    def registrar_fallo(self, ip):
        with self._lock:
            ahora = time.monotonic()
            self._limpiar(ip, ahora).append(ahora)


def _error(estado, codigo, mensaje):
    r = jsonify({"error": codigo, "mensaje": mensaje})
    r.status_code = estado
    return r


def configurar(app, cfg):
    app.config["SECRET_KEY"] = cfg.secret_key or os.urandom(32).hex()
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = cfg.produccion
    app.config["PERMANENT_SESSION_LIFETIME"] = DURACION_SESION_SEG
    app.config["SALUD_VERIFICA_BD"] = cfg.salud_verifica_bd
    limitador = LimitadorIntentos()

    if cfg.produccion:
        # Detras del proxy de Render: IP real del cliente y esquema HTTPS.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    @app.before_request
    def exigir_sesion():
        ruta = request.path
        if not cfg.login_requerido or not ruta.startswith("/api/"):
            return None
        if ruta == _RUTA_SESION or (request.method == "GET" and
                                    (ruta in _RUTAS_PUBLICAS_GET or ruta == _RUTA_DESAFIO)):
            return None
        if session.get("usuario"):
            return None
        return _error(401, "no_autenticado", "Debe iniciar sesión para continuar.")

    @app.after_request
    def encabezados(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = CSP
        if cfg.produccion:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get(_RUTA_DESAFIO)
    def desafio():
        if not cfg.login_requerido:
            return jsonify({"imagen": None, "vence_en_seg": 0})
        imagen, datos = captcha.crear_desafio(app.config["SECRET_KEY"])
        session["captcha"] = datos  # reemplaza al anterior; solo HMAC, nonce y vencimiento
        return jsonify({"imagen": imagen, "vence_en_seg": captcha.VIGENCIA_SEG})

    @app.post(_RUTA_SESION)
    def iniciar_sesion():
        if not cfg.login_requerido:
            return jsonify({"usuario": None, "login_requerido": False})
        ip = request.remote_addr or "desconocida"
        if limitador.bloqueado(ip):
            return _error(429, "demasiados_intentos",
                          "Demasiados intentos fallidos. Espere un minuto e intente nuevamente.")
        datos = request.get_json(silent=True)
        datos = datos if isinstance(datos, dict) else {}
        # El desafio sirve una sola vez: se retira de la sesion antes de evaluarlo.
        desafio_guardado = session.pop("captcha", None)
        trampa = datos.get("sitio_web")
        if trampa not in (None, ""):
            limitador.registrar_fallo(ip)
            return _error(400, "verificacion_fallida",
                          "No se pudo verificar el ingreso. Recargue la página e intente nuevamente.")
        if not captcha.verificar(app.config["SECRET_KEY"], desafio_guardado, datos.get("captcha")):
            limitador.registrar_fallo(ip)
            return _error(400, "captcha_invalido",
                          "El código de verificación es incorrecto o venció. "
                          "Escriba el código de la nueva imagen.")
        usuario = datos.get("usuario") if isinstance(datos.get("usuario"), str) else ""
        clave = datos.get("clave") if isinstance(datos.get("clave"), str) else ""
        # Se evaluan ambas comprobaciones siempre (sin cortocircuito) para no revelar cual fallo.
        usuario_ok = hmac.compare_digest(usuario.encode("utf-8"), cfg.usuario.encode("utf-8"))
        clave_ok = check_password_hash(cfg.clave_hash, clave)
        if not (usuario_ok and clave_ok):
            limitador.registrar_fallo(ip)
            return _error(401, "credenciales_invalidas", "Usuario o contraseña incorrectos.")
        session.clear()
        session["usuario"] = cfg.usuario
        session.permanent = True
        return jsonify({"usuario": cfg.usuario, "login_requerido": True})

    @app.get(_RUTA_SESION)
    def ver_sesion():
        if not cfg.login_requerido:
            return jsonify({"usuario": None, "login_requerido": False})
        if session.get("usuario"):
            return jsonify({"usuario": session["usuario"], "login_requerido": True})
        return _error(401, "no_autenticado", "Debe iniciar sesión para continuar.")

    @app.delete(_RUTA_SESION)
    def cerrar_sesion():
        session.clear()
        return jsonify({})
