"""Acceso a SQL Server con pyodbc.

Una conexion por request (se cierra al terminar), consultas parametrizadas,
llamadas a procedimientos almacenados y traduccion de errores SQL a errores HTTP
segun ADR-004 seccion 2.

Como llega el numero de error de SQL Server en pyodbc: la excepcion
``pyodbc.Error`` trae ``args = (sqlstate, texto)``. El texto tiene la forma
``[42000] [Microsoft][ODBC Driver 18 for SQL Server][SQL Server]<mensaje> (50001) (SQLExecDirectW)``:
el driver agrega el numero de error de SQL Server entre parentesis justo antes
del nombre de la funcion ODBC. Se extrae con una expresion regular.
"""
import datetime
import os
import re
import time
from decimal import Decimal

import pyodbc
from dotenv import load_dotenv
from flask import g

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


class ApiError(Exception):
    """Error de la API con el formato {error, mensaje} de ADR-004."""

    def __init__(self, estado, codigo, mensaje):
        super().__init__(mensaje)
        self.estado = estado
        self.codigo = codigo
        self.mensaje = mensaje


def cadena_conexion():
    def c(k, d=""):
        return os.environ.get(k) or d

    partes = [
        "DRIVER={%s}" % c("DB_DRIVER", "ODBC Driver 18 for SQL Server"),
        "SERVER=%s" % c("DB_SERVER", "localhost"),
        "DATABASE=%s" % c("DB_NAME", "GastosEnergeticos"),
    ]
    if c("DB_USER"):
        # Azure SQL (ADR-005): login SQL, cifrado obligatorio y certificado validado.
        # La contrasena se encierra entre llaves por si contiene ';' o '}'.
        pwd = c("DB_PASSWORD").replace("}", "}}")
        partes += ["Encrypt=yes", "TrustServerCertificate=no",
                   "UID=%s" % c("DB_USER"), "PWD={%s}" % pwd]
    else:
        # Local: autenticacion de Windows, como antes.
        partes += ["TrustServerCertificate=%s" % c("DB_TRUST_SERVER_CERTIFICATE", "yes"),
                   "Trusted_Connection=%s" % c("DB_TRUSTED_CONNECTION", "yes")]
    return ";".join(partes)


INTENTOS_AZURE = 4
PAUSA_REINTENTO_SEG = 5


def _conectar():
    """Abre la conexion. En Azure SQL (DB_USER definido) la base gratuita se pausa por
    inactividad y rechaza las conexiones (error 40613) durante unos 20 a 60 s mientras
    se reanuda: se reintenta varias veces; peor caso 4 x 20 s + 3 x 5 s = 95 s, por
    debajo del timeout de gunicorn (120 s). Si no responde, se devuelve 503 bd_no_disponible en lugar de 500."""
    azure = bool(os.environ.get("DB_USER"))
    intentos = INTENTOS_AZURE if azure else 1
    for i in range(intentos):
        try:
            # autocommit: los procedimientos manejan su propia transaccion (ADR-003 5).
            return pyodbc.connect(cadena_conexion(), autocommit=True, timeout=20 if azure else 10)
        except pyodbc.Error:
            if not azure:
                raise
            if i + 1 == intentos:
                break
            time.sleep(PAUSA_REINTENTO_SEG)
    raise ApiError(503, "bd_no_disponible",
                   "La base de datos se está iniciando. Espere un minuto e intente nuevamente.")


def conexion():
    """Conexion de la peticion actual (se abre bajo demanda)."""
    if "conexion" not in g:
        g.conexion = _conectar()
    return g.conexion


def cerrar_conexion(_exc=None):
    cn = g.pop("conexion", None)
    if cn is not None:
        try:
            cn.close()
        except pyodbc.Error:
            pass


# ---------------------------------------------------------------- serializacion
def _valor(v):
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, Decimal):
        if v.as_tuple().exponent >= 0:
            return int(v)
        return round(float(v), 2)
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, float):
        return round(v, 2)
    return v


def _filas(cur):
    cols = [d[0] for d in cur.description]
    return [{c: _valor(v) for c, v in zip(cols, fila)} for fila in cur.fetchall()]


# ---------------------------------------------------------------- consultas
def _ejecutar(sql, params):
    cur = conexion().cursor()
    cur.execute(sql, params)
    # Salta result sets sin columnas (conteos de filas, mensajes) hasta hallar datos.
    while cur.description is None and cur.nextset():
        pass
    return cur


def consultar(sql, params=()):
    """SELECT o CALL que devuelve filas -> lista de dict."""
    cur = _ejecutar(sql, params)
    return _filas(cur) if cur.description else []


def consultar_una(sql, params=()):
    filas = consultar(sql, params)
    return filas[0] if filas else None


def ejecutar(sql, params=()):
    """INSERT/UPDATE sin resultado; devuelve filas afectadas."""
    return conexion().cursor().execute(sql, params).rowcount


def llamar(procedimiento, *params):
    marcas = ", ".join("?" for _ in params)
    return consultar("{CALL dbo.%s (%s)}" % (procedimiento, marcas), params)


# ---------------------------------------------------------------- errores SQL
_NUM = re.compile(r"\((\d{3,6})\)\s*\(SQL\w+\)")
_MSG = re.compile(r"\[SQL Server\](.*?)\s*\(\d{3,6}\)\s*\(SQL\w+\)", re.S)

# THROW 500xx -> (HTTP, codigo)
_NEGOCIO = {
    50001: (404, "medidor_no_disponible"),
    50002: (409, "lectura_duplicada"),
    50003: (409, "lectura_decreciente"),
    50004: (409, "lectura_inconsistente"),
    50010: (400, "periodo_invalido"),
    50011: (404, "no_encontrado"),
    50012: (400, "rango_invalido"),
}

_DUPLICADOS = {
    "UQ_Medidor_codigo": "Ya existe un medidor con ese código.",
    "UQ_Factura_establecimiento_numero": "Ya existe una factura con ese número en este establecimiento.",
    "UQ_Presupuesto": "Ya existe un presupuesto para ese establecimiento y período.",
    "UQ_Lectura_medidor_fecha": "Ya existe una lectura para ese medidor en esa fecha.",
    "UQ_Alerta": "Ya existe una alerta para ese establecimiento, período y tipo.",
    "UQ_Usuario_nombre_usuario": "Ya existe un usuario con ese nombre.",
}

_RESTRICCIONES = {
    "FK_Factura_Medidor": "El medidor indicado no pertenece al establecimiento de la factura.",
    "CK_Factura_importe": "El importe debe ser mayor que cero.",
    "CK_Factura_periodo": "El período debe tener el formato AAAA-MM (por ejemplo, 2026-06).",
    "CK_Factura_kwh": "Los kWh facturados no pueden ser negativos.",
}


def _texto_error(exc):
    return " ".join(str(a) for a in exc.args)


def numero_error(exc):
    """Numero de error de SQL Server (o None) de una pyodbc.Error."""
    m = _NUM.search(_texto_error(exc))
    return int(m.group(1)) if m else None


def traducir_error_sql(exc):
    """Convierte pyodbc.Error en ApiError, o devuelve None si no es un error conocido."""
    texto = _texto_error(exc)
    num = numero_error(exc)
    if num in _NEGOCIO:
        estado, codigo = _NEGOCIO[num]
        m = _MSG.search(texto)
        return ApiError(estado, codigo, m.group(1).strip() if m else "Operación no permitida.")
    if num in (2627, 2601):
        m = re.search(r"(?:constraint|index) '([^']+)'", texto)
        nombre = m.group(1) if m else ""
        mensaje = next((v for k, v in _DUPLICADOS.items() if nombre.startswith(k)),
                       "Ya existe un registro con esos datos.")
        return ApiError(409, "duplicado", mensaje)
    if num == 547:
        m = re.search(r'constraint "([^"]+)"', texto)
        nombre = m.group(1) if m else ""
        mensaje = _RESTRICCIONES.get(nombre)
        if mensaje is None:
            if nombre.startswith("FK_"):
                mensaje = "Se hace referencia a un registro que no existe o no es compatible."
            else:
                mensaje = "Los datos no cumplen una restricción de la base de datos."
        return ApiError(400, "restriccion", mensaje)
    return None
