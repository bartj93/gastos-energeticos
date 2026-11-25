#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Genera docs/formulario_proyecto/formulario_workshop.pdf.

Arma el formulario oficial del Workshop UNIDA (secciones I a XVII) a partir de
formulario_actualizado.md, mas anexos (capturas, manual de usuario, motivo de la
validacion no realizada y diagrama entidad-relacion), con membrete de UNIDA.

Uso:  python docs/formulario_proyecto/generar_formulario_pdf.py

Requiere: markdown, pillow, pymupdf y playwright (con Chrome instalado).
El HTML intermedio y las imagenes recortadas quedan en una carpeta temporal
fuera del repositorio.
"""
import base64
import html
import os
import re
import sys
import tempfile
from pathlib import Path

import markdown
import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
FP = ROOT / "docs" / "formulario_proyecto"
MEMB = FP / "membrete"
CAPS = ROOT / "docs" / "evidencias" / "capturas_2026-11-24"
SALIDA = FP / "formulario_workshop.pdf"
TMP = Path(os.environ.get("FORM_PDF_TMP", Path(tempfile.gettempdir()) / "formulario_pdf_unida"))
IMG = TMP / "img"

E = html.escape


# ----------------------------------------------------------------------------
# Imagenes
# ----------------------------------------------------------------------------
def _ultima_fila_con_contenido(im, tol=24):
    """Indice de la ultima fila que difiere del color de fondo (esquina inferior derecha)."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    bg = rgb.getpixel((w - 1, h - 1))
    px = rgb.load()
    paso = 3
    for y in range(h - 1, -1, -1):
        for x in range(0, w, paso):
            p = px[x, y]
            if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > tol:
                return y
    return h - 1


def preparar_imagen(nombre, alto_max_rel=None, sufijo=""):
    """Copia la captura a TMP recortando el fondo sobrante inferior.

    alto_max_rel: si se indica, recorta la parte superior hasta alto = ancho * rel.
    Devuelve (ruta_relativa, recortada: bool).
    """
    im = Image.open(CAPS / nombre).convert("RGB")
    w, h = im.size
    ult = _ultima_fila_con_contenido(im)
    alto = min(h, ult + 36)
    recortada = False
    if alto_max_rel is not None and alto > int(w * alto_max_rel):
        alto = int(w * alto_max_rel)
        recortada = True
    im = im.crop((0, 0, w, alto))
    destino = IMG / (Path(nombre).stem + sufijo + ".png")
    im.save(destino, optimize=True)
    return "img/" + destino.name, recortada


# ----------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------
def md(texto):
    h = markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])
    h = h.replace("<table>", '<table class="t">')
    if "<th>C.I.</th>" in h:  # tabla de estudiantes: C.I. y matricula en blanco, con ancho para completar
        h = h.replace("<table class=\"t\">", '<table class="t est">', 1)
        h = h.replace("<th>C.I.</th>", '<th style="width:2.5cm">C.I.</th>').replace("<th>Matrícula</th>", '<th style="width:2.5cm">Matrícula</th>')
    # tablas cortas: no se cortan entre paginas
    def corta(m):
        t = m.group(0)
        if t.count("<tr>") <= 12 and len(re.sub(r"<[^>]+>", "", t)) < 1800 and not m.group(1):
            return t.replace('<table class="t', '<table class="t corta', 1)
        return t
    h = re.sub(r'<table class="t( est)?">.*?</table>', corta, h, flags=re.S)
    return h


def leer(ruta):
    return Path(ruta).read_text(encoding="utf-8")


CASILLA = {"☐": "☐", "☒": "☒"}


def separar_secciones(texto):
    """Devuelve lista (titulo, cuerpo_md) de las secciones '## ...' del formulario."""
    texto = texto.replace("\r\n", "\n")
    partes = re.split(r"(?m)^## ", texto)[1:]
    out = []
    for p in partes:
        titulo, _, cuerpo = p.partition("\n")
        cuerpo = re.sub(r"(?m)^---\s*$", "", cuerpo).strip("\n")
        out.append((titulo.strip(), cuerpo))
    return out


# ----------------------------------------------------------------------------
# Seccion I (formato oficial: etiquetas, casillas y tablas de lineas)
# ----------------------------------------------------------------------------
LINEAS_INFORMATICA = [
    ("Tecnologías de la Información y Comunicaciones", [
        ("Big-Data", False),
        ("Sistemas de Información Gerencial", True),
        ("Diseño y desarrollo de aplicaciones móviles y web", True),
        ("Telemedicina", False),
        ("Sistemas empresariales", True),
        ("Redes y Comunicaciones", False),
        ("Sistemas inteligentes: robótica y automatizaciones", False),
    ]),
    ("Ingeniería de Software", [
        ("Computación en la Nube", False),
        ("Planeación de Proyectos de Software", True),
        ("Control de calidad del Software", True),
        ("Modelamiento para Aplicaciones móviles", False),
        ("Gestión de proyectos innovadores y sustentables", True),
    ]),
    ("Seguridad Informática", [
        ("Seguridad de la Información", False),
    ]),
]

LINEAS_INDUSTRIAL = [
    ("Optimización de Procesos Industriales", [
        "Análisis de Big Data para la mejora de procesos industriales.",
        "Sistemas de Información para la Gestión Industrial.",
        "Desarrollo de aplicaciones y herramientas para la optimización de la producción.",
        "Implementación de tecnologías para la telemedicina aplicada a entornos industriales.",
        "Sistemas empresariales adaptados a la industria.",
        "Automatización industrial y sistemas inteligentes.",
    ]),
    ("Gestión de Proyectos Industriales y Tecnológicos", [
        "Aplicación de la computación en la nube en entornos industriales.",
        "Planificación y gestión de proyectos de software para la industria.",
        "Aseguramiento de la calidad en sistemas y procesos industriales.",
        "Modelado para aplicaciones industriales y uso de tecnologías móviles.",
        "Gestión de proyectos innovadores y sostenibles en entornos industriales.",
    ]),
    ("Seguridad en Procesos Industriales", [
        "Seguridad de la información en entornos industriales.",
        "Desarrollo de estrategias y protocolos de seguridad para sistemas industriales.",
        "Implementación de medidas de ciberseguridad en la industria.",
        "Análisis de riesgos y protección de sistemas industriales.",
        "Medidas de seguridad informática y buenas prácticas en entornos industriales.",
    ]),
]

LINEAS_ELECTRONICA = [
    ("Tecnologías de la Información y Comunicaciones para la Ingeniería Electrónica", [
        "Integración de sistemas electrónicos y redes de comunicación.",
        "Desarrollo de dispositivos y sensores inteligentes para recolección de datos.",
        "Aplicaciones de la electrónica en telemedicina y sistemas de monitoreo remoto.",
        "Sistemas de control y automatización electrónica.",
        "Diseño de sistemas electrónicos para comunicaciones inalámbricas.",
        "Robótica y sistemas inteligentes con enfoque electrónico.",
    ]),
    ("Ingeniería de Software Adaptada a la Electrónica", [
        "Desarrollo de software para sistemas embebidos.",
        "Diseño y simulación de sistemas electrónicos mediante software especializado.",
        "Métodos de verificación y control de calidad de software embebido.",
        "Modelado y simulación de aplicaciones electrónicas en entornos móviles.",
        "Gestión de proyectos enfocados en hardware y software para electrónica.",
    ]),
    ("Seguridad Electrónica e Informática", [
        "Seguridad en sistemas embebidos y dispositivos electrónicos.",
        "Desarrollo de técnicas para proteger circuitos y sistemas electrónicos contra vulnerabilidades.",
        "Análisis y prevención de riesgos de seguridad en dispositivos electrónicos.",
        "Seguridad en comunicaciones y redes electrónicas.",
        "Criptografía y métodos de protección para sistemas electrónicos.",
    ]),
]

LINEAS_EXTENSION = [
    ("Prestaciones de Servicio",
     "Enfocada en la realización de proyectos y servicios que generen un impacto positivo en la comunidad, "
     "ofreciendo soluciones prácticas a problemas reales.", True),
    ("Publicaciones",
     "Orientada a la elaboración de artículos, ensayos y otros documentos que difundan conocimientos, resultados "
     "de investigación y experiencias prácticas, fortaleciendo la vinculación con el entorno académico y profesional.", False),
    ("Eventos Académicos",
     "Incluye la organización y participación en congresos, seminarios, talleres y otras actividades que promuevan "
     "el intercambio de conocimientos y el aprendizaje continuo.", False),
    ("Adquisición de Experiencia y Conocimiento",
     "Se centra en la participación en prácticas profesionales, pasantías, visitas técnicas y otros espacios que "
     "permitan a los estudiantes desarrollar habilidades y conocimientos aplicables a su campo de estudio.", False),
]


def marca(b):
    return "☒" if b else ""


def tabla_lineas(titulo, grupos, con_marca_dato):
    filas = []
    for grupo, items in grupos:
        for i, it in enumerate(items):
            desc, m = it if isinstance(it, tuple) else (it, False)
            celda_g = f'<td class="grp" rowspan="{len(items)}">{E(grupo)}</td>' if i == 0 else ""
            filas.append(f'<tr>{celda_g}<td>{E(desc)}</td><td class="mk">{marca(m)}</td></tr>')
    return (
        f'<h4 class="carrera">{E(titulo)}</h4>'
        '<table class="t lineas"><thead><tr><th>Línea de Investigación</th><th>Descripción</th>'
        '<th class="mkh">Marcar</th></tr></thead><tbody>' + "".join(filas) + "</tbody></table>"
    )


def tabla_extension():
    filas = "".join(
        f'<tr><td class="grp">{E(n)}</td><td>{E(d)}</td><td class="mk">{marca(m)}</td></tr>'
        for n, d, m in LINEAS_EXTENSION
    )
    return (
        '<table class="t lineas"><thead><tr><th>Línea</th><th>Descripción</th><th class="mkh">Marcar</th></tr></thead>'
        f"<tbody>{filas}</tbody></table>"
    )


def campos(bloque_md):
    """Convierte '- **Etiqueta:** valor' en bloques etiqueta/valor del formulario."""
    out = []
    for linea in bloque_md.strip().split("\n"):
        linea = linea.strip()
        if not linea.startswith("- **"):
            continue
        m = re.match(r"- \*\*(.+?):\*\*\s*(.*)$", linea)
        etiqueta, valor = m.group(1), m.group(2)
        if etiqueta == "Entregable final del proyecto":
            nota = ""
            mn = re.search(r"\s(\*Se mantiene.*\*)\s*$", valor)
            if mn:
                nota = mn.group(1)
                valor = valor[: mn.start()]
            casillas = [c.strip() for c in re.split(r"(?=[☐☒])", valor) if c.strip()]
            cs = "".join(f'<span class="cb">{E(c)}</span>' for c in casillas)
            out.append(f'<div class="f"><b>{E(etiqueta)}:</b></div><div class="chk">{cs}</div>')
            if nota:
                out.append('<div class="nota">' + markdown.markdown(nota).replace("<p>", "").replace("</p>", "") + "</div>")
            continue
        val_html = markdown.markdown(valor).replace("<p>", "").replace("</p>", "")
        if etiqueta == "Facultad":
            out.append(f'<div class="f"><b>{E(etiqueta)}:</b> {val_html}</div>')
        else:
            out.append(f'<div class="f"><b>{E(etiqueta)}:</b></div><div class="v">{val_html}</div>')
    return "\n".join(out)


def seccion_i(cuerpo):
    cabeza, _, resto = cuerpo.partition("### Vinculación")
    # Se verifican las marcas contra el .md (fuente de verdad).
    for nombre, marcada in [(n, m) for _, its in LINEAS_INFORMATICA for n, m in its]:
        patron = re.compile(r"\|[^|\n]*" + re.escape(nombre) + r"\s*\|\s*(Sí|No)\s*\|")
        mm = patron.search(resto)
        if marcada:
            assert mm and mm.group(1) == "Sí", f"Marca no coincide con el .md: {nombre}"
    assert "Marcada: **Prestaciones de Servicio**" in resto
    h = campos(cabeza)
    h += '<h3>Vinculación con la línea de investigación de la carrera</h3><p class="peq">Marcar las líneas que corresponde.</p>'
    h += tabla_lineas("INGENIERÍA INFORMÁTICA", LINEAS_INFORMATICA, True)
    h += tabla_lineas("INGENIERÍA INDUSTRIAL", LINEAS_INDUSTRIAL, False)
    h += tabla_lineas("INGENIERÍA ELECTRÓNICA", LINEAS_ELECTRONICA, False)
    h += "<h3>Línea de extensión</h3><p class=\"peq\">Vinculación con la línea de Extensión de la carrera. Marcar las líneas que corresponde.</p>"
    h += tabla_extension()
    return h


# ----------------------------------------------------------------------------
# Ajustes explicitos sobre el texto del .md (hechos verificables posteriores)
# ----------------------------------------------------------------------------
AJUSTES = [
    # IX: las capturas ya existen (2026-11-24).
    ("Capturas de pantalla: pendientes de guardar en `docs/evidencias/`.",
     "Capturas de pantalla con fecha 2026-11-24 en `docs/evidencias/capturas_2026-11-24/` (Anexo A)."),
    # X: el manual ya tiene capturas.
    ("el manual aún no se revisó con una persona no técnica ni tiene capturas.",
     "el manual aún no se revisó con una persona no técnica; sus capturas de pantalla figuran en los Anexos A y B."),
    # 11.2 actividad 6
    ("pendientes capturas y armado de diapositivas.", "capturas de pantalla incluidas en el Anexo A; pendiente el armado de diapositivas."),
    # XVII
    ("Casos de prueba (14) y resultados", "Casos de prueba (17) y resultados"),
    ("`db/01_create_database.sql` a `db/06_seed_demo.sql` | Disponible", "`db/01_create_database.sql` a `db/07_auditoria.sql` | Disponible"),
    ("`docs/decisiones/ADR-001` a `ADR-005`", "`docs/decisiones/ADR-001` a `ADR-006`"),
    ("Disponible (sin capturas ni revisión con una persona no técnica)",
     "Disponible (incluido como Anexo B, con capturas; sin revisión con una persona no técnica)"),
    ("- Capturas de pantalla del sistema con fecha (por ejemplo, el tablero para CP-14) en `docs/evidencias/`.\n", ""),
]


def aplicar_ajustes(cuerpo, usados):
    for a, b in AJUSTES:
        if a in cuerpo:
            cuerpo = cuerpo.replace(a, b)
            usados.append(a)
    return cuerpo


# ----------------------------------------------------------------------------
# Anexos
# ----------------------------------------------------------------------------
class Fig:
    def __init__(self, prefijo):
        self.n = 0
        self.prefijo = prefijo

    def sig(self):
        self.n += 1
        return f"{self.prefijo}{self.n}"


def fig_html(src, ancho_cm, num, texto, nota_recorte=False, extra_cls=""):
    t = texto + (" Se muestra la parte superior de la pantalla." if nota_recorte else "")
    return (
        f'<figure class="fig {extra_cls}"><img src="{src}" style="width:{ancho_cm}cm" alt="">'
        f"<figcaption>Figura {num}. {E(t)}</figcaption></figure>"
    )


ANEXO_A = [
    # (grupo, [(archivo, descripcion, titulo_caption, ancho_cm, rel_recorte, movil)])
    ("Pantallas del administrador (escritorio)", [
        ("01_inicio_sesion.png", "Pantalla de ingreso con usuario, contraseña y código de verificación de cinco dígitos; indica que es una versión de prueba con datos ficticios.",
         "Inicio de sesión", 14.5, None),
        ("02_inicio.png", "Resumen general (gasto del último período, comercios, establecimientos, medidores y alertas), alertas recientes y accesos rápidos a las demás pantallas.",
         "Inicio", 11.5, None),
        ("03_tablero.png", "Tarjetas de resumen, gráfico de barras del gasto por mes, gráfico de líneas del consumo y tabla de detalle por período.",
         "Tablero", 15.2, None),
        ("04_comercios.png", "Formularios de comercio y de establecimiento o sucursal (con presupuesto por defecto y umbral de aumento) y listado de establecimientos por comercio.",
         "Comercios y establecimientos", 15.2, None),
        ("05_medidores.png", "Formulario de nuevo medidor y listado de los medidores registrados por establecimiento.",
         "Medidores", 15.2, None),
        ("06_lecturas.png", "Registro de una lectura de medidor y su historial, con el consumo calculado entre lecturas consecutivas.",
         "Lecturas", 15.2, None),
        ("07_facturas.png", "Formulario de nueva factura y listado de facturas registradas, con filtros y acciones de edición y eliminación.",
         "Facturas", 15.2, 1.0),
        ("08_presupuestos.png", "Presupuesto base del establecimiento, presupuesto de un mes en particular y lista de presupuestos definidos.",
         "Presupuestos", 15.2, None),
        ("09_alertas.png", "Cálculo de alertas por período y listado de las alertas generadas (presupuesto superado y aumento sobre el umbral).",
         "Alertas", 15.2, None),
        ("10_comparar.png", "Comparación entre sucursales de un comercio en un período, con variaciones absoluta y porcentual y gráfico de barras.",
         "Comparar", 15.2, None),
        ("11_reportes.png", "Reporte consolidado por comercio, establecimiento y mes, con botones para imprimir y descargar en formato CSV.",
         "Reportes", 15.2, 1.15),
        ("12_usuarios.png", "Pantalla del administrador para crear usuarios y listado de usuarios con su rol y comercio asociado.",
         "Usuarios (administrador)", 15.2, None),
    ]),
    ("Vista del dueño de un comercio (escritorio)", [
        ("13_dueno_inicio.png", "Pantalla de inicio con la sesión de un usuario con rol dueño: la barra superior muestra su usuario y su comercio, y el menú no incluye la opción Usuarios.",
         "Inicio del usuario dueño", 12.5, None),
        ("14_dueno_comercios.png", "Pantalla Comercios del mismo usuario: solo aparece el comercio al que está asociado.",
         "Comercios del usuario dueño", 15.2, None),
    ]),
]

ANEXO_A_MOVIL = [
    ("15_movil_inicio_sesion.png", "Inicio de sesión en celular", None),
    ("16_movil_tablero.png", "Tablero en celular", None),
    ("17_movil_facturas.png", "Facturas en celular", None),
]


def anexo_a_html():
    f = Fig("A")
    out = ['<div class="anexo-inicio"><h2 class="anexo">ANEXO A – CAPTURAS DE PANTALLA DEL SISTEMA</h2></div>']
    out.append(
        "<p>Capturas de la aplicación en funcionamiento, tomadas el 24 de noviembre de 2026. "
        "<b>Todos los datos que aparecen son ficticios</b> (datos de demostración de <code>db/06_seed_demo.sql</code>: "
        "Comercio Demo A y Comercio Demo B); no corresponden a comercios reales.</p>"
    )
    for grupo, items in ANEXO_A:
        out.append(f"<h3>{E(grupo)}</h3>")
        for archivo, desc, titulo, ancho, rel in items:
            src, rec = preparar_imagen(archivo, rel)
            num = f.sig()
            out.append(
                '<div class="bloque">'
                f"<p class=\"desc\">{E(desc)}</p>"
                + fig_html(src, ancho, num, titulo + ".", rec)
                + "</div>"
            )
    out.append("<h3>Vista en celular</h3>")
    imgs = []
    for archivo, titulo, rel in ANEXO_A_MOVIL:
        src, _ = preparar_imagen(archivo, rel)
        num = f.sig()
        imgs.append(fig_html(src, 5.0, num, titulo + ".", False, "movil"))
    out.append(
        '<div class="bloque"><p class="desc">La interfaz se adapta a pantallas pequeñas: inicio de sesión, tablero y '
        "formulario de facturas vistos a 375 px de ancho. La aplicación no es una aplicación móvil nativa.</p>"
        '<div class="fila3">' + "".join(imgs) + "</div></div>"
    )
    return "\n".join(out)


# --- Manual ------------------------------------------------------------------
# Figuras del manual: clave -> lista de (archivo, ancho_cm, caption)
MANUAL_FIGS = {
    "menu_movil": [("16_movil_tablero.png", 4.6, "El menú de la aplicación en un celular se abre con el botón \"Menú\".")],
    "inicio": [("02_inicio.png", 11.5, "Pantalla Inicio: resumen general, alertas recientes y accesos rápidos.")],
    "comercios": [("04_comercios.png", 11.5, "Pantalla Comercios: formularios de comercio y de establecimiento.")],
    "medidores": [("05_medidores.png", 11.5, "Pantalla Medidores: formulario y listado de medidores.")],
    "lecturas": [("06_lecturas.png", 11.5, "Pantalla Lecturas: historial de un medidor con la columna \"Consumo calculado\".")],
    "facturas": [("07_facturas.png", 11.5, "Pantalla Facturas: formulario \"Nueva factura\" y listado de facturas registradas.")],
    "presupuestos": [("08_presupuestos.png", 11.5, "Pantalla Presupuestos: presupuesto base, presupuesto de un mes y períodos definidos.")],
    "tablero": [("03_tablero.png", 11.5, "Pantalla Tablero: tarjetas, gráfico de barras, gráfico de líneas y detalle por período.")],
    "comparar": [("10_comparar.png", 11.5, "Pantalla Comparar, opción \"Entre sucursales\": tabla y gráfico de barras.")],
    "alertas": [("09_alertas.png", 11.5, "Pantalla Alertas: cálculo por período y lista de alertas generadas.")],
    "reportes": [("11_reportes.png", 11.5, "Pantalla Reportes: tabla del reporte generado con las opciones de imprimir y descargar CSV.")],
    "login": [("01_inicio_sesion.png", 10.6, "Pantalla de ingreso con código de verificación (versión publicada)."),
              ("15_movil_inicio_sesion.png", 4.0, "El mismo ingreso en un celular.")],
    "facturas_movil": [("17_movil_facturas.png", 4.6, "Formulario de facturas en un celular.")],
    "usuarios": [("12_usuarios.png", 11.5, "Pantalla Usuarios (solo administrador): alta de usuarios y listado.")],
    "dueno": [("13_dueno_inicio.png", 11.0, "Inicio visto por un usuario dueño: la barra indica el comercio y no hay menú Usuarios."),
              ("14_dueno_comercios.png", 11.0, "Comercios visto por el mismo usuario: solo su comercio.")],
}

MANUAL_CAPTURAS_ORDEN = ["menu_movil", "inicio", "comercios", "medidores", "lecturas", "facturas",
                         "presupuestos", "tablero", "comparar", "alertas", "reportes"]

# Figuras que se agregan tras una linea ancla del manual (inicio de linea).
MANUAL_ANCLAS = [
    ("3. Presione para ingresar.", "login"),
    ("Si no logra leer los dígitos", None),
    ("El listado inferior puede filtrarse por establecimiento y por período, y muestra el total", "facturas_movil"),
    ("**Qué ve un dueño:**", "dueno"),
]


def figura_manual_html(clave, contador, rel_figs):
    items = MANUAL_FIGS[clave]
    partes = []
    for archivo, ancho, cap in items:
        # recorte: las pantallas altas se muestran por su parte superior
        movil = archivo.startswith(("15_", "16_", "17_"))
        src, rec = preparar_imagen(archivo, None if movil else 0.72, "_m")
        if movil:
            # solo la parte superior de la pantalla del celular
            src, rec = preparar_imagen(archivo, 1.45, "_m")
        contador[0] += 1
        t = cap + (" Se muestra la parte superior de la pantalla." if rec else "")
        partes.append(
            f'<figure class="fig"><img src="{src}" style="width:{ancho}cm" alt="">'
            f"<figcaption>Figura {contador[0]}. {E(t)}</figcaption></figure>"
        )
    if clave == "login":
        return '<div class="fila-fig">' + "".join(partes) + "</div>"
    return "".join(partes)


def anexo_b_html():
    texto = leer(ROOT / "docs" / "manual_usuario.md").replace("\r\n", "\n")
    lineas = texto.split("\n")
    nuevas = []
    capt_i = 0
    for ln in lineas:
        if ln.startswith("# Manual básico") or ln.startswith("**Sistema de gestión")                 or ln.startswith("Los ejemplos de este manual usan"):
            continue  # titulo, subtitulo y aviso: ya los pone la plantilla
        if ln.strip() == "---":
            nuevas.append("")
            continue
        if ln.startswith("> [Captura sugerida:"):
            nuevas.append("")
            nuevas.append(f"@@FIG:{MANUAL_CAPTURAS_ORDEN[capt_i]}@@")
            nuevas.append("")
            capt_i += 1
            continue
        nuevas.append(ln)
        for ancla, clave in MANUAL_ANCLAS:
            if clave and ln.startswith(ancla):
                if clave == "login":
                    continue
                nuevas.append("")
                nuevas.append(f"@@FIG:{clave}@@")
                nuevas.append("")
    assert capt_i == len(MANUAL_CAPTURAS_ORDEN), "cambió la cantidad de capturas sugeridas en el manual"
    # Login: la figura va despues del ultimo parrafo de esa seccion (antes de '## 3.')
    cuerpo = "\n".join(nuevas)
    cuerpo = cuerpo.replace("\n## 3. Cómo usar cada pantalla", "\n@@FIG:login@@\n\n## 3. Cómo usar cada pantalla", 1)
    h = md(cuerpo)
    cont = [0]

    def rep(m):
        return figura_manual_html(m.group(1), cont, None)

    h = re.sub(r"<p>@@FIG:(\w+)@@</p>", rep, h)
    assert "@@FIG" not in h
    intro = (
        '<div class="anexo-inicio"><h2 class="anexo">ANEXO B – MANUAL DE USUARIO</h2></div>'
        '<p class="intro-manual">Manual básico del <b>Sistema de gestión y análisis de gastos energéticos para pequeños '
        "comercios</b>. Las capturas muestran datos de demostración ficticios, no de comercios reales.</p>"
    )
    return intro + '<div class="manual">' + h + "</div>"


def anexo_c_html():
    texto = leer(ROOT / "docs" / "evidencias" / "2026-11-18_motivo_validacion_no_realizada.md").replace("\r\n", "\n")
    texto = re.sub(r"(?m)^# .*\n", "", texto, count=1)
    h = md(texto)
    h = h.replace("<h2>", "<h3>").replace("</h2>", "</h3>")
    return (
        '<div class="anexo-inicio"><h2 class="anexo">ANEXO C – MOTIVO DE LA VALIDACIÓN NO REALIZADA</h2></div>'
        '<p class="intro-manual">Documento <code>docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md</code>, '
        "reproducido sin cambios de contenido.</p><div class=\"manual\">" + h + "</div>"
    )


def anexo_d_html(png_rel):
    texto = leer(ROOT / "db" / "diagrama_er.md").replace("\r\n", "\n")
    # Notas y objetos programables (se reproduce lo que sigue al bloque mermaid)
    resto = texto.split("```", 2)[2] if texto.count("```") >= 2 else ""
    resto = resto.strip()
    h = md(resto)
    h = h.replace("<h2>", "<h3>").replace("</h2>", "</h3>")
    intro = texto.split("```mermaid")[0]
    intro = re.sub(r"(?m)^# .*\n", "", intro).strip()
    return (
        '<div class="anexo-inicio"><h2 class="anexo">ANEXO D – DIAGRAMA ENTIDAD-RELACIÓN</h2></div>'
        + md(intro)
        + f'<figure class="fig er"><img src="{png_rel}" alt=""><figcaption>Figura D1. Diagrama entidad-relación de la base de datos GastosEnergeticos.</figcaption></figure>'
        + '<div class="manual">' + h + "</div>"
    )


def render_mermaid(browser):
    """Renderiza el diagrama Mermaid de db/diagrama_er.md a PNG (necesita internet para cargar mermaid)."""
    texto = leer(ROOT / "db" / "diagrama_er.md").replace("\r\n", "\n")
    m = re.search(r"```mermaid\n(.*?)```", texto, re.S)
    codigo = m.group(1)
    pagina = (
        "<!doctype html><html><head><meta charset='utf-8'><style>body{margin:0;background:#fff;font-family:Arial}"
        "#w{display:inline-block;padding:12px;background:#fff}</style></head><body><div id='w'>"
        f"<pre class='mermaid'>{E(codigo)}</pre></div>"
        "<script src='https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js'></script>"
        "<script>mermaid.initialize({startOnLoad:true,theme:'neutral',er:{useMaxWidth:false},"
        "themeVariables:{fontSize:'15px'}});</script></body></html>"
    )
    ruta = TMP / "mermaid.html"
    ruta.write_text(pagina, encoding="utf-8")
    ctx = browser.new_context(device_scale_factor=2.2, viewport={"width": 1600, "height": 1200})
    pg = ctx.new_page()
    pg.goto(ruta.as_uri())
    try:
        pg.wait_for_selector("#w svg", timeout=30000)
        pg.wait_for_timeout(800)
        destino = IMG / "diagrama_er.png"
        pg.locator("#w").screenshot(path=str(destino))
        from PIL import ImageChops
        im = Image.open(destino).convert("RGB")
        caja = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).convert("L").point(lambda v: 255 if v > 12 else 0).getbbox()
        if caja:
            m = 20
            im.crop((max(caja[0] - m, 0), max(caja[1] - m, 0), min(caja[2] + m, im.size[0]), min(caja[3] + m, im.size[1]))).save(destino)
        ctx.close()
        return "img/diagrama_er.png"
    except Exception as exc:  # sin internet: se usa la tabla de entidades
        print("AVISO: no se pudo renderizar Mermaid:", exc, file=sys.stderr)
        ctx.close()
        return None


# ----------------------------------------------------------------------------
# Pagina completa
# ----------------------------------------------------------------------------
CSS = """
@page { size: A4; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 12pt; line-height: 1.32; color: #000; margin: 0; }
code { font-family: Consolas, 'Courier New', monospace; font-size: 0.8em; overflow-wrap: anywhere; }
p { margin: 0 0 7pt; }
h2 { font-size: 12pt; font-weight: bold; margin: 12pt 0 8pt; break-after: avoid; }
h3 { font-size: 11pt; font-weight: bold; margin: 11pt 0 6pt; break-after: avoid; }
h4.carrera { font-size: 11pt; text-align: center; margin: 12pt 0 8pt; break-after: avoid; }
ul, ol { margin: 0 0 7pt; padding-left: 20pt; }
li { margin-bottom: 3pt; }
.f { font-weight: normal; margin: 7pt 0 2pt; break-after: avoid; }
.f b { font-weight: bold; }
.v { margin: 0 0 4pt; }
.chk { margin: 2pt 0 4pt; }
.cb { display: inline-block; white-space: nowrap; margin-right: 14pt; margin-bottom: 4pt; font-family: Arial, 'Segoe UI Symbol', sans-serif; }
.peq { break-after: avoid; }
.nota, .peq { font-size: 9.5pt; font-style: italic; color: #333; margin: 2pt 0 6pt; }
.peq { font-style: normal; }
table.t { width: 100%; border-collapse: collapse; margin: 6pt 0 10pt; font-size: 8.6pt; line-height: 1.22; table-layout: auto; }
table.t th { background: #5b9bd5; color: #fff; font-weight: bold; text-align: center; padding: 5pt 4pt; border: 1px solid #000; font-size: 9.5pt; line-height: 1.15; }
table.t td { border: 1px solid #000; padding: 3pt 4pt; vertical-align: top; overflow-wrap: break-word; }
table.corta { break-inside: avoid; }
table.est td { height: 0.85cm; vertical-align: middle; }
table.t thead { display: table-header-group; }
table.t tr { break-inside: avoid; }
table.t code { font-size: 0.86em; }
table.lineas { font-size: 10pt; }
table.lineas th { font-size: 9.5pt; padding: 3pt 4pt; }
table.lineas td { border-color: #555; padding: 2pt 5pt; }
table.lineas td.grp { font-weight: bold; vertical-align: middle; width: 31%; }
table.lineas td.mk, table.lineas th.mkh { text-align: center; width: 13%; font-family: 'Segoe UI Symbol', Arial, sans-serif; font-size: 11pt; vertical-align: middle; }
table.lineas th.mkh { font-family: Arial, sans-serif; font-size: 9.5pt; }
section.sec { }
.anexo-inicio { break-before: page; }
h2.anexo { font-size: 12pt; margin-top: 0; }
.manual { font-size: 10.5pt; }
.manual h2 { font-size: 12pt; margin: 14pt 0 6pt; }
.manual h3 { font-size: 11pt; margin: 10pt 0 5pt; }
.manual p, .manual li { margin-bottom: 5pt; }
.manual pre { background: #f3f3f3; border: 1px solid #ccc; padding: 5pt 7pt; font-size: 8pt; white-space: pre-wrap; overflow-wrap: anywhere; }
.manual pre code { font-size: 1em; }
.manual table.t { font-size: 8.8pt; }
.manual blockquote { margin: 4pt 0; padding-left: 8pt; border-left: 3pt solid #b3d1eb; }
.intro-manual { font-size: 10.5pt; }
figure.fig { margin: 8pt 0 10pt; text-align: center; break-inside: avoid; }
figure.fig img { display: block; margin: 0 auto 4pt; border: 0.6pt solid #bbb; max-width: 100%; height: auto; }
figure.fig figcaption { font-style: italic; font-size: 9.5pt; line-height: 1.25; }
figure.er img { border: 0; width: 16.2cm; height: auto; max-width: 100%; }
.bloque { break-inside: avoid; margin-bottom: 10pt; }
.bloque .desc { font-size: 10pt; margin-bottom: 3pt; break-after: avoid; }
.fila3 { display: flex; justify-content: space-between; align-items: flex-start; gap: 8pt; }
.fila3 figure.fig { margin: 4pt 0; flex: 1 1 0; }
.fila3 figure.fig img { margin: 0 auto 4pt; }
.fila-fig { display: flex; justify-content: center; align-items: flex-start; gap: 16pt; break-inside: avoid; margin: 8pt 0 10pt; }
.fila-fig figure.fig { margin: 0; }
.fila-fig figure.fig img { max-width: none; }
/* membrete */
.mw { position: fixed; z-index: -1; left: 50%; top: 50%; width: 11.6cm; margin-left: -5.8cm; margin-top: -9.2cm; mix-blend-mode: multiply; }
.mw img { width: 100%; display: block; }
"""


def membrete_html():
    """Marca de agua (elemento fijo, se repite en cada pagina impresa)."""
    return '<div class="mw"><img src="membrete/marca_agua_unida.png" alt=""></div>'


def _b64(ruta):
    return "data:image/png;base64," + base64.b64encode(Path(ruta).read_bytes()).decode("ascii")


def plantilla_cabecera():
    return (
        "<style>html{-webkit-print-color-adjust:exact}</style>"
        '<div style="width:100%;text-align:center;padding-top:0.75cm;margin:0">'
        f'<img src="{_b64(MEMB / "logo_unida.png")}" style="height:1.62cm">'
        "</div>"
    )


def plantilla_pie():
    est = "font-family:Calibri,Carlito,Arial,sans-serif;"
    tit = "color:#3a5f8f;font-weight:bold;font-size:6.6pt;"
    sede = lambda t, a, tel: (
        f'<div style="flex:1;text-align:center;{est}font-size:6.6pt;line-height:1.45;padding-top:0.32cm">'
        f'<div style="{tit}">{t}</div>{a}<br>{tel}</div>'
    )
    return (
        "<style>html{-webkit-print-color-adjust:exact}</style>"
        '<div style="width:100%;margin:0;padding:0 0 0 0;position:relative">'
        '<div style="border-top:0.7pt solid #8db6e0;margin:0 1.6cm"></div>'
        f'<div style="display:flex;align-items:flex-start;margin:0.28cm 1.6cm 0 1.6cm;{est}">'
        f'<div style="width:2.9cm;text-align:center;{est}{tit}line-height:1.3">'
        f'<img src="{_b64(MEMB / "qr_mision_vision.png")}" style="width:1.2cm;height:1.2cm;display:block;margin:0 auto 0.08cm">'
        "Misión y Visión<br>Res. Nº 29/19</div>"
        + sede("FILIAL CIUDAD DEL ESTE", "Avda. del Lago e/ Capitán Acosta", "Teléfono: (061) 504 351")
        + sede("SEDE ASUNCIÓN", "Avda. Venezuela 1353 c/ Tte. Insaurralde", "Teléfono: (021) 288 9000")
        + sede("FILIAL CAMBYRETÁ", "Ruta 14 c/ Ladislao Castevi", "Teléfono: 0985 394 618")
        + "</div>"
        f'<div style="text-align:center;{est}font-size:8.5pt;margin-top:0.05cm">www.unida.edu.py</div>'
        "</div>"
    )


def portada_html():
    css = """
    @page { size: A4; margin: 0; }
    html { -webkit-print-color-adjust: exact; }
    body { margin: 0; font-family: Arial, Helvetica, sans-serif; color: #000; text-align: center; }
    .p { width: 21cm; height: 29.6cm; padding-top: 3.4cm; overflow: hidden; }
    html, body { height: 29.6cm; overflow: hidden; }
    .logo { width: 3.25cm; }
    .u { font-weight: bold; font-size: 11pt; margin-top: 1.25cm; }
    .fa { font-weight: bold; font-size: 11pt; margin-top: 0.55cm; }
    .t1 { font-weight: bold; font-style: italic; font-size: 22pt; margin-top: 1.55cm; }
    .t2 { font-size: 11.5pt; margin: 0.15cm auto 0; width: 14cm; line-height: 1.25; }
    .ods { font-weight: bold; font-size: 11pt; margin-top: 0.2cm; }
    .w { font-weight: bold; font-size: 11pt; margin-top: 1.5cm; }
    .l { font-weight: bold; font-style: italic; font-size: 11pt; margin-top: 0.95cm; }
    .c { font-weight: bold; font-style: italic; font-size: 11pt; margin-top: 3.6cm; }
    .y { font-weight: bold; font-style: italic; font-size: 11pt; margin-top: 0.9cm; }
    """
    return (
        f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Portada</title><style>{css}</style></head><body>"
        '<div class="p"><img class="logo" src="membrete/logo_unida.png" alt="UNIDA">'
        '<div class="u">UNIVERSIDAD DE LA INTEGRACIÓN DE LAS AMÉRICAS</div>'
        '<div class="fa">FACULTAD DE INGENIERÍA</div>'
        '<div class="t1">GASTOS ENERGÉTICOS</div>'
        '<div class="t2">SISTEMA DE GESTIÓN Y ANÁLISIS DE GASTOS ENERGÉTICOS PARA PEQUEÑOS COMERCIOS</div>'
        '<div class="ods">ODS 7 – Energía asequible y no contaminante</div>'
        '<div class="ods">ODS 9 (complementario) – Industria, innovación e infraestructura</div>'
        '<div class="w">WORKSHOP DE INGENIERÍA</div>'
        '<div class="l">“Ingeniería Sostenible: Tecnología con Impacto”</div>'
        '<div class="c">Paraguay</div><div class="y">2026</div>'
        "</div></body></html>"
    )


def cuerpo_html(er_png):
    texto = leer(FP / "formulario_actualizado.md").replace("\r\n", "\n")
    secciones = separar_secciones(texto)
    usados = []
    partes = []
    for titulo, cuerpo in secciones:
        cuerpo = aplicar_ajustes(cuerpo, usados)
        if titulo.startswith("I. "):
            h = seccion_i(cuerpo)
        else:
            # Cedula y matricula: celdas en blanco, nunca datos personales
            cuerpo = cuerpo.replace("[completar en el Word]", " ")
            h = md(cuerpo)
        if titulo.startswith("XVII."):
            lista = (
                "<p>Anexos incluidos en este documento:</p><ul>"
                "<li>Anexo A – Capturas de pantalla del sistema (datos de demostración ficticios).</li>"
                "<li>Anexo B – Manual de usuario.</li>"
                "<li>Anexo C – Motivo de la validación no realizada.</li>"
                "<li>Anexo D – Diagrama entidad-relación.</li></ul>"
                "<p>Otros anexos disponibles en el repositorio del proyecto:</p>"
            )
            h = lista + h
        partes.append(f"<section class='sec'><h2>{E(titulo)}</h2>{h}</section>")
    faltan = [a for a, _ in AJUSTES if a not in usados]
    if faltan:
        print("AVISO: ajustes no aplicados (el .md cambió):", faltan, file=sys.stderr)
    cuerpo = "\n".join(partes)
    cuerpo += anexo_a_html() + anexo_b_html() + anexo_c_html() + anexo_d_html(er_png)
    return (
        "<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Formulario de proyecto - Workshop de Ingeniería</title>"
        f"<style>{CSS}</style></head><body>{membrete_html()}{cuerpo}</body></html>"
    )


# Titulos buscados en el PDF para el indice (seccion -> pagina)
INDICE = [
    "I. DATOS GENERALES DEL PROYECTO", "II. EQUIPO DEL PROYECTO", "III. NECESIDAD O PROBLEMA DEL ENTORNO",
    "IV. POBLACIÓN BENEFICIARIA", "V. SOLUCIÓN PROPUESTA", "VI. VINCULACIÓN CON LOS OBJETIVOS",
    "VII. OBJETIVOS Y METAS", "VIII. IMPACTO ESPERADO", "IX. MÉTRICAS E INDICADORES",
    "X. RESULTADOS ESPERADOS", "XI. METODOLOGÍA Y PLAN", "XII. RECURSOS NECESARIOS",
    "XIII. PRESUPUESTO Y FUENTE", "XIV. RIESGOS Y MEDIDAS", "XV. SOSTENIBILIDAD Y CONTINUIDAD",
    "XVI. PRESENTACIÓN DEL PROYECTO", "XVII. ANEXOS", "ANEXO A –", "ANEXO B –", "ANEXO C –", "ANEXO D –",
]


def indice(pdf):
    doc = pymupdf.open(str(pdf))
    res = []
    desde = 1
    for t in INDICE:
        for i in range(desde, len(doc)):
            texto = doc[i].get_text()
            if any(l.strip().startswith(t) for l in texto.split("\n")):
                res.append((t, i + 1))
                desde = i
                break
        else:
            res.append((t, None))
    return res, len(doc)


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(exist_ok=True)
    # Recursos del membrete junto al HTML (rutas relativas simples)
    destino_m = TMP / "membrete"
    destino_m.mkdir(exist_ok=True)
    for f in ("logo_unida.png", "marca_agua_unida.png", "qr_mision_vision.png"):
        (destino_m / f).write_bytes((MEMB / f).read_bytes())

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        er = render_mermaid(browser)
        if er is None:
            raise SystemExit("No se pudo renderizar el diagrama ER (se necesita internet para Mermaid).")
        (TMP / "portada.html").write_text(portada_html(), encoding="utf-8")
        (TMP / "cuerpo.html").write_text(cuerpo_html(er), encoding="utf-8")
        pg = browser.new_page()
        pg.goto((TMP / "portada.html").as_uri())
        pg.wait_for_timeout(300)
        pg.pdf(path=str(TMP / "portada.pdf"), format="A4", print_background=True, prefer_css_page_size=True)
        pg.goto((TMP / "cuerpo.html").as_uri())
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(800)
        pg.pdf(path=str(TMP / "cuerpo.pdf"), format="A4", print_background=True, display_header_footer=True,
               header_template=plantilla_cabecera(), footer_template=plantilla_pie(),
               margin={"top": "3.3cm", "bottom": "3.5cm", "left": "2.4cm", "right": "2.4cm"})
        browser.close()

    final = pymupdf.open(str(TMP / "portada.pdf"))
    final.insert_pdf(pymupdf.open(str(TMP / "cuerpo.pdf")))
    final.set_metadata({"title": "Formulario de proyecto – Workshop de Ingeniería 2026.2 – Gastos Energéticos",
                        "author": "Equipo del proyecto – UNIDA", "subject": "Base de Datos II"})
    final.save(str(SALIDA), deflate=True, garbage=3)
    final.close()
    res, n = indice(SALIDA)
    print(f"PDF generado: {SALIDA} ({n} páginas)")
    for t, pgn in res:
        print(f"  {t} -> {pgn}")


if __name__ == "__main__":
    main()
