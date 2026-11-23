"""Desafio antibot propio para el inicio de sesion: codigo numerico dibujado como trazos SVG.

No usa servicios externos ni librerias de imagenes. El SVG no contiene elementos <text>:
cada digito es una poli-linea definida en ``_TRAZOS`` (cuadricula de 10 x 16 unidades) a la
que se le aplica escala, rotacion, desplazamiento y deformacion aleatorios, mas lineas y
puntos de ruido que cruzan los digitos. Es una barrera contra automatizaciones simples,
no contra programas de reconocimiento de imagenes dedicados.

La respuesta nunca se guarda en claro: ``crear_desafio`` devuelve solo el HMAC-SHA256
(clave = SECRET_KEY de la app) del codigo con un nonce aleatorio.
"""
import base64
import hashlib
import hmac
import math
import secrets
import time

LONGITUD = 5
VIGENCIA_SEG = 300
ANCHO, ALTO = 200, 70

_AZAR = secrets.SystemRandom()

# Fuente de trazos: cada digito es una lista de poli-lineas (x 0..10, y 0..16).
_TRAZOS = {
    "0": [[(2, 0), (8, 0), (10, 3), (10, 13), (8, 16), (2, 16), (0, 13), (0, 3), (2, 0)]],
    "1": [[(1, 5), (6, 0), (6, 16)], [(2, 16), (10, 16)]],
    "2": [[(0, 3), (2, 0), (8, 0), (10, 3), (10, 6), (0, 16), (10, 16)]],
    "3": [[(0, 2), (2, 0), (8, 0), (10, 3), (10, 6), (8, 8), (4, 8)],
          [(8, 8), (10, 10), (10, 13), (8, 16), (2, 16), (0, 14)]],
    "4": [[(8, 16), (8, 0), (0, 11), (10, 11)]],
    "5": [[(10, 0), (1, 0), (0, 8), (7, 7), (10, 10), (10, 13), (8, 16), (2, 16), (0, 14)]],
    "6": [[(9, 1), (5, 0), (1, 3), (0, 8), (0, 13), (2, 16), (8, 16), (10, 13), (10, 10),
           (8, 7), (2, 7), (0, 9)]],
    "7": [[(0, 0), (10, 0), (4, 16)]],
    "8": [[(2, 8), (0, 5), (0, 3), (2, 0), (8, 0), (10, 3), (10, 5), (8, 8), (2, 8), (0, 11),
           (0, 13), (2, 16), (8, 16), (10, 13), (10, 11), (8, 8)]],
    "9": [[(1, 15), (5, 16), (9, 13), (10, 8), (10, 3), (8, 0), (2, 0), (0, 3), (0, 6),
           (2, 9), (8, 9), (10, 7)]],
}

_COLORES_DIGITO = ("#1b2a4a", "#142a5c", "#27324a")
_COLORES_RUIDO = ("#8a96a8", "#9aa6bd", "#7f8db0", "#b3a566")


def ahora():
    """Hora actual en segundos; punto unico para que las pruebas puedan reemplazarla."""
    return time.time()


def generar_codigo():
    """Codigo numerico aleatorio de LONGITUD digitos (las pruebas lo pueden reemplazar)."""
    return "".join(secrets.choice("0123456789") for _ in range(LONGITUD))


def _hmac(clave, nonce, codigo):
    mensaje = ("%s:%s" % (nonce, codigo)).encode("utf-8")
    return hmac.new(clave.encode("utf-8"), mensaje, hashlib.sha256).hexdigest()


def _digito(caracter, cx, cy, escala, giro):
    """Poli-lineas del digito ya transformadas (puntos en coordenadas del lienzo)."""
    coseno, seno = math.cos(giro), math.sin(giro)
    lineas = []
    for trazo in _TRAZOS[caracter]:
        puntos = []
        for x, y in trazo:
            x = (x - 5) + _AZAR.uniform(-0.6, 0.6)
            y = (y - 8) + _AZAR.uniform(-0.6, 0.6)
            xr = (x * coseno - y * seno) * escala + cx
            yr = (x * seno + y * coseno) * escala + cy
            puntos.append("%.1f,%.1f" % (xr, yr))
        lineas.append(" ".join(puntos))
    return lineas


def _svg(codigo):
    u = _AZAR.uniform
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
              'viewBox="0 0 %d %d">' % (ANCHO, ALTO, ANCHO, ALTO),
              '<rect width="%d" height="%d" fill="#f5f7fa"/>' % (ANCHO, ALTO)]
    # Ruido de fondo (puntos) y curvas.
    for _ in range(45):
        partes.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (
            u(0, ANCHO), u(0, ALTO), u(0.7, 1.8), _AZAR.choice(_COLORES_RUIDO)))
    for _ in range(2):
        partes.append('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" '
                      'stroke-width="1.4"/>' % (
                          u(0, 20), u(10, 60), u(60, 140), u(0, ALTO), u(180, ANCHO), u(10, 60),
                          _AZAR.choice(_COLORES_RUIDO)))
    # Digitos.
    paso = (ANCHO - 30) / LONGITUD
    for i, c in enumerate(codigo):
        cx = 15 + paso * (i + 0.5) + u(-3, 3)
        cy = ALTO / 2 + u(-5, 5)
        escala = u(2.5, 3.0)
        giro = math.radians(u(-18, 18))
        color = _AZAR.choice(_COLORES_DIGITO)
        grosor = u(3.0, 3.8)
        for linea in _digito(c, cx, cy, escala, giro):
            partes.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f" '
                          'stroke-linecap="round" stroke-linejoin="round"/>' % (linea, color, grosor))
    # Lineas de ruido que cruzan los digitos (se dibujan encima).
    for _ in range(4):
        partes.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                      'stroke-width="%.1f" stroke-linecap="round"/>' % (
                          u(0, 40), u(5, 65), u(160, ANCHO), u(5, 65),
                          _AZAR.choice(_COLORES_RUIDO), u(1.0, 1.6)))
    partes.append("</svg>")
    return "".join(partes)


def crear_desafio(clave):
    """Devuelve (imagen_data_uri, datos_de_sesion). Los datos no contienen el codigo."""
    codigo = generar_codigo()
    nonce = secrets.token_hex(16)
    svg = _svg(codigo)
    imagen = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
    datos = {"h": _hmac(clave, nonce, codigo), "n": nonce, "v": ahora() + VIGENCIA_SEG}
    return imagen, datos


def verificar(clave, datos, texto):
    """True si ``datos`` (de la sesion) esta vigente y ``texto`` coincide con el codigo."""
    if not isinstance(datos, dict) or not isinstance(texto, str):
        return False
    try:
        if ahora() > float(datos["v"]):
            return False
        esperado = str(datos["h"])
        nonce = str(datos["n"])
    except (KeyError, TypeError, ValueError):
        return False
    recibido = _hmac(clave, nonce, texto.strip())
    return hmac.compare_digest(recibido, esperado)
