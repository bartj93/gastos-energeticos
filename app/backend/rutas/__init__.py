"""Blueprints de la API (un modulo por grupo de recursos)."""
from . import analisis, catalogo, movimientos


def registrar(app):
    for modulo in (catalogo, movimientos, analisis):
        app.register_blueprint(modulo.bp, url_prefix="/api")
