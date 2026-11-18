"""Fixtures de las pruebas de la API (integracion contra la base real GastosEnergeticos)."""
import os
import subprocess
import sys
import uuid

import pytest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "app", "backend"))

from app import create_app  # noqa: E402


def _recargar_seed():
    r = subprocess.run(
        ["sqlcmd", "-S", "localhost", "-E", "-b", "-f", "65001", "-i", "db/06_seed_demo.sql"],
        cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, "No se pudo cargar db/06_seed_demo.sql: %s %s" % (r.stdout, r.stderr)


@pytest.fixture(scope="session", autouse=True)
def datos_demo():
    """Recarga los datos de demostracion al inicio (estado conocido) y al final
    (para no dejar en la base los comercios y facturas creados por las pruebas)."""
    _recargar_seed()
    yield
    _recargar_seed()


@pytest.fixture(scope="session")
def client(datos_demo):
    # El inicio de sesion (ADR-005) se prueba en test_sesion.py; aqui se desactiva.
    return create_app({"LOGIN_REQUERIDO": "0"}).test_client()


def unico(prefijo="T"):
    return "%s-%s" % (prefijo, uuid.uuid4().hex[:10].upper())


@pytest.fixture
def establecimiento(client):
    """Comercio + establecimiento nuevos (presupuesto por defecto 800000) y un medidor."""
    c = client.post("/api/comercios", json={"nombre": unico("Comercio prueba")}).get_json()
    e = client.post("/api/establecimientos", json={
        "comercio_id": c["id"], "nombre": unico("Local prueba"), "presupuesto_mensual": 800000,
    }).get_json()
    m = client.post("/api/medidores", json={
        "establecimiento_id": e["id"], "codigo": unico("MED")}).get_json()
    return {"comercio": c, "establecimiento": e, "medidor": m}
