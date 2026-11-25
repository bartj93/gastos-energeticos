"""Casos de prueba CP-01 a CP-14 (docs/pruebas/casos_de_prueba.md).

Los valores esperados se calcularon a mano a partir de db/06_seed_demo.sql
(ver los comentarios y docstrings), no copiando la salida del sistema.
"""
import csv
import io


def error(r, estado, codigo):
    cuerpo = r.get_json()
    assert r.status_code == estado, cuerpo
    assert cuerpo["error"] == codigo
    assert cuerpo["mensaje"]
    return cuerpo


def captura_error(sql, instruccion):
    """Ejecuta una instruccion T-SQL dentro de TRY/CATCH y devuelve (numero, mensaje) o ('OK', '')."""
    fila = sql("BEGIN TRY %s; SELECT 'OK', ''; END TRY BEGIN CATCH "
               "SELECT CAST(ERROR_NUMBER() AS VARCHAR(10)), ERROR_MESSAGE(); END CATCH" % instruccion)
    return fila[-1][0], fila[-1][1]


# ---------------------------------------------------------------- CP-01
def test_cp01_lectura_fecha_duplicada_rechazada(client, sql):
    """CP-01: medidor 1 ya tiene lectura el 2026-05-02; otra con esa fecha da 409 lectura_duplicada
    (SQL 50002) y no se agrega ninguna fila (siguen 7 lecturas)."""
    r = client.post("/api/lecturas", json={"medidor_id": 1, "fecha": "2026-05-02", "valor_kwh": 99999})
    error(r, 409, "lectura_duplicada")
    assert sql("SELECT COUNT(*) FROM dbo.Lectura WHERE medidor_id = 1") == [["7"]]
    numero, _ = captura_error(sql, "EXEC dbo.sp_registrar_lectura @medidor_id=1, @fecha='2026-05-02', @valor_kwh=99999")
    assert numero == "50002"


# ---------------------------------------------------------------- CP-02
def test_cp02_lectura_decreciente_rechazada(client, sql):
    """CP-02: ultima lectura del medidor 1 es 23828 (2026-10-02); 23000 el 2026-11-02 es menor y se
    rechaza con 409 lectura_decreciente (SQL 50003). Una lectura mayor si se acepta."""
    error(client.post("/api/lecturas", json={"medidor_id": 1, "fecha": "2026-11-02", "valor_kwh": 23000}),
          409, "lectura_decreciente")
    assert sql("SELECT COUNT(*) FROM dbo.Lectura WHERE medidor_id = 1") == [["7"]]
    numero, _ = captura_error(sql, "EXEC dbo.sp_registrar_lectura @medidor_id=1, @fecha='2026-11-02', @valor_kwh=23000")
    assert numero == "50003"
    # Contraste: 24000 > 23828 se acepta; consumo 24000 - 23828 = 172 en el periodo 2026-11.
    r = client.post("/api/lecturas", json={"medidor_id": 1, "fecha": "2026-11-02", "valor_kwh": 24000})
    assert r.status_code == 201
    assert (r.get_json()["consumo_kwh"], r.get_json()["periodo"]) == (172.0, "2026-11")


# ---------------------------------------------------------------- CP-03
def test_cp03_reinicio_de_medidor(client, nuevo):
    """CP-03: seed, medidor 2: lectura 2026-08-02 = 120 marcada reinicio -> consumo 120 (no 120 - 5950);
    la lectura siguiente (450) consume 450 - 120 = 330. Caso nuevo: 1000, 1350, reinicio 50 -> 50."""
    filas = client.get("/api/lecturas?medidor_id=2").get_json()
    por_fecha = {f["fecha"]: f for f in filas}
    assert por_fecha["2026-07-02"]["consumo_kwh"] == 330.0            # 5950 - 5620
    assert por_fecha["2026-08-02"]["es_reinicio"] is True
    assert por_fecha["2026-08-02"]["consumo_kwh"] == 120.0
    assert por_fecha["2026-09-02"]["consumo_kwh"] == 330.0            # 450 - 120
    mid = nuevo["medidor"]["id"]
    for fecha, valor in (("2027-01-01", 1000), ("2027-02-01", 1350)):
        assert client.post("/api/lecturas", json={
            "medidor_id": mid, "fecha": fecha, "valor_kwh": valor}).status_code == 201
    error(client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-03-01", "valor_kwh": 50}),
          409, "lectura_decreciente")
    r = client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-03-01", "valor_kwh": 50, "es_reinicio": True})
    assert r.status_code == 201 and r.get_json()["consumo_kwh"] == 50.0


# ---------------------------------------------------------------- CP-04
def test_cp04_consumo_entre_lecturas_consecutivas(client, sql):
    """CP-04: medidor 1: 11996 - 10000 = 1996 (2026-05), 14087 - 11996 = 2091 (2026-06). La primera lectura
    (2026-04-02) no tiene consumo. Casa Central 2026-05: 1996 + (5300 - 5000 = 300) = 2296 kWh."""
    filas = {f["fecha"]: f for f in client.get("/api/lecturas?medidor_id=1").get_json()}
    assert filas["2026-04-02"]["consumo_kwh"] is None
    assert (filas["2026-05-02"]["consumo_kwh"], filas["2026-05-02"]["periodo"]) == (1996.0, "2026-05")
    assert filas["2026-06-02"]["consumo_kwh"] == 2091.0
    assert sql("SELECT consumo_kwh FROM dbo.vw_consumo_lectura WHERE medidor_id=1 AND fecha='2026-06-02'") == [["2091.00"]]
    mensual = client.get("/api/analisis/consumo?establecimiento_id=1&desde=2026-05&hasta=2026-05").get_json()
    assert mensual[0]["consumo_kwh"] == 2296.0


# ---------------------------------------------------------------- CP-05
def test_cp05_total_mensual_de_facturas(client, sql):
    """CP-05: Local Unico (3) 2026-07: 218540 + 180104 = 398644 (2 facturas, 520 + 446 = 966 kWh).
    Casa Central (1), seis meses: 999931 + 1050015 + 1100098 + 1299997 + 1150182 + 1179797 = 6780020."""
    f = client.get("/api/analisis/consumo?establecimiento_id=3&desde=2026-07&hasta=2026-07").get_json()[0]
    assert (f["gasto_total"], f["cantidad_facturas"], f["kwh_facturados_total"]) == (398644, 2, 966.0)
    assert sql("SELECT gasto_total, cantidad_facturas FROM dbo.vw_gasto_mensual "
               "WHERE establecimiento_id=3 AND periodo='2026-07'") == [["398644", "2"]]
    filas = client.get("/api/analisis/consumo?establecimiento_id=1").get_json()
    assert sum(x["gasto_total"] for x in filas) == 6780020
    assert sql("SELECT SUM(importe) FROM dbo.Factura WHERE establecimiento_id=1") == [["6780020"]]


# ---------------------------------------------------------------- CP-06
def test_cp06_presupuesto_superado_genera_alerta(client, sql, nuevo):
    """CP-06: Casa Central 2026-08: 1299997 > 1200000 (excede en 99997) genera PRESUPUESTO; se borra la alerta
    del seed y se regenera. 2026-07 (1100098 <= 1200000) no genera. Limite: gasto igual al presupuesto no alerta."""
    assert sql("SELECT tipo FROM dbo.Alerta WHERE establecimiento_id=1 AND periodo='2026-08'") == [["PRESUPUESTO"]]
    sql("DELETE FROM dbo.Alerta WHERE establecimiento_id=1 AND periodo='2026-08' AND tipo='PRESUPUESTO'")
    r = client.post("/api/analisis/alertas/calcular", json={"periodo": "2026-08", "establecimiento_id": 1})
    ins = r.get_json()["insertadas"]
    assert [(a["tipo"], a["establecimiento_id"], a["periodo"]) for a in ins] == [("PRESUPUESTO", 1, "2026-08")]
    assert "1.299.997" in ins[0]["mensaje"] and "1.200.000" in ins[0]["mensaje"]
    assert client.post("/api/analisis/alertas/calcular",
                       json={"periodo": "2026-07", "establecimiento_id": 1}).get_json() == {"insertadas": []}
    # Limite con establecimiento nuevo (presupuesto 800000): 800000 no supera; 800001 si.
    est = nuevo["establecimiento"]["id"]
    client.post("/api/facturas", json={"establecimiento_id": est, "numero": "L-1", "periodo": "2027-01",
                                       "fecha_emision": "2027-01-28", "importe": 800000})
    assert client.post("/api/analisis/alertas/calcular",
                       json={"periodo": "2027-01", "establecimiento_id": est}).get_json() == {"insertadas": []}
    client.post("/api/facturas", json={"establecimiento_id": est, "numero": "L-2", "periodo": "2027-01",
                                       "fecha_emision": "2027-01-29", "importe": 1})
    ins = client.post("/api/analisis/alertas/calcular",
                      json={"periodo": "2027-01", "establecimiento_id": est}).get_json()["insertadas"]
    assert [a["tipo"] for a in ins] == ["PRESUPUESTO"]


# ---------------------------------------------------------------- CP-07
def test_cp07_calcular_alertas_dos_veces_no_duplica(client, sql, nuevo):
    """CP-07: con el seed (4 alertas en los establecimientos 1 a 3), recalcular los seis periodos no inserta
    nada y el conteo sigue en 4. Caso nuevo: 1.a ejecucion inserta 1, 2.a inserta 0, hay 1 fila."""
    antes = sql("SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id IN (1,2,3)")
    assert antes == [["4"]]
    for p in ("2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"):
        assert client.post("/api/analisis/alertas/calcular", json={"periodo": p}).get_json() == {"insertadas": []}
    assert sql("SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id IN (1,2,3)") == antes
    est = nuevo["establecimiento"]["id"]
    client.post("/api/facturas", json={"establecimiento_id": est, "numero": "D-1", "periodo": "2027-02",
                                       "fecha_emision": "2027-02-28", "importe": 900000})
    cuerpo = {"periodo": "2027-02", "establecimiento_id": est}
    assert len(client.post("/api/analisis/alertas/calcular", json=cuerpo).get_json()["insertadas"]) == 1
    assert client.post("/api/analisis/alertas/calcular", json=cuerpo).get_json() == {"insertadas": []}
    assert sql("SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id=%d" % est) == [["1"]]


# ---------------------------------------------------------------- CP-08
def test_cp08_aumento_mayor_al_umbral_genera_alerta(client, sql, nuevo):
    """CP-08: Sucursal Norte (2): 640200 -> 800032 = +159832; 159832 / 640200 = 24,97 % > 20 %: UMBRAL.
    Casa Central: 1100098 -> 1299997 = +199899; 199899 / 1100098 = 18,17 % (no).
    Local Unico: 398644 -> 439865 = +41221; 41221 / 398644 = 10,34 % (no).
    Limite: 100000 -> 120000 = 20 % exacto (no, comparacion estricta)."""
    assert sql("SELECT establecimiento_id FROM dbo.Alerta WHERE periodo='2026-08' AND tipo='UMBRAL'") == [["2"]]
    sql("DELETE FROM dbo.Alerta WHERE establecimiento_id=2 AND periodo='2026-08' AND tipo='UMBRAL'")
    ins = client.post("/api/analisis/alertas/calcular", json={"periodo": "2026-08"}).get_json()["insertadas"]
    assert [(a["establecimiento_id"], a["tipo"]) for a in ins] == [(2, "UMBRAL")]
    est = nuevo["establecimiento"]["id"]
    for periodo, importe in (("2027-03", 100000), ("2027-04", 120000)):
        client.post("/api/facturas", json={"establecimiento_id": est, "numero": "U-" + periodo,
                                           "periodo": periodo, "fecha_emision": periodo + "-28", "importe": importe})
    assert client.post("/api/analisis/alertas/calcular",
                       json={"periodo": "2027-04", "establecimiento_id": est}).get_json() == {"insertadas": []}


# ---------------------------------------------------------------- CP-09
def test_cp09_exportacion_csv(client):
    """CP-09: CSV de Comercio Demo B (2026-05 a 2026-10): BOM UTF-8, separador ';', 9 columnas, 6 filas.
    Fila 2026-07: 218540 + 180104 = 398644; consumo 3717 - 2751 = 966; costo estimado 966 * 180104 / 446 = 390091;
    presupuesto 500000; 0 alertas. Fila 2026-09: 469915; 5806 - 4727 = 1079; presupuesto 450000; 1 alerta (469915 > 450000).
    Se lee con el modulo csv (delimitador ';') como lo haria una hoja de calculo."""
    r = client.get("/api/reportes/csv?desde=2026-05&hasta=2026-10&comercio_id=2")
    assert r.status_code == 200 and r.headers["Content-Type"].startswith("text/csv")
    assert r.data.startswith(b"\xef\xbb\xbf")
    filas = list(csv.reader(io.StringIO(r.data.decode("utf-8-sig")), delimiter=";"))
    assert filas[0] == ["comercio", "establecimiento", "sucursal", "periodo", "gasto_total", "consumo_kwh",
                        "costo_estimado", "presupuesto_vigente", "cantidad_alertas"]
    datos = filas[1:]
    assert len(datos) == 6 and all(len(f) == 9 for f in datos)
    assert [f[3] for f in datos] == ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
    jul = next(f for f in datos if f[3] == "2026-07")
    assert (jul[0], jul[2], float(jul[4]), float(jul[5]), float(jul[6]), float(jul[7]), int(jul[8])) == \
        ("Comercio Demo B", "Local Único", 398644, 966, 390091, 500000, 0)
    sep = next(f for f in datos if f[3] == "2026-09")
    assert (float(sep[4]), float(sep[5]), float(sep[7]), int(sep[8])) == (469915, 1079, 450000, 1)


# ---------------------------------------------------------------- CP-10
def test_cp10_factura_numero_repetido_rechazada(client, sql):
    """CP-10: DEMO-A1-0005 ya existe en el establecimiento 1: repetirla da 409 duplicado y siguen 6
    facturas. El mismo numero en el establecimiento 2 si se acepta (unicidad por establecimiento)."""
    cuerpo = {"establecimiento_id": 1, "numero": "DEMO-A1-0005", "periodo": "2026-11",
              "fecha_emision": "2026-11-28", "importe": 1000}
    error(client.post("/api/facturas", json=cuerpo), 409, "duplicado")
    assert sql("SELECT COUNT(*) FROM dbo.Factura WHERE establecimiento_id=1") == [["6"]]
    assert client.post("/api/facturas", json=dict(cuerpo, establecimiento_id=2)).status_code == 201
    numero, _ = captura_error(sql, "INSERT INTO dbo.Factura (establecimiento_id, numero, periodo, fecha_emision, importe) "
                                   "VALUES (1, 'DEMO-A1-0005', '2026-11', '2026-11-28', 1000)")
    assert numero == "2627"


# ---------------------------------------------------------------- CP-11
def test_cp11_medidor_sin_establecimiento_o_codigo_duplicado(client, sql):
    """CP-11: sin establecimiento_id -> 400 validacion; establecimiento inexistente -> 404; codigo
    DEMO-A-001 repetido -> 409 duplicado. En la base: INSERT sin establecimiento falla (SQL 515, NOT NULL),
    con codigo repetido falla (SQL 2627) y con establecimiento inexistente falla (SQL 547); el conteo no cambia."""
    error(client.post("/api/medidores", json={"codigo": "SIN-EST"}), 400, "validacion")
    error(client.post("/api/medidores", json={"establecimiento_id": 999999, "codigo": "SIN-EST"}), 404, "no_encontrado")
    error(client.post("/api/medidores", json={"establecimiento_id": 1, "codigo": "DEMO-A-001"}), 409, "duplicado")
    antes = sql("SELECT COUNT(*) FROM dbo.Medidor")
    assert int(antes[0][0]) >= 4          # 4 del seed mas los que crean otras pruebas (fixture nuevo)
    assert captura_error(sql, "INSERT INTO dbo.Medidor (establecimiento_id, codigo) VALUES (NULL, 'X-NULO')")[0] == "515"
    assert captura_error(sql, "INSERT INTO dbo.Medidor (establecimiento_id, codigo) VALUES (1, 'DEMO-A-001')")[0] == "2627"
    assert captura_error(sql, "INSERT INTO dbo.Medidor (establecimiento_id, codigo) VALUES (999999, 'X-FK')")[0] == "547"
    assert sql("SELECT COUNT(*) FROM dbo.Medidor") == antes


# ---------------------------------------------------------------- CP-12
def test_cp12_establecimiento_desactivado(client, sql, nuevo):
    """CP-12: tras DELETE (baja logica) el establecimiento sale del listado, rechaza facturas, presupuestos
    y lecturas nuevas (400 validacion) y conserva su historial (1 factura y 1 lectura consultables).
    Ademas, sp_registrar_lectura rechaza un medidor inactivo con SQL 50001."""
    est, mid = nuevo["establecimiento"]["id"], nuevo["medidor"]["id"]
    assert client.post("/api/facturas", json={"establecimiento_id": est, "numero": "H-1", "periodo": "2027-05",
                                              "fecha_emision": "2027-05-28", "importe": 5000}).status_code == 201
    assert client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-05-01", "valor_kwh": 10}).status_code == 201
    assert client.delete("/api/establecimientos/%d" % est).get_json()["activo"] is False
    assert est not in [e["id"] for e in client.get("/api/establecimientos").get_json()]
    error(client.post("/api/facturas", json={"establecimiento_id": est, "numero": "H-2", "periodo": "2027-06",
                                             "fecha_emision": "2027-06-28", "importe": 5000}), 400, "validacion")
    error(client.put("/api/presupuestos", json={"establecimiento_id": est, "periodo": "2027-06", "monto": 9000}),
          400, "validacion")
    error(client.post("/api/lecturas", json={"medidor_id": mid, "fecha": "2027-06-01", "valor_kwh": 20}),
          400, "validacion")
    assert [f["numero"] for f in client.get("/api/facturas?establecimiento_id=%d" % est).get_json()] == ["H-1"]
    assert len(client.get("/api/lecturas?medidor_id=%d" % mid).get_json()) == 1
    assert est in [e["id"] for e in client.get("/api/establecimientos?incluir_inactivos=1").get_json()]
    # Medidor inactivo en el procedimiento (se restaura el estado al terminar).
    try:
        sql("UPDATE dbo.Medidor SET activo = 0 WHERE id = 4")
        numero, _ = captura_error(sql, "EXEC dbo.sp_registrar_lectura @medidor_id=4, @fecha='2026-11-02', @valor_kwh=7000")
        assert numero == "50001"
    finally:
        sql("UPDATE dbo.Medidor SET activo = 1 WHERE id = 4")
    assert sql("SELECT activo FROM dbo.Medidor WHERE id = 4") == [["1"]]
    assert sql("SELECT COUNT(*) FROM dbo.Lectura WHERE medidor_id = 4") == [["7"]]


# ---------------------------------------------------------------- CP-13
def test_cp13_comparacion_entre_sucursales(client):
    """CP-13: Comercio Demo A, 2026-08: Casa Central 1299997 - 1100098 = +199899 (199899 * 100 / 1100098 = 18,17 %);
    Norte 800032 - 640200 = +159832 (159832 * 100 / 640200 = 24,97 %). 2026-09: Casa Central 1150182 - 1299997 =
    -149815 (-149815 * 100 / 1299997 = -11,52 %); Norte 790015 - 800032 = -10017 (-10017 * 100 / 800032 = -1,25 %)."""
    filas = client.get("/api/analisis/comparar?tipo=sucursales&comercio_id=1&periodo=2026-08").get_json()
    assert [(f["establecimiento_id"], f["gasto_periodo"], f["gasto_anterior"], f["variacion_abs"], f["variacion_pct"])
            for f in filas] == [(1, 1299997, 1100098, 199899, 18.17), (2, 800032, 640200, 159832, 24.97)]
    filas = client.get("/api/analisis/comparar?tipo=sucursales&comercio_id=1&periodo=2026-09").get_json()
    assert [(f["gasto_periodo"], f["gasto_anterior"], f["variacion_abs"], f["variacion_pct"]) for f in filas] == \
        [(1150182, 1299997, -149815, -11.52), (790015, 800032, -10017, -1.25)]


# ---------------------------------------------------------------- CP-14
def test_cp14_totales_del_grafico_coinciden_con_la_vista(client, sql):
    """CP-14: los datos que alimentan el grafico de barras (/api/analisis/consumo, Casa Central) son
    999931, 1050015, 1100098, 1299997, 1150182, 1179797 (importes de las facturas del seed) y coinciden
    con vw_gasto_mensual. La comparacion con el objeto Chart.js de la pagina se registra en el documento."""
    esperado = [("2026-05", 999931), ("2026-06", 1050015), ("2026-07", 1100098),
                ("2026-08", 1299997), ("2026-09", 1150182), ("2026-10", 1179797)]
    api = [(f["periodo"], f["gasto_total"]) for f in client.get("/api/analisis/consumo?establecimiento_id=1&desde=2026-05&hasta=2026-10").get_json()]
    assert api == esperado
    vista = [(f[0], int(f[1])) for f in sql(
        "SELECT periodo, gasto_total FROM dbo.vw_gasto_mensual WHERE establecimiento_id = 1 ORDER BY periodo")]
    assert vista == esperado
