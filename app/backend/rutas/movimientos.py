"""Lecturas, facturas y presupuestos (RF-03, RF-04, RF-08)."""
from flask import Blueprint, jsonify, request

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
        condiciones.append("l.medidor_id = ?")
        params.append(medidor)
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
        condiciones.append("establecimiento_id = ?")
        params.append(est)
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
    _existe_establecimiento(est_id, para_registro=True)
    if medidor_id is not None and consultar_una(
            "SELECT id FROM dbo.Medidor WHERE id = ?", (medidor_id,)) is None:
        raise ApiError(404, "no_encontrado", "El medidor indicado no existe.")
    fila = consultar_una(
        "INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision,"
        " importe, kwh_facturados) OUTPUT inserted.id AS id VALUES (?, ?, ?, ?, ?, ?, ?)",
        (est_id, medidor_id, numero, periodo, emision, importe, kwh))
    return jsonify(consultar_una(SQL_FACTURA + " WHERE id = ?", (fila["id"],))), 201


# ---------------------------------------------------------------- presupuestos
@bp.get("/presupuestos")
def consultar_presupuestos():
    est_id = v.id_consulta("establecimiento_id", obligatorio=True)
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
