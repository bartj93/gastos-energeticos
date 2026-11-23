"""Pruebas de usuarios por comercio y de los roles ADMIN / DUENO (ADR-006).

Integracion contra la base real, con el inicio de sesion activo (captcha fijado con
monkeypatch, como en test_sesion.py). Los datos de cada prueba son propios (comercios
nuevos con nombres unicos); no dependen de los ids del seed. Los usuarios creados se
borran al terminar el modulo (y el seed vuelve a vaciar dbo.Usuario al final de la sesion).
"""
import os
import subprocess
import uuid

import pytest
from werkzeug.security import generate_password_hash

import captcha
from app import create_app

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

ADMIN_USUARIO = "admin-entorno"
ADMIN_CLAVE = "clave-admin-de-prueba-1"
CONFIG = {
    "LOGIN_REQUERIDO": "1",
    "APP_USUARIO": ADMIN_USUARIO,
    "APP_CLAVE_HASH": generate_password_hash(ADMIN_CLAVE),
    "SECRET_KEY": "clave-secreta-solo-para-pruebas",
}
CODIGO = "48213"
CLAVE_DUENO = "clave-dueno-123"
PERIODO = "2026-02"


def unico(prefijo="T"):
    return "%s-%s" % (prefijo, uuid.uuid4().hex[:10].upper())


def _limpiar_usuarios():
    r = subprocess.run(
        ["sqlcmd", "-S", "localhost", "-E", "-b", "-f", "65001", "-d", "GastosEnergeticos",
         "-Q", "DELETE FROM dbo.Usuario"],
        cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.fixture(scope="module", autouse=True)
def usuarios_limpios():
    _limpiar_usuarios()
    yield
    _limpiar_usuarios()


@pytest.fixture(autouse=True)
def captcha_fijo(monkeypatch):
    monkeypatch.setattr(captcha, "generar_codigo", lambda: CODIGO)


def entrar(c, usuario, clave, codigo=CODIGO):
    assert c.get("/api/sesion/desafio").status_code == 200
    return c.post("/api/sesion", json={"usuario": usuario, "clave": clave, "captcha": codigo})


def cliente_logueado(usuario, clave):
    """App nueva (limitador propio) con un cliente que ya inició sesión."""
    c = create_app(CONFIG).test_client()
    r = entrar(c, usuario, clave)
    assert r.status_code == 200, r.get_json()
    return c


@pytest.fixture
def admin():
    return cliente_logueado(ADMIN_USUARIO, ADMIN_CLAVE)


def crear_dueno(admin, comercio_id):
    nombre = unico("dueno").lower()
    r = admin.post("/api/usuarios", json={
        "nombre_usuario": nombre, "clave": CLAVE_DUENO, "rol": "DUENO", "comercio_id": comercio_id})
    assert r.status_code == 201, r.get_json()
    return r.get_json()


@pytest.fixture(scope="module")
def mundo(usuarios_limpios):
    """Dos comercios con sus datos (A: dos establecimientos; B: uno) y un dueño por comercio."""
    mp = pytest.MonkeyPatch()
    mp.setattr(captcha, "generar_codigo", lambda: CODIGO)
    try:
        adm = cliente_logueado(ADMIN_USUARIO, ADMIN_CLAVE)
        m = {}

        def post(ruta, cuerpo):
            r = adm.post("/api/" + ruta, json=cuerpo)
            assert r.status_code == 201, (ruta, r.get_json())
            return r.get_json()

        for letra in ("a", "b"):
            m["nombre_" + letra] = unico("Comercio " + letra.upper())
            m["c" + letra] = post("comercios", {"nombre": m["nombre_" + letra]})["id"]
        m["ea1"] = post("establecimientos", {"comercio_id": m["ca"], "nombre": unico("A1 central"),
                                             "presupuesto_mensual": 800000})["id"]
        m["ea2"] = post("establecimientos", {"comercio_id": m["ca"], "nombre": unico("A2 norte"),
                                             "presupuesto_mensual": 800000})["id"]
        m["eb1"] = post("establecimientos", {"comercio_id": m["cb"], "nombre": unico("B1 unico"),
                                             "presupuesto_mensual": 500000})["id"]
        m["ma1"] = post("medidores", {"establecimiento_id": m["ea1"], "codigo": unico("MA")})["id"]
        m["mb1"] = post("medidores", {"establecimiento_id": m["eb1"], "codigo": unico("MB")})["id"]
        for med in (m["ma1"], m["mb1"]):
            post("lecturas", {"medidor_id": med, "fecha": "2026-01-01", "valor_kwh": 100})
            post("lecturas", {"medidor_id": med, "fecha": "2026-02-01", "valor_kwh": 300})
        m["fa1"] = post("facturas", {"establecimiento_id": m["ea1"], "numero": unico("FA"),
                                     "periodo": PERIODO, "fecha_emision": "2026-02-10",
                                     "importe": 900000, "kwh_facturados": 200})["id"]
        m["fb1"] = post("facturas", {"establecimiento_id": m["eb1"], "numero": unico("FB"),
                                     "periodo": PERIODO, "fecha_emision": "2026-02-10",
                                     "importe": 700000, "kwh_facturados": 200})["id"]
        for est, monto in ((m["ea1"], 850000), (m["eb1"], 550000)):
            r = adm.put("/api/presupuestos", json={"establecimiento_id": est, "periodo": PERIODO,
                                                   "monto": monto})
            assert r.status_code == 200, r.get_json()
        m["dueno_a"] = crear_dueno(adm, m["ca"])
        m["dueno_b"] = crear_dueno(adm, m["cb"])
        return m
    finally:
        mp.undo()


@pytest.fixture
def dueno_a(mundo):
    return cliente_logueado(mundo["dueno_a"]["nombre_usuario"], CLAVE_DUENO)


@pytest.fixture
def dueno_b(mundo):
    return cliente_logueado(mundo["dueno_b"]["nombre_usuario"], CLAVE_DUENO)


# ------------------------------------------------------------------ gestion de usuarios
def test_admin_crea_duenos_y_estos_inician_sesion(mundo, dueno_a, dueno_b):
    sa = dueno_a.get("/api/sesion").get_json()
    assert (sa["usuario"], sa["rol"], sa["comercio_id"], sa["comercio_nombre"]) == (
        mundo["dueno_a"]["nombre_usuario"], "DUENO", mundo["ca"], mundo["nombre_a"])
    sb = dueno_b.get("/api/sesion").get_json()
    assert (sb["rol"], sb["comercio_id"], sb["comercio_nombre"]) == ("DUENO", mundo["cb"], mundo["nombre_b"])


def test_usuario_creado_tiene_forma_esperada(mundo):
    u = mundo["dueno_a"]
    assert set(u) == {"id", "nombre_usuario", "rol", "comercio_id", "comercio_nombre", "activo", "creado_en"}
    assert u["rol"] == "DUENO" and u["comercio_id"] == mundo["ca"] and u["activo"] is True
    assert u["comercio_nombre"] == mundo["nombre_a"]


def test_listado_de_usuarios_no_incluye_clave_hash(mundo, admin):
    r = admin.get("/api/usuarios")
    assert r.status_code == 200
    filas = r.get_json()
    ids = {f["id"] for f in filas}
    assert mundo["dueno_a"]["id"] in ids and mundo["dueno_b"]["id"] in ids
    for f in filas:
        assert "clave_hash" not in f and "clave" not in f
    assert "clave_hash" not in r.get_data(as_text=True)


def test_clave_minima_de_8_caracteres(mundo, admin):
    r = admin.post("/api/usuarios", json={"nombre_usuario": unico("corta").lower(), "clave": "1234567",
                                          "rol": "DUENO", "comercio_id": mundo["ca"]})
    assert r.status_code == 400 and r.get_json()["error"] == "validacion"
    r = admin.post("/api/usuarios", json={"nombre_usuario": unico("ok").lower(), "clave": "12345678",
                                          "rol": "DUENO", "comercio_id": mundo["ca"]})
    assert r.status_code == 201


def test_nombre_de_usuario_duplicado_409(mundo, admin):
    nombre = mundo["dueno_a"]["nombre_usuario"]
    for variante in (nombre, nombre.upper()):  # la colacion de la base no distingue mayusculas
        r = admin.post("/api/usuarios", json={"nombre_usuario": variante, "clave": CLAVE_DUENO,
                                              "rol": "DUENO", "comercio_id": mundo["cb"]})
        assert r.status_code == 409
        assert r.get_json()["error"] == "duplicado"


def test_nombre_igual_al_admin_de_entorno_409(admin):
    r = admin.post("/api/usuarios", json={"nombre_usuario": ADMIN_USUARIO, "clave": CLAVE_DUENO,
                                          "rol": "ADMIN"})
    assert r.status_code == 409 and r.get_json()["error"] == "duplicado"


@pytest.mark.parametrize("cuerpo", [
    {"nombre_usuario": "ab", "clave": CLAVE_DUENO, "rol": "ADMIN"},                       # nombre corto
    {"nombre_usuario": "x" * 51, "clave": CLAVE_DUENO, "rol": "ADMIN"},                   # nombre largo
    {"nombre_usuario": "sin-rol", "clave": CLAVE_DUENO},                                  # sin rol
    {"nombre_usuario": "rol-malo", "clave": CLAVE_DUENO, "rol": "JEFE"},                  # rol invalido
    {"nombre_usuario": "sin-clave", "rol": "ADMIN"},                                      # sin clave
    {"nombre_usuario": "dueno-sin-comercio", "clave": CLAVE_DUENO, "rol": "DUENO"},       # DUENO sin comercio
    {"nombre_usuario": "admin-con-comercio", "clave": CLAVE_DUENO, "rol": "ADMIN", "comercio_id": 1},
])
def test_validaciones_al_crear_usuario(admin, cuerpo):
    r = admin.post("/api/usuarios", json=cuerpo)
    assert r.status_code == 400, r.get_json()
    assert r.get_json()["error"] == "validacion"


def test_dueno_con_comercio_inexistente_404(admin):
    r = admin.post("/api/usuarios", json={"nombre_usuario": unico("fantasma").lower(),
                                          "clave": CLAVE_DUENO, "rol": "DUENO", "comercio_id": 99999999})
    assert r.status_code == 404


def test_usuario_admin_de_tabla_ve_todo(mundo, admin):
    nombre = unico("admin2").lower()
    r = admin.post("/api/usuarios", json={"nombre_usuario": nombre, "clave": CLAVE_DUENO, "rol": "ADMIN"})
    assert r.status_code == 201 and r.get_json()["comercio_id"] is None
    c = cliente_logueado(nombre, CLAVE_DUENO)
    s = c.get("/api/sesion").get_json()
    assert (s["rol"], s["comercio_id"], s["comercio_nombre"]) == ("ADMIN", None, None)
    ids = {x["id"] for x in c.get("/api/comercios").get_json()}
    assert {mundo["ca"], mundo["cb"]} <= ids
    assert c.get("/api/usuarios").status_code == 200


def test_editar_clave_rol_y_comercio(mundo, admin):
    u = crear_dueno(admin, mundo["ca"])
    r = admin.put("/api/usuarios/%d" % u["id"], json={"clave": "otra-clave-nueva-1"})
    assert r.status_code == 200 and "clave_hash" not in r.get_json()
    assert entrar(create_app(CONFIG).test_client(), u["nombre_usuario"], CLAVE_DUENO).status_code == 401
    assert entrar(create_app(CONFIG).test_client(), u["nombre_usuario"], "otra-clave-nueva-1").status_code == 200
    r = admin.put("/api/usuarios/%d" % u["id"], json={"clave": "corta"})
    assert r.status_code == 400
    r = admin.put("/api/usuarios/%d" % u["id"], json={"comercio_id": mundo["cb"]})
    assert r.status_code == 200 and r.get_json()["comercio_id"] == mundo["cb"]
    r = admin.put("/api/usuarios/%d" % u["id"], json={"rol": "ADMIN"})
    assert r.status_code == 200
    assert (r.get_json()["rol"], r.get_json()["comercio_id"]) == ("ADMIN", None)
    assert admin.put("/api/usuarios/%d" % u["id"], json={"comercio_id": mundo["ca"]}).status_code == 400
    assert admin.put("/api/usuarios/%d" % u["id"], json={}).status_code == 400
    assert admin.put("/api/usuarios/99999999", json={"activo": False}).status_code == 404


def test_no_se_puede_desactivar_al_propio_usuario_admin(admin):
    nombre = unico("admin3").lower()
    uid = admin.post("/api/usuarios", json={"nombre_usuario": nombre, "clave": CLAVE_DUENO,
                                            "rol": "ADMIN"}).get_json()["id"]
    c = cliente_logueado(nombre, CLAVE_DUENO)
    assert c.delete("/api/usuarios/%d" % uid).status_code == 400
    assert c.put("/api/usuarios/%d" % uid, json={"activo": False}).status_code == 400
    assert c.put("/api/usuarios/%d" % uid, json={"rol": "DUENO", "comercio_id": 1}).status_code == 400


def test_dueno_no_gestiona_usuarios(mundo, dueno_a):
    uid = mundo["dueno_b"]["id"]
    casos = [
        dueno_a.get("/api/usuarios"),
        dueno_a.post("/api/usuarios", json={"nombre_usuario": "intruso", "clave": CLAVE_DUENO, "rol": "ADMIN"}),
        dueno_a.put("/api/usuarios/%d" % uid, json={"activo": False}),
        dueno_a.delete("/api/usuarios/%d" % uid),
    ]
    for r in casos:
        assert r.status_code == 403
        assert r.get_json() == {"error": "prohibido",
                                "mensaje": "No tiene permiso para realizar esta acción."}


# ------------------------------------------------------------------ inicio de sesion
def test_login_con_usuario_inexistente_y_clave_mala_dan_el_mismo_mensaje(mundo):
    c = create_app(CONFIG).test_client()
    r1 = entrar(c, "no-existe-" + unico("x").lower(), CLAVE_DUENO)
    r2 = entrar(c, mundo["dueno_a"]["nombre_usuario"], "clave-equivocada")
    assert r1.status_code == r2.status_code == 401
    assert r1.get_json() == r2.get_json()
    assert r1.get_json()["error"] == "credenciales_invalidas"


def test_login_de_dueno_exige_captcha(mundo):
    c = create_app(CONFIG).test_client()
    r = entrar(c, mundo["dueno_a"]["nombre_usuario"], CLAVE_DUENO, codigo="00000")
    assert r.status_code == 400 and r.get_json()["error"] == "captcha_invalido"
    assert c.get("/api/comercios").status_code == 401


def test_usuario_desactivado_pierde_la_sesion_y_no_puede_volver(mundo, admin):
    u = crear_dueno(admin, mundo["ca"])
    c = cliente_logueado(u["nombre_usuario"], CLAVE_DUENO)
    assert c.get("/api/comercios").status_code == 200
    assert admin.delete("/api/usuarios/%d" % u["id"]).get_json()["activo"] is False
    r = c.get("/api/comercios")
    assert r.status_code == 401 and r.get_json()["error"] == "no_autenticado"
    assert c.get("/api/sesion").status_code == 401
    r = entrar(create_app(CONFIG).test_client(), u["nombre_usuario"], CLAVE_DUENO)
    assert r.status_code == 401 and r.get_json()["error"] == "credenciales_invalidas"
    # Reactivado, vuelve a entrar.
    assert admin.put("/api/usuarios/%d" % u["id"], json={"activo": True}).status_code == 200
    assert entrar(create_app(CONFIG).test_client(), u["nombre_usuario"], CLAVE_DUENO).status_code == 200


def test_comercio_desactivado_impide_el_login_y_corta_la_sesion(admin):
    cid = admin.post("/api/comercios", json={"nombre": unico("Comercio baja")}).get_json()["id"]
    u = crear_dueno(admin, cid)
    c = cliente_logueado(u["nombre_usuario"], CLAVE_DUENO)
    assert c.get("/api/establecimientos").status_code == 200
    assert admin.delete("/api/comercios/%d" % cid).status_code == 200
    assert c.get("/api/establecimientos").status_code == 401
    r = entrar(create_app(CONFIG).test_client(), u["nombre_usuario"], CLAVE_DUENO)
    assert r.status_code == 401 and r.get_json()["error"] == "credenciales_invalidas"
    # Al reactivar el comercio, el dueño vuelve a entrar.
    assert admin.put("/api/comercios/%d" % cid, json={"activo": True}).status_code == 200
    assert entrar(create_app(CONFIG).test_client(), u["nombre_usuario"], CLAVE_DUENO).status_code == 200


def test_cambio_de_rol_o_comercio_invalida_la_sesion_abierta(mundo, admin):
    u = crear_dueno(admin, mundo["ca"])
    c = cliente_logueado(u["nombre_usuario"], CLAVE_DUENO)
    assert c.get("/api/comercios").status_code == 200
    assert admin.put("/api/usuarios/%d" % u["id"], json={"comercio_id": mundo["cb"]}).status_code == 200
    assert c.get("/api/comercios").status_code == 401
    # Con la sesion nueva ve el comercio nuevo.
    c2 = cliente_logueado(u["nombre_usuario"], CLAVE_DUENO)
    assert [x["id"] for x in c2.get("/api/comercios").get_json()] == [mundo["cb"]]


def test_cierre_de_sesion_del_dueno(dueno_a):
    assert dueno_a.delete("/api/sesion").status_code == 200
    assert dueno_a.get("/api/comercios").status_code == 401


# ------------------------------------------------------------------ listas filtradas
def test_dueno_ve_solo_su_comercio_y_sus_establecimientos(mundo, dueno_a):
    comercios = dueno_a.get("/api/comercios").get_json()
    assert [c["id"] for c in comercios] == [mundo["ca"]]
    assert [c["id"] for c in dueno_a.get("/api/comercios?incluir_inactivos=1").get_json()] == [mundo["ca"]]
    ests = dueno_a.get("/api/establecimientos").get_json()
    assert {e["id"] for e in ests} == {mundo["ea1"], mundo["ea2"]}
    assert {e["comercio_id"] for e in ests} == {mundo["ca"]}
    assert {e["id"] for e in dueno_a.get("/api/establecimientos?comercio_id=%d" % mundo["ca"]).get_json()} \
        == {mundo["ea1"], mundo["ea2"]}


def test_el_administrador_si_ve_ambos_comercios(mundo, admin):
    ids = {c["id"] for c in admin.get("/api/comercios").get_json()}
    assert {mundo["ca"], mundo["cb"]} <= ids
    ests = {e["id"] for e in admin.get("/api/establecimientos").get_json()}
    assert {mundo["ea1"], mundo["ea2"], mundo["eb1"]} <= ests


def test_listas_de_medidores_lecturas_facturas_y_presupuestos(mundo, dueno_a, admin):
    meds = dueno_a.get("/api/medidores").get_json()
    assert [m["id"] for m in meds] == [mundo["ma1"]]
    assert [m["id"] for m in dueno_a.get("/api/medidores?establecimiento_id=%d" % mundo["ea1"]).get_json()] \
        == [mundo["ma1"]]
    lecs = dueno_a.get("/api/lecturas").get_json()
    assert lecs and {l["medidor_id"] for l in lecs} == {mundo["ma1"]}
    assert {l["medidor_id"] for l in admin.get("/api/lecturas").get_json()} >= {mundo["ma1"], mundo["mb1"]}
    facs = dueno_a.get("/api/facturas").get_json()
    assert mundo["fa1"] in {f["id"] for f in facs}
    assert {f["establecimiento_id"] for f in facs} <= {mundo["ea1"], mundo["ea2"]}
    assert mundo["fb1"] in {f["id"] for f in admin.get("/api/facturas").get_json()}
    pres = dueno_a.get("/api/presupuestos?establecimiento_id=%d" % mundo["ea1"]).get_json()
    assert [(p["periodo"], p["monto"]) for p in pres] == [(PERIODO, 850000)]


def _calcular_alertas(mundo, dueno_a, dueno_b):
    for c in (dueno_a, dueno_b):
        assert c.post("/api/analisis/alertas/calcular", json={"periodo": PERIODO}).status_code == 200


def test_lista_de_alertas_solo_de_sus_establecimientos(mundo, dueno_a, dueno_b, admin):
    _calcular_alertas(mundo, dueno_a, dueno_b)
    propias = dueno_a.get("/api/alertas").get_json()
    assert propias and {a["comercio_id"] for a in propias} == {mundo["ca"]}
    assert {a["establecimiento_id"] for a in propias} <= {mundo["ea1"], mundo["ea2"]}
    de_b = {a["establecimiento_id"] for a in admin.get("/api/alertas").get_json()}
    assert mundo["eb1"] in de_b and mundo["ea1"] in de_b
    assert dueno_a.get("/api/alertas?establecimiento_id=%d" % mundo["ea1"]).status_code == 200
    assert dueno_a.get("/api/alertas?comercio_id=%d" % mundo["ca"]).status_code == 200


def test_calcular_alertas_sin_establecimiento_solo_los_propios(mundo, dueno_a, admin):
    periodo = "2026-03"
    for est, num, importe in ((mundo["ea1"], unico("FA3"), 900000), (mundo["eb1"], unico("FB3"), 900000)):
        r = admin.post("/api/facturas", json={"establecimiento_id": est, "numero": num, "periodo": periodo,
                                              "fecha_emision": "2026-03-10", "importe": importe})
        assert r.status_code == 201
    r = dueno_a.post("/api/analisis/alertas/calcular", json={"periodo": periodo})
    assert r.status_code == 200
    ins = r.get_json()["insertadas"]
    assert ins, "se esperaba al menos una alerta (900000 > presupuesto 800000)"
    assert {a["establecimiento_id"] for a in ins} == {mundo["ea1"]}
    # El otro comercio no recibio alertas por la accion del dueño A.
    r = admin.get("/api/alertas?establecimiento_id=%d&periodo=%s" % (mundo["eb1"], periodo))
    assert r.get_json() == []
    # Con establecimiento propio explicito tambien funciona (idempotente: no duplica).
    r = dueno_a.post("/api/analisis/alertas/calcular", json={"periodo": periodo, "establecimiento_id": mundo["ea1"]})
    assert r.status_code == 200 and r.get_json()["insertadas"] == []


# ------------------------------------------------------------------ acceso cruzado
def _matriz(m):
    """(nombre, metodo, ruta, cuerpo) de peticiones del dueño A contra datos del comercio B."""
    eb1, mb1, fb1, cb, ea1, ma1, fa1 = m["eb1"], m["mb1"], m["fb1"], m["cb"], m["ea1"], m["ma1"], m["fa1"]
    q = "?establecimiento_id=%d" % eb1
    fac = {"numero": "X-1", "periodo": PERIODO, "fecha_emision": "2026-02-10", "importe": 1000}
    return [
        ("ver establecimiento", "get", "/api/establecimientos/%d" % eb1, None),
        ("editar establecimiento", "put", "/api/establecimientos/%d" % eb1, {"nombre": "Hackeado"}),
        ("desactivar establecimiento", "delete", "/api/establecimientos/%d" % eb1, None),
        ("ver comercio", "get", "/api/comercios/%d" % cb, None),
        ("editar comercio", "put", "/api/comercios/%d" % cb, {"nombre": "Hackeado"}),
        ("crear medidor", "post", "/api/medidores", {"establecimiento_id": eb1, "codigo": "HACK-1"}),
        ("listar medidores de otro", "get", "/api/medidores" + q, None),
        ("crear factura", "post", "/api/facturas", dict(fac, establecimiento_id=eb1)),
        ("factura propia con medidor ajeno", "post", "/api/facturas",
         dict(fac, establecimiento_id=ea1, medidor_id=mb1)),
        ("editar factura", "put", "/api/facturas/%d" % fb1, dict(fac, importe=1)),
        ("editar factura propia con medidor ajeno", "put", "/api/facturas/%d" % fa1,
         dict(fac, medidor_id=mb1)),
        ("eliminar factura", "delete", "/api/facturas/%d" % fb1, None),
        ("listar facturas de otro", "get", "/api/facturas" + q, None),
        ("crear lectura", "post", "/api/lecturas", {"medidor_id": mb1, "fecha": "2026-03-01", "valor_kwh": 500}),
        ("listar lecturas de otro", "get", "/api/lecturas?medidor_id=%d" % mb1, None),
        ("ver presupuestos", "get", "/api/presupuestos" + q, None),
        ("definir presupuesto", "put", "/api/presupuestos",
         {"establecimiento_id": eb1, "periodo": PERIODO, "monto": 1}),
        ("analisis consumo", "get", "/api/analisis/consumo" + q, None),
        ("comparar periodos", "get", "/api/analisis/comparar?tipo=periodos&establecimiento_id=%d"
         "&periodo_a=2026-01&periodo_b=2026-02" % eb1, None),
        ("comparar sucursales", "get", "/api/analisis/comparar?tipo=sucursales&comercio_id=%d&periodo=%s"
         % (cb, PERIODO), None),
        ("calcular alertas de otro", "post", "/api/analisis/alertas/calcular",
         {"periodo": PERIODO, "establecimiento_id": eb1}),
        ("alertas de otro establecimiento", "get", "/api/alertas" + q, None),
        ("alertas de otro comercio", "get", "/api/alertas?comercio_id=%d" % cb, None),
        ("consolidado de otro", "get", "/api/reportes/consolidado?desde=2026-01&hasta=2026-12&comercio_id=%d" % cb, None),
        ("csv de otro", "get", "/api/reportes/csv?desde=2026-01&hasta=2026-12&comercio_id=%d" % cb, None),
    ]


def test_acceso_a_ids_de_otro_comercio_da_404(mundo, dueno_a):
    for nombre, metodo, ruta, cuerpo in _matriz(mundo):
        kwargs = {"json": cuerpo} if cuerpo is not None else {}
        r = getattr(dueno_a, metodo)(ruta, **kwargs)
        assert r.status_code == 404, "%s: %s %s -> %s %s" % (nombre, metodo.upper(), ruta, r.status_code, r.get_data(as_text=True)[:200])
        assert r.get_json()["error"] == "no_encontrado"


def test_el_acceso_cruzado_no_modifico_nada(mundo, admin):
    test_acceso_a_ids_de_otro_comercio_da_404(mundo, cliente_logueado(mundo["dueno_a"]["nombre_usuario"], CLAVE_DUENO))
    est = admin.get("/api/establecimientos/%d" % mundo["eb1"]).get_json()
    assert est["activo"] is True and est["nombre"] != "Hackeado"
    assert admin.get("/api/comercios/%d" % mundo["cb"]).get_json()["nombre"] == mundo["nombre_b"]
    fb = [f for f in admin.get("/api/facturas?establecimiento_id=%d" % mundo["eb1"]).get_json()
          if f["id"] == mundo["fb1"]]
    assert fb and fb[0]["importe"] == 700000
    assert [m["codigo"] for m in admin.get("/api/medidores?establecimiento_id=%d" % mundo["eb1"]).get_json()
            ].count("HACK-1") == 0
    assert [(p["periodo"], p["monto"]) for p in admin.get(
        "/api/presupuestos?establecimiento_id=%d" % mundo["eb1"]).get_json()] == [(PERIODO, 550000)]
    assert len([l for l in admin.get("/api/lecturas?medidor_id=%d" % mundo["mb1"]).get_json()]) == 2


def test_dueno_b_tambien_queda_aislado(mundo, dueno_b):
    assert dueno_b.get("/api/establecimientos/%d" % mundo["ea1"]).status_code == 404
    assert dueno_b.get("/api/establecimientos/%d" % mundo["eb1"]).status_code == 200
    assert [e["id"] for e in dueno_b.get("/api/establecimientos").get_json()] == [mundo["eb1"]]


def test_id_inexistente_y_ajeno_son_indistinguibles(mundo, dueno_a):
    ajeno = dueno_a.get("/api/establecimientos/%d" % mundo["eb1"])
    inexistente = dueno_a.get("/api/establecimientos/99999999")
    assert ajeno.status_code == inexistente.status_code == 404
    assert ajeno.get_json() == inexistente.get_json()


def test_acciones_prohibidas_al_dueno_403(mundo, dueno_a):
    esperado = {"error": "prohibido", "mensaje": "No tiene permiso para realizar esta acción."}
    casos = [
        dueno_a.post("/api/comercios", json={"nombre": "Nuevo comercio"}),
        dueno_a.delete("/api/comercios/%d" % mundo["ca"]),
        dueno_a.put("/api/comercios/%d" % mundo["ca"], json={"activo": False}),
        dueno_a.post("/api/establecimientos", json={"comercio_id": mundo["cb"], "nombre": "Local ajeno"}),
    ]
    for r in casos:
        assert r.status_code == 403
        assert r.get_json() == esperado


def test_el_dueno_opera_normalmente_sobre_lo_suyo(mundo, dueno_a):
    # Establecimiento: sin comercio_id se usa el suyo.
    r = dueno_a.post("/api/establecimientos", json={"nombre": unico("Sucursal nueva")})
    assert r.status_code == 201 and r.get_json()["comercio_id"] == mundo["ca"]
    nuevo = r.get_json()["id"]
    r = dueno_a.post("/api/establecimientos", json={"comercio_id": mundo["ca"], "nombre": unico("Otra")})
    assert r.status_code == 201
    assert dueno_a.put("/api/establecimientos/%d" % nuevo, json={"sucursal": "Centro"}).status_code == 200
    assert dueno_a.delete("/api/establecimientos/%d" % nuevo).get_json()["activo"] is False
    # Su comercio: editar el nombre si, desactivarlo no.
    assert dueno_a.get("/api/comercios/%d" % mundo["ca"]).status_code == 200
    assert dueno_a.put("/api/comercios/%d" % mundo["ca"], json={"nombre": mundo["nombre_a"]}).status_code == 200
    # Medidor, lectura, factura y presupuesto sobre sus datos.
    r = dueno_a.post("/api/medidores", json={"establecimiento_id": mundo["ea2"], "codigo": unico("MA2")})
    assert r.status_code == 201
    r = dueno_a.post("/api/lecturas", json={"medidor_id": mundo["ma1"], "fecha": "2026-04-01", "valor_kwh": 400})
    assert r.status_code == 201
    r = dueno_a.post("/api/facturas", json={"establecimiento_id": mundo["ea1"], "medidor_id": mundo["ma1"],
                                            "numero": unico("FA4"), "periodo": "2026-04",
                                            "fecha_emision": "2026-04-10", "importe": 100000})
    assert r.status_code == 201
    fid = r.get_json()["id"]
    r = dueno_a.put("/api/facturas/%d" % fid, json={"numero": unico("FA4"), "periodo": "2026-04",
                                                     "fecha_emision": "2026-04-10", "importe": 120000})
    assert r.status_code == 200 and r.get_json()["importe"] == 120000
    assert dueno_a.delete("/api/facturas/%d" % fid).status_code == 200
    r = dueno_a.put("/api/presupuestos", json={"establecimiento_id": mundo["ea1"], "periodo": "2026-04", "monto": 900000})
    assert r.status_code == 200
    assert dueno_a.get("/api/analisis/consumo?establecimiento_id=%d" % mundo["ea1"]).status_code == 200
    assert dueno_a.get("/api/analisis/comparar?tipo=sucursales&comercio_id=%d&periodo=%s"
                       % (mundo["ca"], PERIODO)).status_code == 200


# ------------------------------------------------------------------ reportes
def test_reportes_limitados_al_comercio_del_dueno(mundo, dueno_a, dueno_b, admin):
    rango = "desde=2026-01&hasta=2026-12"
    filas = dueno_a.get("/api/reportes/consolidado?" + rango).get_json()
    assert filas and {f["comercio"] for f in filas} == {mundo["nombre_a"]}
    # Pedir explicitamente su propio comercio es valido.
    assert dueno_a.get("/api/reportes/consolidado?%s&comercio_id=%d" % (rango, mundo["ca"])).status_code == 200
    # El administrador, sin filtro, ve ambos.
    todos = {f["comercio"] for f in admin.get("/api/reportes/consolidado?" + rango).get_json()}
    assert {mundo["nombre_a"], mundo["nombre_b"]} <= todos


def test_csv_solo_contiene_el_comercio_del_dueno(mundo, dueno_a, admin):
    rango = "desde=2026-01&hasta=2026-12"
    r = dueno_a.get("/api/reportes/csv?" + rango)
    assert r.status_code == 200 and r.mimetype == "text/csv"
    texto = r.get_data(as_text=True)
    assert mundo["nombre_a"] in texto
    assert mundo["nombre_b"] not in texto
    assert mundo["nombre_b"] in admin.get("/api/reportes/csv?" + rango).get_data(as_text=True)
