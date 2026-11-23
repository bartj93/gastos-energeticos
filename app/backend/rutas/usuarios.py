"""Usuarios de la aplicacion (ADR-006). Solo el rol ADMIN.

La clave se guarda como hash de werkzeug; ``clave_hash`` nunca sale en una respuesta.
"""
import hmac

from flask import Blueprint, current_app, jsonify
from werkzeug.security import generate_password_hash

import acceso
import validacion as v
from basedatos import ApiError, consultar, consultar_una, ejecutar

bp = Blueprint("usuarios", __name__)

CLAVE_MINIMA = 8
CLAVE_MAXIMA = 128
NOMBRE_MINIMO = 3
NOMBRE_MAXIMO = 50

SQL_USUARIO = """
    SELECT u.id, u.nombre_usuario, u.rol, u.comercio_id, c.nombre AS comercio_nombre,
           u.activo, u.creado_en
    FROM dbo.Usuario AS u
    LEFT JOIN dbo.Comercio AS c ON c.id = u.comercio_id"""


@bp.before_request
def solo_admin():
    acceso.exigir_admin()


def _usuario(id_):
    fila = consultar_una(SQL_USUARIO + " WHERE u.id = ?", (id_,))
    if fila is None:
        raise ApiError(404, "no_encontrado", "El usuario indicado no existe.")
    return fila


def _nombre(d):
    nombre = v.texto(d, "nombre_usuario", obligatorio=True, maximo=NOMBRE_MAXIMO)
    if len(nombre) < NOMBRE_MINIMO:
        raise v.error("El campo 'nombre_usuario' requiere al menos %d caracteres." % NOMBRE_MINIMO)
    if hmac.compare_digest(nombre.lower().encode("utf-8"),
                           (current_app.config.get("APP_USUARIO") or "").lower().encode("utf-8")):
        raise ApiError(409, "duplicado", "Ya existe un usuario con ese nombre.")
    return nombre


def _clave(d, obligatorio):
    clave = d.get("clave")
    if clave is None:
        if obligatorio:
            raise v.error("El campo 'clave' es obligatorio.")
        return None
    if not isinstance(clave, str):
        raise v.error("El campo 'clave' debe ser texto.")
    if len(clave) < CLAVE_MINIMA:
        raise v.error("La clave debe tener al menos %d caracteres." % CLAVE_MINIMA)
    if len(clave) > CLAVE_MAXIMA:
        raise v.error("La clave admite como máximo %d caracteres." % CLAVE_MAXIMA)
    return clave


def _rol(d, obligatorio):
    rol = v.texto(d, "rol", obligatorio=obligatorio, maximo=10)
    if rol is not None and rol not in (acceso.ADMIN, acceso.DUENO):
        raise v.error("El campo 'rol' debe ser ADMIN o DUENO.")
    return rol


def _verificar_comercio(comercio_id):
    fila = consultar_una("SELECT activo FROM dbo.Comercio WHERE id = ?", (comercio_id,))
    if fila is None:
        raise ApiError(404, "no_encontrado", "El comercio indicado no existe.")
    if not fila["activo"]:
        raise v.error("El comercio indicado está inactivo.")


@bp.get("/usuarios")
def listar_usuarios():
    # Incluye los desactivados (columna `activo`) para que el administrador pueda reactivarlos.
    return jsonify(consultar(SQL_USUARIO + " ORDER BY u.nombre_usuario, u.id"))


@bp.post("/usuarios")
def crear_usuario():
    d = v.cuerpo()
    nombre = _nombre(d)
    clave = _clave(d, obligatorio=True)
    rol = _rol(d, obligatorio=True)
    comercio_id = v.entero(d, "comercio_id", maximo=2147483647)
    if rol == acceso.DUENO:
        if comercio_id is None:
            raise v.error("El campo 'comercio_id' es obligatorio para el rol DUENO.")
        _verificar_comercio(comercio_id)
    elif comercio_id is not None:
        raise v.error("El rol ADMIN no se asocia a un comercio (comercio_id debe omitirse).")
    fila = consultar_una(
        "INSERT INTO dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id)"
        " OUTPUT inserted.id AS id VALUES (?, ?, ?, ?)",
        (nombre, generate_password_hash(clave), rol, comercio_id))
    return jsonify(_usuario(fila["id"])), 201


@bp.put("/usuarios/<int:id_>")
def editar_usuario(id_):
    d = v.cuerpo()
    actual = _usuario(id_)
    cambios = {}
    clave = _clave(d, obligatorio=False)
    if clave is not None:
        cambios["clave_hash"] = generate_password_hash(clave)
    rol = _rol(d, obligatorio=False) or actual["rol"]
    if "comercio_id" in d:
        comercio_id = v.entero(d, "comercio_id", maximo=2147483647)
    else:
        comercio_id = actual["comercio_id"] if rol == acceso.DUENO else None
    if rol == acceso.DUENO:
        if comercio_id is None:
            raise v.error("El campo 'comercio_id' es obligatorio para el rol DUENO.")
        if comercio_id != actual["comercio_id"]:
            _verificar_comercio(comercio_id)
    elif comercio_id is not None:
        raise v.error("El rol ADMIN no se asocia a un comercio (comercio_id debe ser nulo).")
    if rol != actual["rol"]:
        cambios["rol"] = rol
    if comercio_id != actual["comercio_id"]:
        cambios["comercio_id"] = comercio_id
    if "activo" in d:
        cambios["activo"] = v.booleano(d, "activo", obligatorio=True)
    mismo = acceso.actual().usuario_id == id_
    if mismo and (cambios.get("activo") is False or "rol" in cambios):
        raise v.error("No puede desactivarse ni cambiarse el rol a sí mismo.")
    if not cambios:
        raise v.error("No se indicó ningún campo para modificar.")
    # Los nombres de columna salen del codigo, nunca del cuerpo de la peticion.
    ejecutar("UPDATE dbo.Usuario SET %s WHERE id = ?" % ", ".join("%s = ?" % c for c in cambios),
             list(cambios.values()) + [id_])
    return jsonify(_usuario(id_))


@bp.delete("/usuarios/<int:id_>")
def desactivar_usuario(id_):
    _usuario(id_)
    if acceso.actual().usuario_id == id_:
        raise v.error("No puede desactivarse a sí mismo.")
    ejecutar("UPDATE dbo.Usuario SET activo = 0 WHERE id = ?", (id_,))
    return jsonify(_usuario(id_))
