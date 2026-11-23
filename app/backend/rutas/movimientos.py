"""Lecturas, facturas y presupuestos (RF-03, RF-04, RF-08)."""
from flask import Blueprint, jsonify, request

import acceso
import validacion as v
from basedatos import ApiError, consultar, consultar_una, ejecutar, llamar, numero_error

bp = Blueprint("movimientos", __name__)

SQL_LECTURA = """
    SELECT l.id, l.medidor_id, l.fecha, l.valor_kwh, l.es_reinicio, l.observacion,
           c.periodo, c.consumo_kwh
    FROM dbo.Lectura AS l
    JOIN dbo.vw_consumo_lectura AS c ON c.lectura_id = l.id"""
SQL_FACTURA = """
    SELECT id, establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados
    FROM dbo.Factura"""


def _existe_establecimiento(est_id, para_registro=False):
    """404 si no existe. Con para_registro=True exige además que esté activo (RF-01:
    un establecimiento inactivo no admite nuevos registros pero conserva su historial)."""
    fila = consultar_una("SELECT id, activo FROM dbo.Establecimiento WHERE id = ?", (est_id,))
    if fila is None:
        raise ApiError(404, "no_encontrado", "El establecimiento indicado no existe.")
    if para_registro and not fila["activo"]:
        raise v.error("El establecimiento indicado está inactivo y no admite nuevos registros.")


# ------------------------------------------------------------------- lecturas
@bp.get("/lecturas")
def listar_lecturas():
    condiciones, params = [], []
    medidor = v.id_consulta("medidor_id")
    if medidor:
        acceso.medidor(medidor)
        condiciones.append("l.medidor_id = ?")
        params.append(medidor)
    acceso.agregar(condiciones, params, acceso.condicion_medidores("l.medidor_id"))
    desde, hasta = v.fecha_consulta("desde"), v.fecha_consulta("hasta")
    if desde:
        condiciones.append("l.fecha >= ?")
        params.append(desde)
    if hasta:
        condiciones.append("l.fecha <= ?")
        params.append(hasta)
    if desde and hasta and desde > hasta:
        raise ApiError(400, "rango_invalido", "La fecha inicial no puede ser posterior a la final.")
    sql = SQL_LECTURA + (" WHERE " + " AND ".join(condiciones) if condiciones else "")
    return jsonify(consultar(sql + " ORDER BY l.medidor_id, l.fecha", params))


@bp.post("/lecturas")
def registrar_lectura():
    d = v.cuerpo()
    medidor_id = v.entero(d, "medidor_id", obligatorio=True, maximo=2147483647)
    fecha = v.fecha(d.get("fecha"))
    valor = v.decimal(d, "valor_kwh", obligatorio=True, minimo=0)
    es_reinicio = v.booleano(d, "es_reinicio") or False
    observacion = v.texto(d, "observacion", maximo=300)
    acceso.medidor(medidor_id)
    # RF-01: un medidor de un establecimiento inactivo no admite lecturas nuevas.
    # (Si el medidor no existe o esta inactivo, lo rechaza el procedimiento con 50001.)
    est = consultar_una(
        "SELECT e.activo FROM dbo.Medidor AS m JOIN dbo.Establecimiento AS e"
        " ON e.id = m.establecimiento_id WHERE m.id = ?", (medidor_id,))
    if est is not None and not est["activo"]:
        raise v.error("El medidor pertenece a un establecimiento inactivo y no admite nuevas lecturas.")
    # Unica via de insercion: sp_registrar_lectura (sin transaccion propia, ADR-003 5).
    filas = llamar("sp_registrar_lectura", medidor_id, fecha, valor, es_reinicio, observacion)
    nueva = consultar_una(SQL_LECTURA + " WHERE l.id = ?", (filas[0]["id"],))
    return jsonify(nueva), 201


# ------------------------------------------------------------------- facturas
@bp.get("/facturas")
def listar_facturas():
    condiciones, params = [], []
    est = v.id_consulta("establecimiento_id")
    if est:
        acceso.establecimiento(est)
        condiciones.append("establecimiento_id = ?")
        params.append(est)
    acceso.agregar(condiciones, params, acceso.condicion_establecimientos("establecimiento_id"))
    per = v.periodo_consulta("periodo")
    if per:
        condiciones.append("periodo = ?")
        params.append(per)
    sql = SQL_FACTURA + (" WHERE " + " AND ".join(condiciones) if condiciones else "")
    return jsonify(consultar(sql + " ORDER BY periodo, fecha_emision, id", params))


@bp.post("/facturas")
def registrar_factura():
    d = v.cuerpo()
    est_id = v.entero(d, "establecimiento_id", obligatorio=True, maximo=2147483647)
    medidor_id = v.entero(d, "medidor_id", maximo=2147483647)
    numero = v.texto(d, "numero", obligatorio=True, maximo=30)
    periodo = v.periodo(d.get("periodo"))
    emision = v.fecha(d.get("fecha_emision"), "fecha_emision")
    importe = v.entero(d, "importe", obligatorio=True)
    kwh = v.decimal(d, "kwh_facturados", minimo=0)
    acceso.establecimiento(est_id)
    if medidor_id is not None:
        acceso.medidor(medidor_id)
    _existe_establecimiento(est_id, para_registro=True)
    if medidor_id is not None and consultar_una(
            "SELECT id FROM dbo.Medidor WHERE id = ?", (medidor_id,)) is None:
        raise ApiError(404, "no_encontrado", "El medidor indicado no existe.")
    fila = consultar_una(
        "INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision,"
        " importe, kwh_facturados) OUTPUT inserted.id AS id VALUES (?, ?, ?, ?, ?, ?, ?)",
        (est_id, medidor_id, numero, periodo, emision, importe, kwh))
    return jsonify(consultar_una(SQL_FACTURA + " WHERE id = ?", (fila["id"],))), 201


def _factura_modificable(id_):
    """404 si no existe; 400 si su establecimiento está inactivo (conserva el historial, RF-01)."""
    fac = consultar_una(SQL_FACTURA + " WHERE id = ?", (id_,))
    if fac is None:
        raise ApiError(404, "no_encontrado", "La factura indicada no existe.")
    est = consultar_una("SELECT activo FROM dbo.Establecimiento WHERE id = ?", (fac["establecimiento_id"],))
    if not est["activo"]:
        raise v.error("La factura pertenece a un establecimiento inactivo y no puede modificarse.")
    return fac


def _periodo_siguiente(periodo):
    anio, mes = int(periodo[:4]), int(periodo[5:])
    return "%04d-%02d" % (anio + mes // 12, mes % 12 + 1)


def _recalcular_alertas(est_id, periodos):
    """Tras editar o eliminar una factura, las alertas ya generadas de los períodos afectados
    (el de la factura y el siguiente, que la usa como mes anterior para el umbral) pueden
    quedar desactualizadas. Se borran y se vuelven a calcular con sp_calcular_alertas, solo
    en los períodos que ya tenían alertas. Devuelve la lista de períodos recalculados."""
    afectados = set()
    for p in periodos:
        afectados.update((p, _periodo_siguiente(p)))
    recalculados = []
    for p in sorted(afectados):
        if ejecutar("DELETE FROM dbo.Alerta WHERE establecimiento_id = ? AND periodo = ?", (est_id, p)):
            llamar("sp_calcular_alertas", p, est_id)
            recalculados.append(p)
    return recalculados


@bp.put("/facturas/<int:id_>")
def editar_factura(id_):
    """Reemplaza los datos de la factura. El establecimiento no cambia."""
    acceso.factura(id_)
    actual = _factura_modificable(id_)
    d = v.cuerpo()
    medidor_id = v.entero(d, "medidor_id", maximo=2147483647)
    if medidor_id is not None:
        acceso.medidor(medidor_id)
    numero = v.texto(d, "numero", obligatorio=True, maximo=30)
    periodo = v.periodo(d.get("periodo"))
    emision = v.fecha(d.get("fecha_emision"), "fecha_emision")
    importe = v.entero(d, "importe", obligatorio=True)
    kwh = v.decimal(d, "kwh_facturados", minimo=0)
    if medidor_id is not None and consultar_una(
            "SELECT id FROM dbo.Medidor WHERE id = ?", (medidor_id,)) is None:
        raise ApiError(404, "no_encontrado", "El medidor indicado no existe.")
    ejecutar(
        "UPDATE dbo.Factura SET medidor_id = ?, numero = ?, periodo = ?, fecha_emision = ?,"
        " importe = ?, kwh_facturados = ? WHERE id = ?",
        (medidor_id, numero, periodo, emision, importe, kwh, id_))
    fac = consultar_una(SQL_FACTURA + " WHERE id = ?", (id_,))
    fac["alertas_recalculadas"] = _recalcular_alertas(
        actual["establecimiento_id"], {actual["periodo"], periodo})
    return jsonify(fac)


@bp.delete("/facturas/<int:id_>")
def eliminar_factura(id_):
    """Eliminación física: la factura no tiene baja lógica. Devuelve la factura eliminada."""
    acceso.factura(id_)
    fac = _factura_modificable(id_)
    ejecutar("DELETE FROM dbo.Factura WHERE id = ?", (id_,))
    fac["alertas_recalculadas"] = _recalcular_alertas(fac["establecimiento_id"], {fac["periodo"]})
    return jsonify(fac)


# ---------------------------------------------------------------- presupuestos
@bp.get("/presupuestos")
def consultar_presupuestos():
    est_id = v.id_consulta("establecimiento_id", obligatorio=True)
    acceso.establecimiento(est_id)
    _existe_establecimiento(est_id)
    periodo = v.periodo_consulta("periodo")
    if periodo is None:
        return jsonify(consultar(
            "SELECT id, establecimiento_id, periodo, monto FROM dbo.Presupuesto"
            " WHERE establecimiento_id = ? ORDER BY periodo", (est_id,)))
    fila = consultar_una(
        "SELECT monto FROM dbo.Presupuesto WHERE establecimiento_id = ? AND periodo = ?",
        (est_id, periodo))
    monto = fila["monto"] if fila else None
    vigente = consultar_una(
        "SELECT dbo.fn_presupuesto_vigente(?, ?) AS vigente", (est_id, periodo))["vigente"]
    origen = "periodo" if monto is not None else ("defecto" if vigente is not None else None)
    return jsonify({"establecimiento_id": est_id, "periodo": periodo, "monto": monto,
                    "presupuesto_vigente": vigente, "origen": origen})


@bp.put("/presupuestos")
def definir_presupuesto():
    d = v.cuerpo()
    est_id = v.entero(d, "establecimiento_id", obligatorio=True, maximo=2147483647)
    periodo = v.periodo(d.get("periodo"))
    monto = v.entero(d, "monto", obligatorio=True)
    acceso.establecimiento(est_id)
    _existe_establecimiento(est_id, para_registro=True)
    # Crea o actualiza la fila del periodo (UNIQUE establecimiento_id + periodo).
    for _ in range(2):
        if ejecutar("UPDATE dbo.Presupuesto SET monto = ? WHERE establecimiento_id = ? AND periodo = ?",
                    (monto, est_id, periodo)):
            break
        try:
            ejecutar("INSERT INTO dbo.Presupuesto (establecimiento_id, periodo, monto) VALUES (?, ?, ?)",
                     (est_id, periodo, monto))
            break
        except Exception as exc:  # alta concurrente de la misma fila: se reintenta como UPDATE
            if numero_error(exc) not in (2627, 2601):
                raise
    return jsonify(consultar_una(
        "SELECT id, establecimiento_id, periodo, monto FROM dbo.Presupuesto"
        " WHERE establecimiento_id = ? AND periodo = ?", (est_id, periodo)))
