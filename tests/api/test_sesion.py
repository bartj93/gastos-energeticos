"""Pruebas del inicio de sesion simple (ADR-005). No tocan la base de datos salvo /api/salud."""
import pytest
from werkzeug.security import generate_password_hash

from app import create_app

USUARIO = "demo"
CLAVE = "clave-de-prueba-123"
CONFIG = {
    "LOGIN_REQUERIDO": "1",
    "APP_USUARIO": USUARIO,
    "APP_CLAVE_HASH": generate_password_hash(CLAVE),
    "SECRET_KEY": "clave-secreta-solo-para-pruebas",
}


@pytest.fixture
def cliente():
    # Una app nueva por prueba: el limitador de intentos vive en la app.
    return create_app(CONFIG).test_client()


def login(c, usuario=USUARIO, clave=CLAVE):
    return c.post("/api/sesion", json={"usuario": usuario, "clave": clave})


def test_login_correcto(cliente):
    r = login(cliente)
    assert r.status_code == 200
    assert r.get_json()["usuario"] == USUARIO
    cookie = r.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert cliente.get("/api/sesion").get_json()["usuario"] == USUARIO


def test_clave_incorrecta(cliente):
    r = login(cliente, clave="otra")
    assert r.status_code == 401
    assert r.get_json()["error"] == "credenciales_invalidas"


def test_usuario_incorrecto(cliente):
    assert login(cliente, usuario="otro").status_code == 401


def test_cuerpo_invalido_no_rompe(cliente):
    r = cliente.post("/api/sesion", data="no es json", content_type="text/plain")
    assert r.status_code == 401


def test_ruta_protegida_sin_sesion(cliente):
    for ruta in ("/api/comercios", "/api/alertas", "/api/ruta-inexistente"):
        r = cliente.get(ruta)
        assert r.status_code == 401
        assert r.get_json()["error"] == "no_autenticado"
    assert cliente.get("/api/sesion").status_code == 401


def test_ruta_protegida_con_sesion(cliente):
    login(cliente)
    assert cliente.get("/api/comercios").status_code == 200


def test_salud_sin_sesion(cliente):
    assert cliente.get("/api/salud").status_code == 200


def test_estaticos_sin_sesion(cliente):
    r = cliente.get("/")
    assert r.status_code == 200
    assert cliente.get("/vendor/chart.umd.min.js").status_code == 200
    r.close()


def test_cierre_de_sesion(cliente):
    login(cliente)
    assert cliente.delete("/api/sesion").status_code == 200
    assert cliente.get("/api/comercios").status_code == 401


def test_limite_de_intentos(cliente):
    for _ in range(5):
        assert login(cliente, clave="mala").status_code == 401
    r = login(cliente, clave="mala")
    assert r.status_code == 429
    assert r.get_json()["error"] == "demasiados_intentos"
    # Con el limite alcanzado tampoco se acepta la clave correcta.
    assert login(cliente).status_code == 429


def test_encabezados_de_seguridad(cliente):
    r = cliente.get("/api/salud")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Referrer-Policy"] == "same-origin"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]


@pytest.mark.parametrize("falta", ["SECRET_KEY", "APP_CLAVE_HASH", "APP_USUARIO"])
def test_arranque_rechazado_si_falta_configuracion(falta):
    config = dict(CONFIG, **{falta: ""})
    with pytest.raises(RuntimeError, match=falta):
        create_app(config)


def test_login_desactivado_localmente():
    c = create_app({"LOGIN_REQUERIDO": "0"}).test_client()
    r = c.get("/api/sesion")
    assert r.status_code == 200
    assert r.get_json() == {"usuario": None, "login_requerido": False}


def test_produccion_sin_login_rechazada():
    with pytest.raises(RuntimeError):
        create_app({"LOGIN_REQUERIDO": "0", "PRODUCCION": "1"})
