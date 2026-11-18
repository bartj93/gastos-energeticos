"""Validacion de entrada. Todo error -> 400 `validacion` con mensaje en español."""
import datetime
import re
from decimal import Decimal, InvalidOperation

from flask import request

from basedatos import ApiError

_PERIODO = re.compile(r"^[12]\d{3}-(0[1-9]|1[0-2])$")
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FALTA = object()


def error(mensaje):
    return ApiError(400, "validacion", mensaje)


def cuerpo():
    """Cuerpo JSON de la peticion como dict."""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise error("El cuerpo de la petición debe ser un objeto JSON.")
    return datos


def _leer(datos, campo, obligatorio):
    valor = datos.get(campo, _FALTA)
    if valor is _FALTA or valor is None:
        if obligatorio:
            raise error("El campo '%s' es obligatorio." % campo)
        return None
    return valor


def texto(datos, campo, obligatorio=False, maximo=100):
    v = _leer(datos, campo, obligatorio)
    if v is None:
        return None
    if not isinstance(v, str):
        raise error("El campo '%s' debe ser texto." % campo)
    v = v.strip()
    if not v:
        if obligatorio:
            raise error("El campo '%s' no puede estar vacío." % campo)
        return None
    if len(v) > maximo:
        raise error("El campo '%s' admite como máximo %d caracteres." % (campo, maximo))
    return v


def _a_decimal(v, campo, mensaje):
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise error(mensaje)
    try:
        d = Decimal(str(v).strip())
    except InvalidOperation:
        raise error(mensaje)
    if not d.is_finite():
        raise error(mensaje)
    return d


def entero(datos, campo, obligatorio=False, minimo=1, maximo=10 ** 14 - 1):
    """Entero (acepta 5, 5.0 o "5"); sin decimales."""
    v = _leer(datos, campo, obligatorio)
    if v is None:
        return None
    d = _a_decimal(v, campo, "El campo '%s' debe ser un número entero." % campo)
    if d != d.to_integral_value():
        raise error("El campo '%s' debe ser un número entero, sin decimales." % campo)
    n = int(d)
    if n < minimo:
        raise error("El campo '%s' debe ser mayor o igual a %d." % (campo, minimo))
    if n > maximo:
        raise error("El campo '%s' supera el valor máximo permitido." % campo)
    return n


def decimal(datos, campo, obligatorio=False, minimo=0, maximo=Decimal("9999999999"),
            exclusivo=False):
    """Numero con hasta 2 decimales -> Decimal."""
    v = _leer(datos, campo, obligatorio)
    if v is None:
        return None
    d = _a_decimal(v, campo, "El campo '%s' debe ser un número." % campo)
    if d != d.quantize(Decimal("0.01")):
        raise error("El campo '%s' admite como máximo 2 decimales." % campo)
    if (exclusivo and d <= minimo) or d < minimo:
        raise error("El campo '%s' debe ser %s %s." % (
            campo, "mayor que" if exclusivo else "mayor o igual a", minimo))
    if d > maximo:
        raise error("El campo '%s' supera el valor máximo permitido." % campo)
    return d.quantize(Decimal("0.01"))


def booleano(datos, campo, obligatorio=False):
    v = _leer(datos, campo, obligatorio)
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if not isinstance(v, str) and v in (0, 1):
        return bool(v)
    raise error("El campo '%s' debe ser verdadero o falso." % campo)


def periodo(valor, campo="periodo", obligatorio=True):
    if valor is None or valor == "":
        if obligatorio:
            raise error("El campo '%s' es obligatorio." % campo)
        return None
    if not isinstance(valor, str) or not _PERIODO.match(valor):
        raise error("El campo '%s' debe tener el formato AAAA-MM (por ejemplo, 2026-06)." % campo)
    return valor


def fecha(valor, campo="fecha", obligatorio=True):
    if valor is None or valor == "":
        if obligatorio:
            raise error("El campo '%s' es obligatorio." % campo)
        return None
    if not isinstance(valor, str) or not _FECHA.match(valor):
        raise error("El campo '%s' debe tener el formato AAAA-MM-DD (por ejemplo, 2026-06-02)." % campo)
    try:
        return datetime.date.fromisoformat(valor)
    except ValueError:
        raise error("El campo '%s' no es una fecha válida." % campo)


def id_consulta(nombre, obligatorio=False):
    """Parametro de query string: entero positivo."""
    v = request.args.get(nombre)
    if v is None or v == "":
        if obligatorio:
            raise error("El parámetro '%s' es obligatorio." % nombre)
        return None
    if not v.isdigit() or int(v) < 1 or int(v) > 2147483647:
        raise error("El parámetro '%s' debe ser un número entero positivo." % nombre)
    return int(v)


def periodo_consulta(nombre, obligatorio=False):
    return periodo(request.args.get(nombre), nombre, obligatorio)


def fecha_consulta(nombre):
    return fecha(request.args.get(nombre), nombre, False)


def incluir_inactivos():
    return request.args.get("incluir_inactivos", "") in ("1", "true", "True", "si")
