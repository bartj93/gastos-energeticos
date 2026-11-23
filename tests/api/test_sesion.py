"""Pruebas del inicio de sesion (ADR-005, ADR-006) del administrador de entorno. Los usuarios
por comercio se prueban en test_usuarios.py."""
import base64
import re
import zlib

import pytest
from werkzeug.security import generate_password_hash

import captcha
from app import create_app

USUARIO = "demo"
CLAVE = "clave-de-prueba-123"
CONFIG = {
    "LOGIN_REQUERIDO": "1",
    "APP_USUARIO": USUARIO,
    "APP_CLAVE_HASH": generate_password_hash(CLAVE),
    "SECRET_KEY": "clave-secreta-solo-para-pruebas",
}


CODIGO = "48213"

# Sin inicio de sesion la aplicacion actua como ADMIN (ADR-006).
SESION_LOCAL = {"usuario": None, "login_requerido": False, "rol": "ADMIN",
                "comercio_id": None, "comercio_nombre": None}


@pytest.fixture
def cliente(monkeypatch):
    # Una app nueva por prueba: el limitador de intentos vive en la app.
    monkeypatch.setattr(captcha, "generar_codigo", lambda: CODIGO)
    return create_app(CONFIG).test_client()


def login(c, usuario=USUARIO, clave=CLAVE, codigo=CODIGO, pedir=True, **extra):
    """Pide un desafio nuevo (salvo pedir=False) y envia el inicio de sesion."""
    if pedir:
        assert c.get("/api/sesion/desafio").status_code == 200
    cuerpo = {"usuario": usuario, "clave": clave, "captcha": codigo}
    cuerpo.update(extra)
    return c.post("/api/sesion", json=cuerpo)


def test_login_correcto(cliente):
    r = login(cliente)
    assert r.status_code == 200
    assert r.get_json()["usuario"] == USUARIO
    cookie = r.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    sesion = cliente.get("/api/sesion").get_json()
    assert sesion["usuario"] == USUARIO
    assert (sesion["rol"], sesion["comercio_id"], sesion["comercio_nombre"]) == ("ADMIN", None, None)


def test_clave_incorrecta(cliente):
    r = login(cliente, clave="otra")
    assert r.status_code == 401
    assert r.get_json()["error"] == "credenciales_invalidas"


def test_usuario_incorrecto(cliente):
    assert login(cliente, usuario="otro").status_code == 401


def test_cuerpo_invalido_no_rompe(cliente):
    cliente.get("/api/sesion/desafio")
    r = cliente.post("/api/sesion", data="no es json", content_type="text/plain")
    assert r.status_code == 400
    assert r.get_json()["error"] == "captcha_invalido"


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


def test_fallos_de_captcha_cuentan_para_el_limite(cliente):
    for _ in range(5):
        assert login(cliente, codigo="00000").status_code == 400
    r = login(cliente)
    assert r.status_code == 429
    assert r.get_json()["error"] == "demasiados_intentos"


def test_desafio_devuelve_svg_sin_codigo_ni_texto(cliente):
    r = cliente.get("/api/sesion/desafio")
    assert r.status_code == 200
    datos = r.get_json()
    assert datos["vence_en_seg"] == 300
    prefijo = "data:image/svg+xml;base64,"
    assert datos["imagen"].startswith(prefijo)
    svg = base64.b64decode(datos["imagen"][len(prefijo):]).decode("utf-8")
    assert svg.startswith("<svg") and "<polyline" in svg
    assert "<text" not in svg
    assert CODIGO not in svg and CODIGO not in datos["imagen"]


def test_desafio_es_publico_y_no_guarda_el_codigo_en_la_cookie(cliente):
    r = cliente.get("/api/sesion/desafio")  # sin sesion: debe responder 200
    assert r.status_code == 200
    cookie = r.headers["Set-Cookie"]
    valor = cookie.split(";")[0].split("=", 1)[1]
    # Cookie de Flask: [.]carga_base64.firma.firma; con "." inicial la carga va comprimida (zlib).
    comprimida = valor.startswith(".")
    carga = valor.lstrip(".").split(".")[0]
    carga += "=" * (-len(carga) % 4)
    crudo = base64.urlsafe_b64decode(carga.encode("ascii"))
    contenido = (zlib.decompress(crudo) if comprimida else crudo).decode("utf-8", "replace")
    assert "captcha" in contenido
    assert CODIGO not in contenido
    assert CODIGO not in valor


def test_captcha_incorrecto(cliente):
    r = login(cliente, codigo="11111")
    assert r.status_code == 400
    assert r.get_json()["error"] == "captcha_invalido"
    assert cliente.get("/api/comercios").status_code == 401


def test_captcha_con_espacios_se_acepta(cliente):
    assert login(cliente, codigo="  %s " % CODIGO).status_code == 200


def test_captcha_vencido(cliente, monkeypatch):
    cliente.get("/api/sesion/desafio")
    ahora = captcha.ahora()
    monkeypatch.setattr(captcha, "ahora", lambda: ahora + captcha.VIGENCIA_SEG + 1)
    r = login(cliente, pedir=False)
    assert r.status_code == 400
    assert r.get_json()["error"] == "captcha_invalido"


def test_captcha_sirve_una_sola_vez(cliente):
    assert login(cliente, clave="mala").status_code == 401  # codigo correcto, clave mala
    # El mismo desafio ya no sirve: aunque ahora la clave sea buena, se pide uno nuevo.
    r = login(cliente, pedir=False)
    assert r.status_code == 400
    assert r.get_json()["error"] == "captcha_invalido"
    assert login(cliente).status_code == 200


def test_captcha_nuevo_reemplaza_al_anterior(cliente, monkeypatch):
    cliente.get("/api/sesion/desafio")
    monkeypatch.setattr(captcha, "generar_codigo", lambda: "99999")
    cliente.get("/api/sesion/desafio")
    assert login(cliente, pedir=False, codigo=CODIGO).status_code == 400
    cliente.get("/api/sesion/desafio")
    assert login(cliente, pedir=False, codigo="99999").status_code == 200


def test_campo_trampa_con_valor(cliente):
    r = login(cliente, sitio_web="http://spam.example")
    assert r.status_code == 400
    assert r.get_json()["error"] == "verificacion_fallida"
    assert cliente.get("/api/comercios").status_code == 401


def test_campo_trampa_vacio_se_acepta(cliente):
    assert login(cliente, sitio_web="").status_code == 200


def test_login_sin_pedir_desafio(cliente):
    r = login(cliente, pedir=False)
    assert r.status_code == 400
    assert r.get_json()["error"] == "captcha_invalido"


def test_captcha_ausente_en_el_cuerpo(cliente):
    cliente.get("/api/sesion/desafio")
    r = cliente.post("/api/sesion", json={"usuario": USUARIO, "clave": CLAVE})
    assert r.status_code == 400
    assert r.get_json()["error"] == "captcha_invalido"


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
    assert r.get_json() == SESION_LOCAL


def test_login_desactivado_no_exige_captcha():
    c = create_app({"LOGIN_REQUERIDO": "0"}).test_client()
    r = c.get("/api/sesion/desafio")
    assert r.status_code == 200
    assert r.get_json() == {"imagen": None, "vence_en_seg": 0}
    r = c.post("/api/sesion", json={})
    assert r.status_code == 200
    assert r.get_json() == SESION_LOCAL


def test_produccion_sin_login_rechazada():
    with pytest.raises(RuntimeError):
        create_app({"LOGIN_REQUERIDO": "0", "PRODUCCION": "1"})
