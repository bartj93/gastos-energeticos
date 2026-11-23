"""Comercios, establecimientos y medidores (RF-01, RF-02)."""
from flask import Blueprint, jsonify, request

import acceso
import validacion as v
from basedatos import ApiError, consultar, consultar_una, ejecutar

bp = Blueprint("catalogo", __name__)

SQL_COMERCIO = "SELECT id, nombre, activo FROM dbo.Comercio"
SQL_ESTAB = """
    SELECT e.id, e.comercio_id, c.nombre AS comercio_nombre, e.nombre, e.sucursal,
           e.presupuesto_mensual, e.umbral_pct_aumento, e.activo
    FROM dbo.Establecimiento AS e
    JOIN dbo.Comercio AS c ON c.id = e.comercio_id"""
SQL_MEDIDOR = "SELECT id, establecimiento_id, codigo, descripcion, activo FROM dbo.Medidor"


def _insertar(tabla, columnas, valores):
    """INSERT con OUTPUT inserted.id; devuelve el id nuevo."""
    marcas = ", ".join("?" for _ in columnas)
    fila = consultar_una(
        "INSERT INTO dbo.%s (%s) OUTPUT inserted.id AS id VALUES (%s)"
        % (tabla, ", ".join(columnas), marcas), valores)
    return fila["id"]


def _actualizar(tabla, id_, cambios):
    """UPDATE parcial; `cambios` es dict columna -> valor (nunca nombres del usuario)."""
    if not cambios:
        raise v.error("No se indicó ningún campo para modificar.")
    sets = ", ".join("%s = ?" % c for c in cambios)
    ejecutar("UPDATE dbo.%s SET %s WHERE id = ?" % (tabla, sets), list(cambios.values()) + [id_])


# ------------------------------------------------------------------ comercios
def _comercio(id_):
    fila = consultar_una(SQL_COMERCIO + " WHERE id = ?", (id_,))
    if fila is None:
        raise ApiError(404, "no_encontrado", "El comercio indicado no existe.")
    return fila


@bp.get("/comercios")
def listar_comercios():
    condiciones, params = [], []
    if not v.incluir_inactivos():
        condiciones.append("activo = 1")
    acceso.agregar(condiciones, params, acceso.condicion_comercio("id"))
    sql = SQL_COMERCIO + (" WHERE " + " AND ".join(condiciones) if condiciones else "")
    return jsonify(consultar(sql + " ORDER BY nombre, id", params))


@bp.post("/comercios")
def crear_comercio():
    acceso.exigir_admin()
    d = v.cuerpo()
    nombre = v.texto(d, "nombre", obligatorio=True)
    return jsonify(_comercio(_insertar("Comercio", ["nombre"], [nombre]))), 201


@bp.get("/comercios/<int:id_>")
def ver_comercio(id_):
    acceso.comercio(id_)
    return jsonify(_comercio(id_))


@bp.put("/comercios/<int:id_>")
def editar_comercio(id_):
    acceso.comercio(id_)
    d = v.cuerpo()
    _comercio(id_)
    cambios = {}
    if "nombre" in d:
        cambios["nombre"] = v.texto(d, "nombre", obligatorio=True)
    if "activo" in d:
        cambios["activo"] = v.booleano(d, "activo", obligatorio=True)
        if not cambios["activo"] and not acceso.es_admin():
            raise acceso.prohibido()  # un DUENO no desactiva su propio comercio (como DELETE)
    _actualizar("Comercio", id_, cambios)
    return jsonify(_comercio(id_))


@bp.delete("/comercios/<int:id_>")
def desactivar_comercio(id_):
    acceso.exigir_admin()
    _comercio(id_)
    ejecutar("UPDATE dbo.Comercio SET activo = 0 WHERE id = ?", (id_,))
    return jsonify(_comercio(id_))


# ------------------------------------------------------------ establecimientos
def _establecimiento(id_):
    fila = consultar_una(SQL_ESTAB + " WHERE e.id = ?", (id_,))
    if fila is None:
        raise ApiError(404, "no_encontrado", "El establecimiento indicado no existe.")
    return fila


@bp.get("/establecimientos")
def listar_establecimientos():
    condiciones, params = [], []
    comercio_id = v.id_consulta("comercio_id")
    if comercio_id:
        acceso.comercio(comercio_id)
        condiciones.append("e.comercio_id = ?")
        params.append(comercio_id)
    acceso.agregar(condiciones, params, acceso.condicion_comercio("e.comercio_id"))
    if not v.incluir_inactivos():
        condiciones.append("e.activo = 1")
    sql = SQL_ESTAB + (" WHERE " + " AND ".join(condiciones) if condiciones else "")
    return jsonify(consultar(sql + " ORDER BY c.nombre, e.nombre, e.id", params))


@bp.get("/establecimientos/<int:id_>")
def ver_establecimiento(id_):
    acceso.establecimiento(id_)
    return jsonify(_establecimiento(id_))


def _campos_establecimiento(d, obligatorio):
    """Campos editables de un establecimiento presentes en el cuerpo."""
    campos = {}
    if obligatorio or "nombre" in d:
        campos["nombre"] = v.texto(d, "nombre", obligatorio=True)
    if "sucursal" in d:
        campos["sucursal"] = v.texto(d, "sucursal")
    if "presupuesto_mensual" in d:
        campos["presupuesto_mensual"] = v.entero(d, "presupuesto_mensual")
    if "umbral_pct_aumento" in d:
        if d["umbral_pct_aumento"] is None:
            if not obligatorio:
                raise v.error("El campo 'umbral_pct_aumento' no puede ser nulo.")
        else:
            campos["umbral_pct_aumento"] = v.decimal(
                d, "umbral_pct_aumento", minimo=0, maximo=v.Decimal("999.99"), exclusivo=True)
    return campos


@bp.post("/establecimientos")
def crear_establecimiento():
    d = v.cuerpo()
    propio = acceso.comercio_propio()
    if propio is not None and d.get("comercio_id") is None:
        d = dict(d, comercio_id=propio)  # un DUENO crea siempre en su comercio
    comercio_id = v.entero(d, "comercio_id", obligatorio=True, maximo=2147483647)
    if propio is not None and comercio_id != propio:
        raise acceso.prohibido()
    campos = _campos_establecimiento(d, obligatorio=True)
    comercio = _comercio(comercio_id)
    if not comercio["activo"]:
        raise v.error("El comercio indicado está inactivo.")
    campos = {k: val for k, val in campos.items()
              if not (k == "umbral_pct_aumento" and val is None)}  # sin umbral: DEFAULT 20
    columnas = ["comercio_id"] + list(campos)
    id_ = _insertar("Establecimiento", columnas, [comercio_id] + list(campos.values()))
    return jsonify(_establecimiento(id_)), 201


@bp.put("/establecimientos/<int:id_>")
def editar_establecimiento(id_):
    acceso.establecimiento(id_)
    d = v.cuerpo()
    _establecimiento(id_)
    campos = _campos_establecimiento(d, obligatorio=False)
    if "activo" in d:
        campos["activo"] = v.booleano(d, "activo", obligatorio=True)
    _actualizar("Establecimiento", id_, campos)
    return jsonify(_establecimiento(id_))


@bp.delete("/establecimientos/<int:id_>")
def desactivar_establecimiento(id_):
    acceso.establecimiento(id_)
    _establecimiento(id_)
    ejecutar("UPDATE dbo.Establecimiento SET activo = 0 WHERE id = ?", (id_,))
    return jsonify(_establecimiento(id_))


# ------------------------------------------------------------------ medidores
@bp.get("/medidores")
def listar_medidores():
    condiciones, params = [], []
    est = v.id_consulta("establecimiento_id")
    if est:
        acceso.establecimiento(est)
        condiciones.append("establecimiento_id = ?")
        params.append(est)
    acceso.agregar(condiciones, params, acceso.condicion_establecimientos("establecimiento_id"))
    if not v.incluir_inactivos():
        condiciones.append("activo = 1")
    sql = SQL_MEDIDOR + (" WHERE " + " AND ".join(condiciones) if condiciones else "")
    return jsonify(consultar(sql + " ORDER BY establecimiento_id, codigo", params))


@bp.post("/medidores")
def crear_medidor():
    d = v.cuerpo()
    est_id = v.entero(d, "establecimiento_id", obligatorio=True, maximo=2147483647)
    codigo = v.texto(d, "codigo", obligatorio=True, maximo=30)
    descripcion = v.texto(d, "descripcion", maximo=200)
    acceso.establecimiento(est_id)
    est = _establecimiento(est_id)
    if not est["activo"]:
        raise v.error("El establecimiento indicado está inactivo.")
    id_ = _insertar("Medidor", ["establecimiento_id", "codigo", "descripcion"],
                    [est_id, codigo, descripcion])
    return jsonify(consultar_una(SQL_MEDIDOR + " WHERE id = ?", (id_,))), 201
