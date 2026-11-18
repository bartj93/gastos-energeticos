"""Reintentos de conexion con Azure SQL pausada (ADR-005, precisiones).

No usan la base real: se reemplaza pyodbc.connect por un doble que falla N veces.
"""
import pyodbc
import pytest

import basedatos
from app import create_app


class _Conexion:
    def cursor(self):
        return self

    def execute(self, *_):
        self.description = [("ok",)]
        return self

    def nextset(self):
        return False

    def fetchall(self):
        return [(1,)]

    def close(self):
        pass


@pytest.fixture
def azure(monkeypatch):
    """Simula el entorno de Azure (DB_USER definido) sin esperas reales."""
    monkeypatch.setenv("DB_USER", "usuario_prueba")
    monkeypatch.setattr(basedatos.time, "sleep", lambda _s: None)
    llamadas = {"n": 0}

    def preparar(fallos):
        def connect(*_a, **_k):
            llamadas["n"] += 1
            if llamadas["n"] <= fallos:
                raise pyodbc.OperationalError("HYT00", "Database is not currently available (40613)")
            return _Conexion()
        monkeypatch.setattr(basedatos.pyodbc, "connect", connect)
        return llamadas
    return preparar


def _cliente():
    return create_app({"LOGIN_REQUERIDO": "0"}).test_client()


def test_reintenta_hasta_que_la_base_despierta(azure):
    llamadas = azure(fallos=2)
    r = _cliente().get("/api/salud?bd=1")
    assert r.status_code == 200 and r.get_json()["bd"] == "ok"
    assert llamadas["n"] == 3


def test_base_no_disponible_responde_503(azure):
    llamadas = azure(fallos=99)
    r = _cliente().get("/api/comercios")
    assert r.status_code == 503
    assert r.get_json()["error"] == "bd_no_disponible"
    assert llamadas["n"] == basedatos.INTENTOS_AZURE


def test_salud_con_base_no_disponible(azure):
    azure(fallos=99)
    r = _cliente().get("/api/salud?bd=1")
    assert r.status_code == 503 and r.get_json() == {"estado": "error", "bd": "error"}
