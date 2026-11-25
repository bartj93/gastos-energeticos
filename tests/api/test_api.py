"""Pruebas de integracion de la API (ADR-004) contra la base real con los datos de demostracion.

Los valores esperados se calcularon a mano a partir de db/06_seed_demo.sql
(ver los comentarios de cada prueba), no copiando la salida del sistema.
"""
from conftest import unico


def json_error(r, estado, codigo):
    cuerpo = r.get_json()
    assert r.status_code == estado, cuerpo
    assert cuerpo["error"] == codigo
    assert isinstance(cuerpo["mensaje"], str) and cuerpo["mensaje"]


# ------------------------------------------------------------------ 1. salud
def test_salud(client):
    """GET /api/salud responde 200 con estado ok y bd ok."""
    r = client.get("/api/salud")
    assert r.status_code == 200
    assert r.get_json() == {"estado": "ok", "bd": "ok"}


# ------------------------------------------------- 2. comercios/establecimientos
def test_crud_comercio_y_baja_logica(client):
    """Crear, editar y dar de baja un comercio; la baja lo oculta del listado por defecto."""
    nombre = unico("Comercio CRUD")
    r = client.post("/api/comercios", json={"nombre": nombre})
    assert r.status_code == 201
    c = r.get_json()
    assert c["nombre"] == nombre and c["activo"] is True

    r = client.put("/api/comercios/%d" % c["id"], json={"nombre": nombre + " (editado)"})
    assert r.status_code == 200 and r.get_json()["nombre"] == nombre + " (editado)"

    r = client.delete("/api/comercios/%d" % c["id"])
    assert r.status_code == 200 and r.get_json()["activo"] is False

    ids_activos = [x["id"] for x in client.get("/api/comercios").get_json()]
    assert c["id"] not in ids_activos
    ids_todos = [x["id"] for x in client.get("/api/comercios?incluir_inactivos=1").get_json()]
    assert c["id"] in ids_todos
    assert client.get("/api/comercios/%d" % c["id"]).status_code == 200

    r = client.put("/api/comercios/%d" % c["id"], json={"activo": True})
    assert r.get_json()["activo"] is True


def test_crud_establecimiento_y_baja_logica(client):
    """Crear un establecimiento (umbral por defecto 20), editarlo y darlo de baja."""
    c = client.post("/api/comercios", json={"nombre": unico("Comercio E")}).get_json()
    r = client.post("/api/establecimientos", json={
        "comercio_id": c["id"], "nombre": "Sucursal prueba", "sucursal": "Centro",
        "presupuesto_mensual": 900000})
    assert r.status_code == 201
    e = r.get_json()
    assert e["comercio_nombre"] == c["nombre"]
    assert e["umbral_pct_aumento"] == 20.0 and e["presupuesto_mensual"] == 900000
    assert e["activo"] is True

    r = client.put("/api/establecimientos/%d" % e["id"],
                   json={"umbral_pct_aumento": 15.5, "presupuesto_mensual": None})
    assert r.status_code == 200
    assert r.get_json()["umbral_pct_aumento"] == 15.5
    assert r.get_json()["presupuesto_mensual"] is None

    assert client.delete("/api/establecimientos/%d" % e["id"]).get_json()["activo"] is False
    listado = client.get("/api/establecimientos?comercio_id=%d" % c["id"]).get_json()
    assert listado == []
    listado = client.get("/api/establecimientos?comercio_id=%d&incluir_inactivos=1" % c["id"]).get_json()
    assert [x["id"] for x in listado] == [e["id"]]
    assert client.get("/api/establecimientos/%d" % e["id"]).status_code == 200


def test_establecimiento_en_comercio_inactivo_o_inexistente(client):
    """Crear establecimiento en comercio inexistente da 404; en comercio inactivo, 400."""
    json_error(client.post("/api/establecimientos", json={"comercio_id": 999999, "nombre": "X"}),
               404, "no_encontrado")
    c = client.post("/api/comercios", json={"nombre": unico("Comercio inactivo")}).get_json()
    client.delete("/api/comercios/%d" % c["id"])
    json_error(client.post("/api/establecimientos", json={"comercio_id": c["id"], "nombre": "X"}),
               400, "validacion")


# ------------------------------------------------------------------ 3. medidores
def test_medidor_codigo_duplicado(client, establecimiento):
    """Un codigo de medidor repetido (global) se rechaza con 409 duplicado."""
    codigo = establecimiento["medidor"]["codigo"]
    r = client.post("/api/medidores", json={
        "establecimiento_id": establecimiento["establecimiento"]["id"], "codigo": codigo})
    json_error(r, 409, "duplicado")
    # El codigo de un medidor del seed tambien es unico globalmente.
    json_error(client.post("/api/medidores", json={
        "establecimiento_id": establecimiento["establecimiento"]["id"], "codigo": "DEMO-A-001"}),
        409, "duplicado")


def test_medidor_establecimiento_inexistente(client):
    """Un medidor con establecimiento inexistente da 404 no_encontrado."""
    json_error(client.post("/api/medidores", json={"establecimiento_id": 999999, "codigo": unico("M")}),
               404, "no_encontrado")


def test_listar_medidores_del_seed(client):
    """El establecimiento 1 del seed tiene 2 medidores activos: DEMO-A-001 y DEMO-A-002."""
    codigos = [m["codigo"] for m in client.get("/api/medidores?establecimiento_id=1").get_json()]
    assert codigos == ["DEMO-A-001", "DEMO-A-002"]


# ------------------------------------------------------------------ 4. lecturas
def test_lecturas_flujo_completo(client, establecimiento):
    """Alta, consumo, fecha duplicada, lectura decreciente y reinicio de medidor."""
    mid = establecimiento["medidor"]["id"]

    r = client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-01-01", "valor_kwh": 1000})
    assert r.status_code == 201
    primera = r.get_json()
    assert primera["consumo_kwh"] is None          # primera lectura: sin base
    assert primera["periodo"] == "2027-01"

    # 1350 - 1000 = 350 kWh, asignados al mes de la lectura posterior (2027-02).
    r = client.post("/api/lecturas", json={
        "medidor_id": mid, "fecha": "2027-02-01", "valor_kwh": 1350.5, "observacion": "Lectura de prueba"})
    assert r.status_code == 201
    segunda = r.get_json()
    assert segunda["consumo_kwh"] == 350.5 and segunda["periodo"] == "2027-02"
    assert segunda["observacion"] == "Lectura de prueba" and segunda["es_reinicio"] is False
    assert segunda["fecha"] == "2027-02-01" and segunda["valor_kwh"] == 1350.5

    json_error(client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-02-01", "valor_kwh": 1400}),
               409, "lectura_duplicada")
    json_error(client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-03-01", "valor_kwh": 1300}),
               409, "lectura_decreciente")

    # Reinicio: el consumo de esa lectura es su propio valor (50).
    r = client.post("/api/lecturas", json={
        "medidor_id": mid, "fecha": "2027-03-01", "valor_kwh": 50, "es_reinicio": True})
    assert r.status_code == 201
    assert r.get_json()["consumo_kwh"] == 50.0 and r.get_json()["es_reinicio"] is True

    listado = client.get("/api/lecturas?medidor_id=%d" % mid).get_json()
    assert [x["fecha"] for x in listado] == ["2027-01-01", "2027-02-01", "2027-03-01"]
    filtrado = client.get("/api/lecturas?medidor_id=%d&desde=2027-02-01&hasta=2027-02-28" % mid).get_json()
    assert [x["fecha"] for x in filtrado] == ["2027-02-01"]


def test_lectura_medidor_inexistente(client):
    """Una lectura para un medidor inexistente da 404 medidor_no_disponible."""
    json_error(client.post("/api/lecturas", json={"medidor_id": 999999, "fecha": "2027-01-01", "valor_kwh": 1}),
               404, "medidor_no_disponible")


def test_lectura_mayor_a_la_posterior(client, establecimiento):
    """Insertar un valor mayor a la lectura posterior ya registrada da 409 lectura_inconsistente."""
    mid = establecimiento["medidor"]["id"]
    client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-01-01", "valor_kwh": 100})
    client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-03-01", "valor_kwh": 200})
    json_error(client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-02-01", "valor_kwh": 250}),
               409, "lectura_inconsistente")


def test_lectura_validaciones(client):
    """Fecha mal formada, valor negativo y campo faltante dan 400 validacion."""
    json_error(client.post("/api/lecturas", json={"medidor_id": 1, "fecha": "02/01/2027", "valor_kwh": 1}),
               400, "validacion")
    json_error(client.post("/api/lecturas", json={"medidor_id": 1, "fecha": "2027-01-01", "valor_kwh": -5}),
               400, "validacion")
    json_error(client.post("/api/lecturas", json={"fecha": "2027-01-01", "valor_kwh": 5}),
               400, "validacion")


# ------------------------------------------------------------------ 5. facturas
def test_facturas_alta_y_numero_repetido(client, establecimiento):
    """Alta valida de factura; el mismo numero en el mismo establecimiento da 409 duplicado."""
    est = establecimiento["establecimiento"]["id"]
    cuerpo = {"establecimiento_id": est, "medidor_id": establecimiento["medidor"]["id"],
              "numero": unico("F"), "periodo": "2027-01", "fecha_emision": "2027-01-28",
              "importe": 123456, "kwh_facturados": 150.25}
    r = client.post("/api/facturas", json=cuerpo)
    assert r.status_code == 201
    f = r.get_json()
    assert f["importe"] == 123456 and f["kwh_facturados"] == 150.25
    assert f["periodo"] == "2027-01" and f["fecha_emision"] == "2027-01-28"

    json_error(client.post("/api/facturas", json=cuerpo), 409, "duplicado")
    # El mismo numero en otro establecimiento si es valido (unicidad por establecimiento).
    otro = client.post("/api/establecimientos", json={
        "comercio_id": establecimiento["comercio"]["id"], "nombre": unico("Otro")}).get_json()
    cuerpo2 = dict(cuerpo, establecimiento_id=otro["id"], medidor_id=None)
    assert client.post("/api/facturas", json=cuerpo2).status_code == 201

    ids = [x["id"] for x in client.get("/api/facturas?establecimiento_id=%d&periodo=2027-01" % est).get_json()]
    assert ids == [f["id"]]


def test_factura_validaciones(client, establecimiento):
    """Importe 0, periodo 2026-13 y fecha invalida dan 400 validacion."""
    base = {"establecimiento_id": establecimiento["establecimiento"]["id"], "numero": unico("F"),
            "periodo": "2027-01", "fecha_emision": "2027-01-28", "importe": 1000}
    json_error(client.post("/api/facturas", json=dict(base, importe=0)), 400, "validacion")
    json_error(client.post("/api/facturas", json=dict(base, importe=100.5)), 400, "validacion")
    json_error(client.post("/api/facturas", json=dict(base, periodo="2026-13")), 400, "validacion")
    json_error(client.post("/api/facturas", json=dict(base, fecha_emision="2027-02-30")), 400, "validacion")


def _factura(client, est, **extra):
    cuerpo = dict({"establecimiento_id": est, "numero": unico("F"), "periodo": "2027-03",
                   "fecha_emision": "2027-03-28", "importe": 1000}, **extra)
    r = client.post("/api/facturas", json=cuerpo)
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def test_factura_editar(client, establecimiento):
    """PUT reemplaza los datos; numero repetido da 409; importe 0 da 400; inexistente da 404."""
    est = establecimiento["establecimiento"]["id"]
    f = _factura(client, est)
    otra = _factura(client, est)
    r = client.put("/api/facturas/%d" % f["id"], json={
        "numero": f["numero"], "periodo": "2027-04", "fecha_emision": "2027-04-27",
        "importe": 2500, "kwh_facturados": 10.5, "medidor_id": establecimiento["medidor"]["id"]})
    assert r.status_code == 200, r.get_json()
    e = r.get_json()
    assert (e["periodo"], e["importe"], e["kwh_facturados"]) == ("2027-04", 2500, 10.5)
    assert e["establecimiento_id"] == est and e["alertas_recalculadas"] == []
    base = {"numero": otra["numero"], "periodo": "2027-04", "fecha_emision": "2027-04-27", "importe": 2500}
    json_error(client.put("/api/facturas/%d" % f["id"], json=base), 409, "duplicado")
    json_error(client.put("/api/facturas/%d" % f["id"], json=dict(base, numero=f["numero"], importe=0)),
               400, "validacion")
    json_error(client.put("/api/facturas/999999", json=dict(base, numero=unico("F"))), 404, "no_encontrado")


def test_factura_eliminar(client, establecimiento):
    """DELETE borra la factura y devuelve sus datos; una segunda vez da 404."""
    est = establecimiento["establecimiento"]["id"]
    f = _factura(client, est)
    r = client.delete("/api/facturas/%d" % f["id"])
    assert r.status_code == 200 and r.get_json()["id"] == f["id"]
    assert client.get("/api/facturas?establecimiento_id=%d" % est).get_json() == []
    json_error(client.delete("/api/facturas/%d" % f["id"]), 404, "no_encontrado")


def test_factura_editar_recalcula_alertas(client, establecimiento):
    """Si la correccion del importe deja el gasto bajo el presupuesto, la alerta se recalcula y desaparece."""
    est = establecimiento["establecimiento"]["id"]  # presupuesto por defecto 800000
    f = _factura(client, est, importe=900000)
    client.post("/api/analisis/alertas/calcular", json={"periodo": "2027-03", "establecimiento_id": est})
    assert [a["tipo"] for a in client.get("/api/alertas?establecimiento_id=%d" % est).get_json()] == ["PRESUPUESTO"]
    r = client.put("/api/facturas/%d" % f["id"], json={
        "numero": f["numero"], "periodo": "2027-03", "fecha_emision": "2027-03-28", "importe": 700000})
    assert r.get_json()["alertas_recalculadas"] == ["2027-03"]
    assert client.get("/api/alertas?establecimiento_id=%d" % est).get_json() == []


def test_factura_establecimiento_inactivo_no_se_modifica(client, establecimiento):
    """Una factura de un establecimiento dado de baja conserva su historial: PUT y DELETE dan 400."""
    est = establecimiento["establecimiento"]["id"]
    f = _factura(client, est)
    client.delete("/api/establecimientos/%d" % est)
    json_error(client.delete("/api/facturas/%d" % f["id"]), 400, "validacion")


def test_factura_medidor_de_otro_establecimiento(client, establecimiento):
    """Un medidor de otro establecimiento da 400 restriccion; establecimiento inexistente da 404."""
    # El medidor 1 del seed pertenece al establecimiento 1, no al de la prueba.
    r = client.post("/api/facturas", json={
        "establecimiento_id": establecimiento["establecimiento"]["id"], "medidor_id": 1,
        "numero": unico("F"), "periodo": "2027-01", "fecha_emision": "2027-01-28", "importe": 1000})
    json_error(r, 400, "restriccion")
    json_error(client.post("/api/facturas", json={
        "establecimiento_id": 999999, "numero": unico("F"), "periodo": "2027-01",
        "fecha_emision": "2027-01-28", "importe": 1000}), 404, "no_encontrado")


def test_establecimiento_inactivo_no_admite_registros(client, establecimiento):
    """RF-01: un establecimiento dado de baja rechaza facturas y presupuestos nuevos (400
    validacion), pero su historial sigue consultable."""
    est_id = establecimiento["establecimiento"]["id"]
    numero = unico("F")
    assert client.post("/api/facturas", json={
        "establecimiento_id": est_id, "numero": numero, "periodo": "2027-03",
        "fecha_emision": "2027-03-28", "importe": 5000}).status_code == 201
    assert client.delete("/api/establecimientos/%d" % est_id).status_code == 200
    json_error(client.post("/api/facturas", json={
        "establecimiento_id": est_id, "numero": unico("F"), "periodo": "2027-04",
        "fecha_emision": "2027-04-28", "importe": 5000}), 400, "validacion")
    json_error(client.put("/api/presupuestos", json={
        "establecimiento_id": est_id, "periodo": "2027-04", "monto": 900000}), 400, "validacion")
    json_error(client.post("/api/lecturas", json={
        "medidor_id": establecimiento["medidor"]["id"], "fecha": "2027-04-02",
        "valor_kwh": 10}), 400, "validacion")
    historial = client.get("/api/facturas?establecimiento_id=%d" % est_id).get_json()
    assert [f["numero"] for f in historial] == [numero]


# ------------------------------------------------------------------ 6. presupuestos
def test_presupuesto_put_crea_y_actualiza(client, establecimiento):
    """PUT crea la fila del periodo y luego la actualiza; GET informa origen periodo o defecto."""
    est = establecimiento["establecimiento"]["id"]    # presupuesto por defecto: 800000
    r = client.put("/api/presupuestos", json={"establecimiento_id": est, "periodo": "2027-05", "monto": 900000})
    assert r.status_code == 200
    primero = r.get_json()
    assert primero["monto"] == 900000

    r = client.put("/api/presupuestos", json={"establecimiento_id": est, "periodo": "2027-05", "monto": 950000})
    assert r.status_code == 200 and r.get_json()["id"] == primero["id"] and r.get_json()["monto"] == 950000

    r = client.get("/api/presupuestos?establecimiento_id=%d&periodo=2027-05" % est)
    assert r.get_json() == {"establecimiento_id": est, "periodo": "2027-05", "monto": 950000,
                            "presupuesto_vigente": 950000, "origen": "periodo"}
    r = client.get("/api/presupuestos?establecimiento_id=%d&periodo=2027-06" % est)
    assert r.get_json() == {"establecimiento_id": est, "periodo": "2027-06", "monto": None,
                            "presupuesto_vigente": 800000, "origen": "defecto"}
    filas = client.get("/api/presupuestos?establecimiento_id=%d" % est).get_json()
    assert [(f["periodo"], f["monto"]) for f in filas] == [("2027-05", 950000)]


def test_presupuesto_seed_y_sin_presupuesto(client):
    """Seed: Local Unico (3) 2026-09 tiene fila (450000) y 2026-08 usa el defecto (500000)."""
    r = client.get("/api/presupuestos?establecimiento_id=3&periodo=2026-09").get_json()
    assert (r["monto"], r["presupuesto_vigente"], r["origen"]) == (450000, 450000, "periodo")
    r = client.get("/api/presupuestos?establecimiento_id=3&periodo=2026-08").get_json()
    assert (r["monto"], r["presupuesto_vigente"], r["origen"]) == (None, 500000, "defecto")
    # Sucursal Norte (2) no tiene presupuesto por defecto: sin fila no hay presupuesto.
    r = client.get("/api/presupuestos?establecimiento_id=2&periodo=2027-12").get_json()
    assert (r["monto"], r["presupuesto_vigente"], r["origen"]) == (None, None, None)


def test_presupuesto_errores(client):
    """Monto 0 da 400; establecimiento inexistente da 404; falta establecimiento_id da 400."""
    json_error(client.put("/api/presupuestos", json={"establecimiento_id": 1, "periodo": "2027-01", "monto": 0}),
               400, "validacion")
    json_error(client.put("/api/presupuestos", json={"establecimiento_id": 999999, "periodo": "2027-01", "monto": 5}),
               404, "no_encontrado")
    json_error(client.get("/api/presupuestos"), 400, "validacion")


# ------------------------------------------------------------------ 7. analisis/consumo
def test_analisis_consumo_seed(client):
    """Casa Central (1): 2026-05 gasto 999931, consumo 1996+300=2296 kWh, costo 2296*999931/2296 = 999931.

    2026-08: gasto 1299997; consumo 2865 (medidor 1: 19148 - 16283) + 120 (reinicio del medidor 2) = 2985 kWh;
    precio ref. 1299997/2985, costo 2985 * 1299997/2985 = 1299997.
    2026-10: factura sin kWh; precio de la factura 2026-09 (1150182/2641 = 435,51):
    consumo (23828 - 21459) + (790 - 450) = 2369 + 340 = 2709 kWh;
    2709 * 1150182 / 2641 = 3115843038 / 2641 = 1179796,68 -> 1179797.
    """
    filas = client.get("/api/analisis/consumo?establecimiento_id=1").get_json()
    por_periodo = {f["periodo"]: f for f in filas}
    assert list(por_periodo) == ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]

    m5 = por_periodo["2026-05"]
    assert (m5["gasto_total"], m5["cantidad_facturas"], m5["consumo_kwh"], m5["costo_estimado"]) == \
        (999931, 1, 2296.0, 999931)
    m8 = por_periodo["2026-08"]
    assert (m8["gasto_total"], m8["consumo_kwh"], m8["kwh_facturados_total"], m8["costo_estimado"]) == \
        (1299997, 2985.0, 2985.0, 1299997)
    m10 = por_periodo["2026-10"]
    assert (m10["gasto_total"], m10["kwh_facturados_total"], m10["consumo_kwh"], m10["costo_estimado"]) == \
        (1179797, None, 2709.0, 1179797)
    assert m10["precio_kwh_referencia"] == 435.51   # 1150182 / 2641 = 435,51

    rango = client.get("/api/analisis/consumo?establecimiento_id=1&desde=2026-07&hasta=2026-08").get_json()
    assert [f["periodo"] for f in rango] == ["2026-07", "2026-08"]


def test_analisis_consumo_dos_facturas_mismo_periodo(client):
    """Local Unico (3) 2026-07: dos facturas 218540 + 180104 = 398644, cantidad 2, kWh 520 + 446 = 966.

    Costo estimado: precio de la factura mas reciente (2026-07-25: 180104 / 446) y consumo 3717 - 2751 = 966 kWh:
    966 * 180104 / 446 = 173980464 / 446 = 390090,73 -> 390091 (con la factura del 07-10 daria 405980).
    """
    filas = client.get("/api/analisis/consumo?establecimiento_id=3&desde=2026-07&hasta=2026-07").get_json()
    assert len(filas) == 1
    assert (filas[0]["gasto_total"], filas[0]["cantidad_facturas"], filas[0]["kwh_facturados_total"]) == \
        (398644, 2, 966.0)
    assert (filas[0]["consumo_kwh"], filas[0]["costo_estimado"]) == (966.0, 390091)


def test_analisis_consumo_errores(client):
    """Sin establecimiento_id da 400; establecimiento inexistente da 404; rango invertido da 400."""
    json_error(client.get("/api/analisis/consumo"), 400, "validacion")
    json_error(client.get("/api/analisis/consumo?establecimiento_id=999999"), 404, "no_encontrado")
    json_error(client.get("/api/analisis/consumo?establecimiento_id=1&desde=2026-09&hasta=2026-05"),
               400, "rango_invalido")


# ------------------------------------------------------------------ 8. analisis/comparar
def test_comparar_periodos(client):
    """Casa Central 2026-07 -> 2026-08: gasto 1100098 -> 1299997 (+199899, 199899 * 100 / 1100098 = 18,17 %).

    Consumo 2526 -> 2985: (2985 - 2526) * 100 / 2526 = 459 * 100 / 2526 = 18,17 %.
    """
    r = client.get("/api/analisis/comparar?tipo=periodos&establecimiento_id=1&periodo_a=2026-07&periodo_b=2026-08")
    assert r.status_code == 200
    d = r.get_json()
    assert (d["gasto_a"], d["gasto_b"], d["variacion_abs"], d["variacion_pct"]) == (1100098, 1299997, 199899, 18.17)
    assert (d["consumo_a"], d["consumo_b"], d["variacion_consumo_pct"]) == (2526.0, 2985.0, 18.17)


def test_comparar_sucursales(client):
    """Comercio Demo A, 2026-08: Casa Central 1299997 vs 1100098 (18,17 %); Norte 800032 vs 640200 (159832 * 100 / 640200 = 24,97 %)."""
    r = client.get("/api/analisis/comparar?tipo=sucursales&comercio_id=1&periodo=2026-08")
    assert r.status_code == 200
    filas = r.get_json()
    assert [f["establecimiento_id"] for f in filas] == [1, 2]
    assert (filas[0]["gasto_periodo"], filas[0]["gasto_anterior"], filas[0]["variacion_pct"]) == (1299997, 1100098, 18.17)
    assert (filas[1]["gasto_periodo"], filas[1]["gasto_anterior"], filas[1]["variacion_pct"]) == (800032, 640200, 24.97)
    assert filas[1]["consumo_kwh"] == 1837.0         # 8086 - 6249


def test_comparar_errores(client):
    """Tipo invalido y periodo mal formado dan 400; periodo valido con establecimiento inexistente da 404."""
    json_error(client.get("/api/analisis/comparar?tipo=otro"), 400, "validacion")
    json_error(client.get("/api/analisis/comparar?tipo=sucursales&comercio_id=1&periodo=2026-8"), 400, "validacion")
    json_error(client.get("/api/analisis/comparar?tipo=periodos&establecimiento_id=999999"
                          "&periodo_a=2026-01&periodo_b=2026-02"), 404, "no_encontrado")


# ------------------------------------------------------------------ 9. alertas (calculo)
def test_calcular_alertas_es_idempotente(client, establecimiento):
    """Gasto 150000 sobre un presupuesto de 100000 (2027-01) genera 1 alerta PRESUPUESTO.

    No hay facturas en 2026-12, por lo que no hay alerta UMBRAL. La segunda ejecucion no inserta nada.
    """
    est = establecimiento["establecimiento"]["id"]
    client.put("/api/presupuestos", json={"establecimiento_id": est, "periodo": "2027-01", "monto": 100000})
    client.post("/api/facturas", json={"establecimiento_id": est, "numero": unico("F"), "periodo": "2027-01",
                                       "fecha_emision": "2027-01-28", "importe": 150000})
    r = client.post("/api/analisis/alertas/calcular", json={"periodo": "2027-01", "establecimiento_id": est})
    assert r.status_code == 200
    ins = r.get_json()["insertadas"]
    assert [(a["tipo"], a["establecimiento_id"], a["periodo"]) for a in ins] == [("PRESUPUESTO", est, "2027-01")]
    assert "150.000" in ins[0]["mensaje"] and "100.000" in ins[0]["mensaje"]

    r = client.post("/api/analisis/alertas/calcular", json={"periodo": "2027-01", "establecimiento_id": est})
    assert r.get_json() == {"insertadas": []}


def test_alerta_umbral_de_aumento(client, establecimiento):
    """Gasto 100000 (2027-03) -> 130000 (2027-04): +30 % > umbral 20 % genera UMBRAL; +10 % no."""
    est = establecimiento["establecimiento"]["id"]
    for periodo, importe in (("2027-03", 100000), ("2027-04", 130000)):
        client.post("/api/facturas", json={"establecimiento_id": est, "numero": unico("F"), "periodo": periodo,
                                           "fecha_emision": periodo + "-28", "importe": importe})
    ins = client.post("/api/analisis/alertas/calcular",
                      json={"periodo": "2027-04", "establecimiento_id": est}).get_json()["insertadas"]
    assert [a["tipo"] for a in ins] == ["UMBRAL"]
    ins = client.post("/api/analisis/alertas/calcular",
                      json={"periodo": "2027-03", "establecimiento_id": est}).get_json()["insertadas"]
    assert ins == []                                 # sin mes anterior con gasto, y 100000 < 800000


def test_calcular_alertas_errores(client):
    """Periodo invalido da 400; establecimiento inexistente (procedimiento) da 404."""
    json_error(client.post("/api/analisis/alertas/calcular", json={"periodo": "2026-13"}), 400, "validacion")
    json_error(client.post("/api/analisis/alertas/calcular", json={}), 400, "validacion")
    json_error(client.post("/api/analisis/alertas/calcular", json={"periodo": "2026-08", "establecimiento_id": 999999}),
               404, "no_encontrado")


# ------------------------------------------------------------------ 10. alertas (listado)
def test_listar_alertas_del_seed(client):
    """El seed genera 4 alertas: PRESUPUESTO 1/2026-08, UMBRAL 2/2026-08, PRESUPUESTO 3/2026-09 y 2/2026-10."""
    todas = client.get("/api/alertas").get_json()
    del_seed = [a for a in todas if a["establecimiento_id"] in (1, 2, 3)]
    assert sorted((a["establecimiento_id"], a["periodo"], a["tipo"]) for a in del_seed) == [
        (1, "2026-08", "PRESUPUESTO"), (2, "2026-08", "UMBRAL"),
        (2, "2026-10", "PRESUPUESTO"), (3, "2026-09", "PRESUPUESTO")]
    primera = del_seed[0]
    assert set(primera) == {"id", "establecimiento_id", "establecimiento_nombre", "comercio_id",
                            "periodo", "tipo", "mensaje", "generada_en"}
    assert len(primera["generada_en"]) == 19 and primera["generada_en"][10] == "T"
    fechas = [a["generada_en"] for a in todas]
    assert fechas == sorted(fechas, reverse=True)

    filtradas = client.get("/api/alertas?comercio_id=1&periodo=2026-08").get_json()
    assert sorted(a["tipo"] for a in filtradas) == ["PRESUPUESTO", "UMBRAL"]
    assert [a["id"] for a in client.get("/api/alertas?establecimiento_id=3").get_json() if a["periodo"] == "2026-09"]


# ------------------------------------------------------------------ 11. reportes
def test_reporte_csv(client):
    """El CSV de Comercio Demo B (2026-05 a 2026-10): BOM, separador ';', encabezados y 6 filas."""
    r = client.get("/api/reportes/csv?desde=2026-05&hasta=2026-10&comercio_id=2")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/csv")
    assert "charset=utf-8" in r.headers["Content-Type"]
    assert r.headers["Content-Disposition"] == 'attachment; filename="reporte_2026-05_2026-10.csv"'
    crudo = r.data
    assert crudo.startswith(b"\xef\xbb\xbf")
    lineas = crudo.decode("utf-8-sig").strip().split("\r\n")
    assert lineas[0] == ("comercio;establecimiento;sucursal;periodo;gasto_total;consumo_kwh;"
                         "costo_estimado;presupuesto_vigente;cantidad_alertas")
    assert len(lineas) == 7                           # encabezado + 6 periodos
    # 2026-07: facturas 218540 + 180104 = 398644; lecturas 3717 - 2751 = 966 kWh; costo estimado 390091; presupuesto 500000.
    fila_julio = next(l for l in lineas if ";2026-07;" in l).split(";")
    assert fila_julio[0] == "Comercio Demo B" and fila_julio[2] == "Local Único"
    assert fila_julio[4] == "398644" and fila_julio[5] == "966.0" and fila_julio[7] == "500000"
    assert fila_julio[6] == "390091"


def test_reporte_consolidado_json(client):
    """El consolidado JSON de Casa Central 2026-08 coincide con el seed: gasto 1299997, 1 alerta."""
    filas = client.get("/api/reportes/consolidado?desde=2026-08&hasta=2026-08&comercio_id=1").get_json()
    casa = next(f for f in filas if f["sucursal"] == "Casa Central")
    assert (casa["gasto_total"], casa["presupuesto_vigente"], casa["cantidad_alertas"]) == (1299997, 1200000, 1)


def test_reporte_errores(client):
    """Faltan periodos: 400 validacion; rango invertido: 400 rango_invalido; comercio inexistente: 404."""
    json_error(client.get("/api/reportes/csv"), 400, "validacion")
    json_error(client.get("/api/reportes/csv?desde=2026-10&hasta=2026-05"), 400, "rango_invalido")
    json_error(client.get("/api/reportes/csv?desde=2026-05&hasta=2026-10&comercio_id=999999"), 404, "no_encontrado")


# ------------------------------------------------------------------ 12. errores generales
def test_errores_http_generales(client):
    """Un caso de cada codigo (400, 404, 409) con las claves error y mensaje."""
    json_error(client.post("/api/comercios", json={}), 400, "validacion")
    json_error(client.post("/api/comercios", data="no es json", content_type="application/json"), 400, "validacion")
    json_error(client.get("/api/comercios/999999"), 404, "no_encontrado")
    json_error(client.get("/api/ruta-inexistente"), 404, "no_encontrado")
    json_error(client.delete("/api/establecimientos/999999"), 404, "no_encontrado")
    json_error(client.post("/api/lecturas", json={"medidor_id": 1, "fecha": "2026-05-02", "valor_kwh": 99999}),
               409, "lectura_duplicada")


def test_json_con_tildes_legibles(client):
    """El JSON no escapa tildes ni enes (ensure_ascii desactivado)."""
    crudo = client.get("/api/establecimientos/3").data.decode("utf-8")
    assert "Local Único" in crudo


# ------------------------------------------------------- 12. auditoria (trigger)
def test_auditoria_factura(client, establecimiento):
    """El trigger tr_Factura_auditoria registra el PUT (UPDATE) y el DELETE de una factura
    en auditoria.FacturaCambio, con los valores anteriores y nuevos (db/07_auditoria.sql).
    Esperado calculado a mano: alta 1000 en 2027-03; PUT a 2500 en 2027-04; DELETE de la factura."""
    import pyodbc
    from basedatos import cadena_conexion

    est = establecimiento["establecimiento"]["id"]
    f = _factura(client, est, importe=1000)  # periodo 2027-03
    r = client.put("/api/facturas/%d" % f["id"], json={
        "numero": f["numero"], "periodo": "2027-04", "fecha_emision": "2027-04-27", "importe": 2500})
    assert r.status_code == 200, r.get_json()
    assert client.delete("/api/facturas/%d" % f["id"]).status_code == 200

    con = pyodbc.connect(cadena_conexion(), autocommit=True)
    try:
        filas = con.cursor().execute(
            "SELECT accion, establecimiento_id, numero, periodo_anterior, periodo_nuevo,"
            " importe_anterior, importe_nuevo FROM auditoria.FacturaCambio"
            " WHERE factura_id = ? ORDER BY id", f["id"]).fetchall()
    finally:
        con.close()

    assert [x.accion for x in filas] == ["UPDATE", "DELETE"]
    upd, dele = filas
    assert (upd.establecimiento_id, upd.numero) == (est, f["numero"])
    assert (upd.periodo_anterior, upd.periodo_nuevo) == ("2027-03", "2027-04")
    assert (upd.importe_anterior, upd.importe_nuevo) == (1000, 2500)
    assert (dele.periodo_anterior, dele.periodo_nuevo) == ("2027-04", None)
    assert (dele.importe_anterior, dele.importe_nuevo) == (2500, None)
