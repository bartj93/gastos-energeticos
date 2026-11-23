"""Control de acceso por rol y por comercio (ADR-006).

Dos roles: ADMIN (ve y administra todo) y DUENO (solo su comercio). El usuario actual
se resuelve una vez por peticion (``cargar_desde_sesion``, llamado desde seguridad.py)
y queda en ``g.actor``. Las rutas usan los helpers de este modulo:

- ``establecimiento(id)``, ``medidor(id)``, ``factura(id)``, ``comercio(id)``: para un
  DUENO, responden 404 si el id no es de su comercio (o no existe: no se revela la
  diferencia). Para un ADMIN no hacen nada (la ruta sigue comprobando la existencia).
- ``condicion_*``: fragmento SQL (y su parametro) que limita una lista al comercio del
  DUENO; ``None`` para un ADMIN.
- ``exigir_admin()``: 403 ``prohibido`` para el rol DUENO.

Sin inicio de sesion (``LOGIN_REQUERIDO`` desactivado, ejecucion local) todo se comporta
como ADMIN, igual que antes. Con login activo y sin usuario resuelto, se responde 401
(nunca se asume ADMIN por omision).
"""
from collections import namedtuple

from flask import current_app, g, session

from basedatos import ApiError, consultar_una

ADMIN = "ADMIN"
DUENO = "DUENO"

Actor = namedtuple("Actor", "usuario rol comercio_id usuario_id comercio_nombre")

_LOCAL = Actor(usuario=None, rol=ADMIN, comercio_id=None, usuario_id=None, comercio_nombre=None)

SQL_USUARIO_SESION = """
    SELECT u.id, u.nombre_usuario, u.rol, u.comercio_id, u.activo,
           c.nombre AS comercio_nombre, c.activo AS comercio_activo
    FROM dbo.Usuario AS u
    LEFT JOIN dbo.Comercio AS c ON c.id = u.comercio_id
    WHERE u.id = ?"""


def prohibido():
    return ApiError(403, "prohibido", "No tiene permiso para realizar esta acción.")


def no_autenticado():
    return ApiError(401, "no_autenticado", "Debe iniciar sesión para continuar.")


# ------------------------------------------------------------------- usuario actual
def cargar_desde_sesion():
    """Resuelve el usuario de la sesion y lo guarda en ``g.actor``. Devuelve el Actor, o
    None si la sesion ya no es valida (usuario desactivado, comercio desactivado, rol o
    comercio cambiados, o cookie de una version anterior)."""
    g.actor = None
    uid = session.get("usuario_id")
    if uid is None:
        # Administrador de las variables de entorno (sin fila en la base).
        if (session.get("rol") == ADMIN and session.get("usuario")
                and session.get("usuario") == current_app.config.get("APP_USUARIO")):
            g.actor = Actor(session["usuario"], ADMIN, None, None, None)
        return g.actor
    fila = consultar_una(SQL_USUARIO_SESION, (uid,))
    if fila is None or not fila["activo"]:
        return None
    # Los valores vigentes son los de la base; si difieren de los de la sesion, esta ya no vale.
    if fila["rol"] != session.get("rol") or fila["comercio_id"] != session.get("comercio_id"):
        return None
    if fila["rol"] == DUENO and not fila["comercio_activo"]:
        return None
    g.actor = Actor(fila["nombre_usuario"], fila["rol"], fila["comercio_id"], fila["id"],
                    fila["comercio_nombre"])
    return g.actor


def actual():
    """Usuario de la peticion actual."""
    a = g.get("actor")
    if a is not None:
        return a
    if not current_app.config.get("LOGIN_REQUERIDO"):
        return _LOCAL
    raise no_autenticado()


def es_admin():
    return actual().rol == ADMIN


def exigir_admin():
    if not es_admin():
        raise prohibido()


def _dueno():
    """Actor si es DUENO, None si es ADMIN."""
    a = actual()
    return a if a.rol == DUENO else None


# ------------------------------------------------------------------- pertenencia
def _ajeno(nombre):
    return ApiError(404, "no_encontrado", "El %s indicado no existe." % nombre)


def comercio(id_):
    d = _dueno()
    if d is not None and id_ != d.comercio_id:
        raise _ajeno("comercio")


def establecimiento(id_):
    d = _dueno()
    if d is not None and consultar_una(
            "SELECT id FROM dbo.Establecimiento WHERE id = ? AND comercio_id = ?",
            (id_, d.comercio_id)) is None:
        raise _ajeno("establecimiento")


def medidor(id_):
    d = _dueno()
    if d is not None and consultar_una(
            "SELECT m.id FROM dbo.Medidor AS m"
            " JOIN dbo.Establecimiento AS e ON e.id = m.establecimiento_id"
            " WHERE m.id = ? AND e.comercio_id = ?", (id_, d.comercio_id)) is None:
        raise _ajeno("medidor")


def factura(id_):
    d = _dueno()
    if d is not None and consultar_una(
            "SELECT f.id FROM dbo.Factura AS f"
            " JOIN dbo.Establecimiento AS e ON e.id = f.establecimiento_id"
            " WHERE f.id = ? AND e.comercio_id = ?", (id_, d.comercio_id)) is None:
        raise _ajeno("factura")


def comercio_propio():
    """id del comercio del DUENO, o None para ADMIN."""
    d = _dueno()
    return d.comercio_id if d else None


# ------------------------------------------------------------------- filtros de listas
def condicion_comercio(columna):
    """(sql, param) para limitar `columna` (id de comercio) al del DUENO, o None."""
    d = _dueno()
    return ("%s = ?" % columna, d.comercio_id) if d else None


def condicion_establecimientos(columna):
    """(sql, param) para limitar `columna` (id de establecimiento) a los del DUENO, o None."""
    d = _dueno()
    if d is None:
        return None
    return ("%s IN (SELECT id FROM dbo.Establecimiento WHERE comercio_id = ?)" % columna,
            d.comercio_id)


def condicion_medidores(columna):
    """(sql, param) para limitar `columna` (id de medidor) a los del DUENO, o None."""
    d = _dueno()
    if d is None:
        return None
    return ("%s IN (SELECT m.id FROM dbo.Medidor AS m"
            " JOIN dbo.Establecimiento AS e ON e.id = m.establecimiento_id"
            " WHERE e.comercio_id = ?)" % columna, d.comercio_id)


def agregar(condiciones, params, condicion):
    """Agrega una condicion de los helpers anteriores (si no es None) a las listas."""
    if condicion is not None:
        condiciones.append(condicion[0])
        params.append(condicion[1])
