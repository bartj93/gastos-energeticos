"""Analisis, alertas y reportes (RF-05 a RF-11). Los calculos viven en la base."""
import csv
import io

from flask import Blueprint, Response, jsonify, request

import acceso
import validacion as v
from basedatos import ApiError, consultar, consultar_una, llamar

bp = Blueprint("analisis", __name__)


def _existe(tabla, id_, nombre):
    if consultar_una("SELECT id FROM dbo.%s WHERE id = ?" % tabla, (id_,)) is None:
        raise ApiError(404, "no_encontrado", "El %s indicado no existe." % nombre)


@bp.get("/analisis/consumo")
def analisis_consumo():
    est_id = v.id_consulta("establecimiento_id", obligatorio=True)
    desde = v.periodo_consulta("desde")
    hasta = v.periodo_consulta("hasta")
    if desde and hasta and desde > hasta:
        raise ApiError(400, "rango_invalido", "El período inicial no puede ser posterior al período final.")
    acceso.establecimiento(est_id)
    _existe("Establecimiento", est_id, "establecimiento")
    sql = """
        SELECT COALESCE(g.periodo, c.periodo) AS periodo,
               ISNULL(g.gasto_total, 0)       AS gasto_total,
               ISNULL(g.cantidad_facturas, 0) AS cantidad_facturas,
               g.kwh_facturados_total,
               c.consumo_kwh,
               c.precio_kwh_referencia,
               c.costo_estimado
        FROM (SELECT * FROM dbo.vw_gasto_mensual WHERE establecimiento_id = ?) AS g
        FULL OUTER JOIN (SELECT * FROM dbo.vw_costo_estimado_mensual WHERE establecimiento_id = ?) AS c
             ON c.periodo = g.periodo
        WHERE (? IS NULL OR COALESCE(g.periodo, c.periodo) >= ?)
          AND (? IS NULL OR COALESCE(g.periodo, c.periodo) <= ?)
        ORDER BY COALESCE(g.periodo, c.periodo)"""
    return jsonify(consultar(sql, (est_id, est_id, desde, desde, hasta, hasta)))


@bp.get("/analisis/comparar")
def analisis_comparar():
    tipo = request.args.get("tipo", "")
    if tipo == "periodos":
        est_id = v.id_consulta("establecimiento_id", obligatorio=True)
        a = v.periodo_consulta("periodo_a", obligatorio=True)
        b = v.periodo_consulta("periodo_b", obligatorio=True)
        acceso.establecimiento(est_id)
        return jsonify(llamar("sp_comparar_periodos", est_id, a, b)[0])
    if tipo == "sucursales":
        comercio_id = v.id_consulta("comercio_id", obligatorio=True)
        periodo = v.periodo_consulta("periodo", obligatorio=True)
        acceso.comercio(comercio_id)
        return jsonify(llamar("sp_comparar_sucursales", comercio_id, periodo))
    raise v.error("El parámetro 'tipo' debe ser 'periodos' o 'sucursales'.")


@bp.post("/analisis/alertas/calcular")
def calcular_alertas():
    d = v.cuerpo()
    periodo = v.periodo(d.get("periodo"))
    est_id = v.entero(d, "establecimiento_id", maximo=2147483647)
    if est_id is not None:
        acceso.establecimiento(est_id)
    elif not acceso.es_admin():
        # DUENO sin establecimiento_id: solo sus establecimientos activos (ADR-006).
        insertadas = []
        for fila in consultar(
                "SELECT id FROM dbo.Establecimiento WHERE comercio_id = ? AND activo = 1 ORDER BY id",
                (acceso.comercio_propio(),)):
            insertadas.extend(llamar("sp_calcular_alertas", periodo, fila["id"]))
        return jsonify({"insertadas": insertadas})
    return jsonify({"insertadas": llamar("sp_calcular_alertas", periodo, est_id)})


@bp.get("/alertas")
def listar_alertas():
    condiciones, params = [], []
    for nombre, columna, verificar in (
            ("establecimiento_id", "a.establecimiento_id", acceso.establecimiento),
            ("comercio_id", "e.comercio_id", acceso.comercio)):
        valor = v.id_consulta(nombre)
        if valor:
            verificar(valor)
            condiciones.append(columna + " = ?")
            params.append(valor)
    acceso.agregar(condiciones, params, acceso.condicion_comercio("e.comercio_id"))
    periodo = v.periodo_consulta("periodo")
    if periodo:
        condiciones.append("a.periodo = ?")
        params.append(periodo)
    sql = """
        SELECT a.id, a.establecimiento_id, e.nombre AS establecimiento_nombre, e.comercio_id,
               a.periodo, a.tipo, a.mensaje, a.generada_en
        FROM dbo.Alerta AS a
        JOIN dbo.Establecimiento AS e ON e.id = a.establecimiento_id"""
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    return jsonify(consultar(sql + " ORDER BY a.generada_en DESC, a.id DESC", params))


def _consolidado():
    desde = v.periodo_consulta("desde", obligatorio=True)
    hasta = v.periodo_consulta("hasta", obligatorio=True)
    comercio_id = v.id_consulta("comercio_id")
    propio = acceso.comercio_propio()
    if propio is not None:
        if comercio_id:
            acceso.comercio(comercio_id)  # otro comercio: 404
        comercio_id = propio  # un DUENO ve siempre solo su comercio
    return desde, hasta, llamar("sp_reporte_consolidado", desde, hasta, comercio_id)


@bp.get("/reportes/consolidado")
def reporte_consolidado():
    return jsonify(_consolidado()[2])


@bp.get("/reportes/csv")
def reporte_csv():
    desde, hasta, filas = _consolidado()
    columnas = ["comercio", "establecimiento", "sucursal", "periodo", "gasto_total",
                "consumo_kwh", "costo_estimado", "presupuesto_vigente", "cantidad_alertas"]
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(columnas)
    for f in filas:
        escritor.writerow(["" if f[c] is None else f[c] for c in columnas])
    cuerpo = b"\xef\xbb\xbf" + salida.getvalue().encode("utf-8")
    return Response(cuerpo, content_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": 'attachment; filename="reporte_%s_%s.csv"' % (desde, hasta)})
