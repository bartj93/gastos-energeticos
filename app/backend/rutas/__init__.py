"""Blueprints de la API (un modulo por grupo de recursos)."""
from . import analisis, catalogo, movimientos, usuarios


def registrar(app):
    for modulo in (catalogo, movimientos, analisis, usuarios):
        app.register_blueprint(modulo.bp, url_prefix="/api")
