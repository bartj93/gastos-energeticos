"""Aplicacion Flask: API REST (ADR-004) y archivos estaticos de app/frontend/.

Uso:  python app/backend/app.py   ->  http://localhost:5000
"""
import logging
import os

import pyodbc
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

import basedatos
import seguridad
from basedatos import ApiError, consultar_una

DIR_FRONTEND = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend"))


def _error(estado, codigo, mensaje):
    respuesta = jsonify({"error": codigo, "mensaje": mensaje})
    respuesta.status_code = estado
    return respuesta


def create_app(config=None):
    """`config`: sobrescribe variables de entorno de seguridad (solo pruebas)."""
    cfg = seguridad.Config(config)  # falla si hay login activo sin SECRET_KEY o clave
    app = Flask(__name__, static_folder=None)
    seguridad.configurar(app, cfg)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.teardown_appcontext(basedatos.cerrar_conexion)

    from rutas import registrar
    registrar(app)

    @app.get("/api/salud")
    def salud():
        # En Render se desactiva la consulta (SALUD_VERIFICA_BD=0) para que el sondeo
        # periodico no mantenga despierta la base de Azure SQL; ?bd=1 la fuerza.
        if not app.config["SALUD_VERIFICA_BD"] and request.args.get("bd") != "1":
            return jsonify({"estado": "ok", "bd": "no_verificada"})
        try:
            consultar_una("SELECT 1 AS ok")
        except (pyodbc.Error, ApiError):
            app.logger.exception("La base de datos no responde")
            return jsonify({"estado": "error", "bd": "error"}), 503
        return jsonify({"estado": "ok", "bd": "ok"})

    @app.get("/")
    def inicio():
        return send_from_directory(DIR_FRONTEND, "index.html")

    @app.get("/<path:ruta>")
    def estaticos(ruta):
        if ruta.startswith("api/") or ruta == "api":
            return _error(404, "no_encontrado", "La ruta solicitada no existe.")
        return send_from_directory(DIR_FRONTEND, ruta)

    @app.errorhandler(ApiError)
    def api_error(e):
        return _error(e.estado, e.codigo, e.mensaje)

    @app.errorhandler(pyodbc.Error)
    def sql_error(e):
        traducido = basedatos.traducir_error_sql(e)
        if traducido:
            return _error(traducido.estado, traducido.codigo, traducido.mensaje)
        app.logger.error("Error SQL no esperado: %r", e.args)
        return _error(500, "error_interno", "Ocurrió un error interno. Intente nuevamente.")

    @app.errorhandler(HTTPException)
    def http_error(e):
        codigos = {400: "validacion", 404: "no_encontrado", 405: "metodo_no_permitido"}
        mensajes = {404: "El recurso solicitado no existe.",
                    405: "Método no permitido para esta ruta."}
        return _error(e.code, codigos.get(e.code, "error_interno" if e.code >= 500 else "validacion"),
                      mensajes.get(e.code, "Solicitud no válida."))

    @app.errorhandler(Exception)
    def error_inesperado(e):
        app.logger.exception("Error no controlado")
        return _error(500, "error_interno", "Ocurrió un error interno. Intente nuevamente.")

    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
