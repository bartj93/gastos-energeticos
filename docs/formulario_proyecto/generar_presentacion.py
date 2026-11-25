# -*- coding: utf-8 -*-
"""Genera presentacion_workshop.pptx a partir de la plantilla oficial del Workshop.
Ejecutar desde la raiz del repositorio:  python docs/formulario_proyecto/generar_presentacion.py
Requiere python-pptx y Pillow."""
import copy, tempfile
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

RAIZ = Path(__file__).resolve().parents[2]
FP = RAIZ / "docs" / "formulario_proyecto"
PLANTILLA = FP / "plantilla_workshop_ing360.pptx"
SALIDA = FP / "presentacion_workshop.pptx"
CAP = RAIZ / "docs" / "evidencias" / "capturas_2026-11-24"
TMP = Path(tempfile.mkdtemp(prefix="ws_caps_"))
URL = "https://gastos-energeticos.onrender.com"


def recortar(nombre, alto_px=None):
    im = Image.open(CAP / nombre).convert("RGB")
    if alto_px:
        im = im.crop((0, 0, im.width, min(alto_px, im.height)))
    out = TMP / nombre
    im.save(out)
    return out, im.width / im.height


def sp(slide, shape_id):
    return next(s for s in slide.shapes if s.shape_id == shape_id)


def set_para(p, textos, size=None):
    runs = p.runs
    while len(runs) < len(textos):
        nuevo = copy.deepcopy(runs[-1]._r)
        runs[-1]._r.addnext(nuevo)
        runs = p.runs
    for r in runs[len(textos):]:
        r._r.getparent().remove(r._r)
    for r, t in zip(p.runs, textos):
        r.text = t
        if size:
            r.font.size = Pt(size)


def set_shape(shape, paras, size=None):
    """paras: lista de listas de textos (una lista por parrafo)."""
    tf = shape.text_frame
    while len(tf.paragraphs) < len(paras):
        tf._txBody.append(copy.deepcopy(tf.paragraphs[-1]._p))
    for p in tf.paragraphs[len(paras):]:
        p._p.getparent().remove(p._p)
    for p, t in zip(tf.paragraphs, paras):
        set_para(p, t if isinstance(t, list) else [t], size)


def notas(slide, texto):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:  # el maestro de notas de la plantilla esta vacio: copiar la estructura de la portada
        ref = prs.slides[0].notes_slide
        for e in ref.shapes:
            ns.shapes._spTree.append(copy.deepcopy(e._element))
    ns.notes_text_frame.text = texto


def foto(slide, ruta, ratio, x, y, w, radio=3500):
    h = w / ratio
    pic = slide.shapes.add_picture(str(ruta), Inches(x), Inches(y), Inches(w), Inches(h))
    spPr = pic._element.spPr
    geom = spPr.find(qn("a:prstGeom"))
    geom.set("prst", "roundRect")
    av = geom.find(qn("a:avLst"))
    if av is None:
        av = etree.SubElement(geom, qn("a:avLst"))
    gd = etree.SubElement(av, qn("a:gd"))
    gd.set("name", "adj")
    gd.set("fmla", "val %d" % radio)
    pic.line.color.rgb = RGBColor(0x2E, 0x9F, 0xE0)
    pic.line.width = Pt(1.5)
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    sh = etree.SubElement(eff, qn("a:outerShdw"), blurRad="127000", dist="38100",
                          dir="5400000", algn="t", rotWithShape="0")
    c = etree.SubElement(sh, qn("a:srgbClr"), val="000000")
    etree.SubElement(c, qn("a:alpha"), val="35000")
    return pic


def leyenda(slide, texto, x, y, w, color):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.3))
    tb.text_frame.word_wrap = True
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = texto
    r.font.size = Pt(10)
    r.font.color.rgb = color
    return tb


def quitar(shape):
    shape._element.getparent().remove(shape._element)


prs = Presentation(str(PLANTILLA))
S = list(prs.slides)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
CLARO = RGBColor(0xC9, 0xDD, 0xEE)
CIAN = RGBColor(0x2E, 0x9F, 0xE0)
SUAVE = RGBColor(0x4A, 0x5B, 0x6C)

# ---------- 1. Portada
s = S[0]
set_shape(sp(s, 3), [["SISTEMA DE GESTIÓN Y ANÁLISIS DE GASTOS ENERGÉTICOS PARA PEQUEÑOS COMERCIOS"]], size=34)
set_shape(sp(s, 4), [["ODS vinculado: ODS 7 · Energía asequible y no contaminante (principal) · ODS 9 complementario"]], size=15)
sp(s, 5).width = Inches(10.0)
sp(s, 4).width = Inches(11.8)
set_shape(sp(s, 5), [
    ["Asignatura: ", "Base de Datos II · ", "Carrera: ", "Ingeniería en Informática"],
    ["Integrantes: ", "Gabriel López, William Ortola, Víctor Rodas, Facundo Mármol, Isaías Rojas"],
    ["Docente responsable: ", "Erwin Roger Gualambo Poclín"],
    ["27 de noviembre"],
])
notas(s, "Presentar al equipo y el nombre del proyecto en 20 segundos. Mencionar los roles solo si se pregunta. "
         "Aclarar desde el inicio que todos los datos que se muestran son de demostración (ficticios).")

# ---------- 2. Problema
s = S[1]
set_shape(sp(s, 4), [
    ["Organizar la factura de luz no siempre es simple para un pequeño comercio."],
    ["¿Qué problema? ", "Dificultad para organizar facturas y lecturas, comparar meses y detectar aumentos a tiempo."],
    ["¿Dónde ocurre? ", "En pequeños comercios de Paraguay."],
    ["¿A quién afecta? ", "A propietarios y administradores; también a empleados que apoyan la gestión."],
    ["¿Por qué importa? ", "Sin información ordenada, las decisiones se toman sin comparación."],
], size=14)
ph = sp(s, 5)
x, y, w, h = [Emu(v) for v in (ph.left, ph.top, ph.width, ph.height)]
quitar(ph)
card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
card.adjustments[0] = 0.06
card.fill.solid()
card.fill.fore_color.rgb = RGBColor(0x00, 0x35, 0x56)
card.line.fill.background()
card.shadow.inherit = False
tf = card.text_frame
tf.word_wrap = True
tf.vertical_anchor = MSO_ANCHOR.TOP
tf.margin_left = tf.margin_right = Inches(0.35)
tf.margin_top = Inches(0.3)


def parrafo(first, txt, size, color, bold=False, espacio=8, antes=0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = 1
    p.space_after = Pt(espacio)
    p.space_before = Pt(antes)
    r = p.add_run()
    r.text = txt
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


parrafo(True, "CAUSAS IDENTIFICADAS", 13, CIAN, True, 6)
for t in ["Registro manual disperso", "Planillas no estandarizadas",
          "Sin comparaciones periódicas", "Sin alertas ni reportes consolidados"]:
    parrafo(False, "•  " + t, 16, BLANCO, False, 4)
parrafo(False, "ESTADO DE LA EVIDENCIA", 13, CIAN, True, 6, antes=16)
parrafo(False, "Hipótesis no validada.", 16, BLANCO, True, 3)
parrafo(False, "Consulta a comercios: no realizada (0 comercios). Motivo: tiempo insuficiente dentro de las 6 semanas del proyecto.", 14, CLARO, False, 0)
notas(s, "Decir con claridad que el problema es una hipótesis no validada. El instrumento de consulta está preparado, pero la consulta a 5 a 10 comercios no se realizó (0 comercios consultados): el tiempo dentro de las 6 semanas no alcanzó para contactar comercios, aplicar el instrumento y consolidar resultados. La demostración usa datos de demostración ficticios.")

# ---------- 3. Población
s = S[2]
set_shape(sp(s, 4), [["Grupo de interés: empresas (pequeños comercios)"]])
set_shape(sp(s, 7), [["Propietarios y administradores de pequeños comercios."]], size=14)
set_shape(sp(s, 10), [["Empleados y responsables que apoyan la gestión administrativa."]], size=14)
set_shape(sp(s, 11), [["s/d"]])
set_shape(sp(s, 12), [["Cantidad estimada"]])
set_shape(sp(s, 13), [["Sin cifra confirmada: 0 comercios consultados. No hubo relevamiento ni prueba piloto."]], size=13)
notas(s, "No hay cifra confirmada de beneficiarios. No se realizó relevamiento ni prueba piloto con comercios, por lo que no se determinó una cantidad real. La referencia de 5 a 10 comercios fue solo la meta de una primera validación, que no se alcanzó.")

# ---------- 4. Solución 1/2
s = S[3]
set_shape(sp(s, 4), [
    ["Una aplicación web con base de datos relacional para ordenar, comparar y alertar sobre el gasto eléctrico."],
    ["¿Qué proponemos? ", "Registrar comercios, sucursales, medidores, lecturas, facturas y presupuestos."],
    ["¿Cómo funciona? ", "El consumo se calcula entre lecturas consecutivas; totales por mes; alertas por presupuesto o aumento sobre el umbral (20 % por defecto)."],
    ["¿Qué necesidad resuelve? ", "Orden, comparación y aviso a tiempo del gasto eléctrico."],
    ["Entregable: ", "Aplicación / Software."],
    ["Tipo de solución: ", "Web, con SQL Server 2022, Python + Flask y Chart.js."],
], size=13)
ph = sp(s, 5)
x, y, w, h = ph.left / 914400, ph.top / 914400, ph.width / 914400, ph.height / 914400
quitar(ph)
ruta, ratio = recortar("03_tablero.png", 1270)
ph_ = w / ratio
py = y + (h - ph_) / 2 - 0.1
foto(s, ruta, ratio, x, py, w)
leyenda(s, "Tablero de la aplicación (datos de demostración ficticios)", x, py + ph_ + 0.08, w, SUAVE)
notas(s, "El consumo no se guarda, se calcula como diferencia entre lecturas consecutivas. Las reglas críticas (lectura decreciente, reinicio de medidor, alertas sin duplicar) están en la base de datos. La aplicación está construida y probada con datos ficticios y no se validó con comercios.")

# ---------- 5. Solución 2/2
s = S[4]
set_shape(sp(s, 4), [["Lo que distingue a la propuesta (a validar) y el cambio que busca facilitar."]])
set_shape(sp(s, 7), [["Enfoque en pequeños comercios, con comparación entre sucursales y presupuestos. A validar con usuarios y con una revisión de soluciones existentes."]], size=12)
set_shape(sp(s, 10), [["ODS principal: ", "ODS 7 · Energía asequible y no contaminante"],
                      ["ODS complementario: ", "ODS 9 · Industria, innovación e infraestructura"]], size=11)
set_shape(sp(s, 13), [["Facilitar el registro, mejorar la comparación y ayudar a detectar aumentos de gasto. No se promete reducir consumo ni facturas."]], size=12)
notas(s, "No decir que es la primera herramienta de su tipo. El ahorro depende de las decisiones de cada comercio. La validación con comercios no se realizó (tiempo insuficiente) y queda como etapa posterior.")

# ---------- 6. Demostración
s = S[5]
set_shape(sp(s, 4), [
    ["Recorrido de 3 a 5 minutos con datos de demostración ficticios."],
    ["¿Qué vamos a mostrar? ", "La aplicación web funcionando, con capturas de respaldo."],
    ["Paso a paso: ", "1) Tablero de gasto y consumo; 2) registrar una factura; 3) calcular alertas; 4) comparar sucursales; 5) exportar CSV o imprimir."],
    ["Resultado: ", "Alertas de presupuesto y umbral sin duplicar, y variación por sucursal (+18,17 % y +24,97 % en agosto de 2026)."],
    ["Para ver más: ", URL],
], size=13)
quitar(sp(s, 5))
r1, q1 = recortar("09_alertas.png")
r2, q2 = recortar("10_comparar.png")
r3, q3 = recortar("16_movil_tablero.png", 1400)
foto(s, r1, q1, 7.4, 1.5, 3.0)
leyenda(s, "Alertas", 7.4, 1.5 + 3.0 / q1 + 0.03, 3.0, SUAVE)
y2 = 1.5 + 3.0 / q1 + 0.4
foto(s, r2, q2, 7.4, y2, 3.0)
leyenda(s, "Comparar sucursales", 7.4, y2 + 3.0 / q2 + 0.03, 3.0, SUAVE)
foto(s, r3, q3, 10.65, 1.5, 2.0)
leyenda(s, "Vista en celular", 10.65, 1.5 + 2.0 / q3 + 0.03, 2.0, SUAVE)
notas(s, "Datos de demostración, no de comercios reales. Paso 1: Tablero con gasto por mes (barras) y consumo (líneas) de Casa Central. Paso 2: en Facturas, registrar DEMO-9001, período 2026-11, 1.500.000 Gs., 1.100 kWh. Paso 3: en Alertas, calcular el período 2026-11: aparecen PRESUPUESTO y UMBRAL. Paso 4: en Comparar, sucursales del Comercio Demo A en 2026-08. Paso 5: en Reportes, descargar CSV o imprimir. Si la versión publicada no responde (el primer acceso puede tardar), usar la aplicación local. Las capturas son el respaldo.")

# ---------- Extra: copia del diseño de la diapositiva 5
extra = prs.slides.add_slide(S[4].slide_layout)
for e in list(extra.shapes):
    quitar(e)
for e in S[4].shapes:
    extra.shapes._spTree.append(copy.deepcopy(e._element))
set_shape(sp(extra, 2), [["05 · BASE DE DATOS, SEGURIDAD Y PRUEBAS"]])
set_shape(sp(extra, 3), [["LO QUE HAY DETRÁS"]])
set_shape(sp(extra, 4), [["Objetos de base de datos, acceso por roles y resultados técnicos verificados."]])
set_shape(sp(extra, 6), [["Base de datos"]])
set_shape(sp(extra, 7), [["SQL Server 2022: procedimientos, funciones escalares y de tabla, vistas, esquemas, trigger, cursor, transacciones y backup."]], size=12)
set_shape(sp(extra, 9), [["Seguridad"]])
set_shape(sp(extra, 10), [["Acceso: ", "inicio de sesión con captcha y usuarios por comercio (administrador y dueño)."], ["Publicación: ", "Render + Azure SQL."]], size=11)
set_shape(sp(extra, 12), [["Verificación"]])
set_shape(sp(extra, 13), [["14 de 14 casos obligatorios aprobados (17 documentados); 121 pruebas automatizadas; 82 comprobaciones de la base."]], size=12)
notas(extra, "Los cálculos y las reglas críticas viven en la base de datos. Resultados técnicos verificados con datos de demostración; no sustituyen la validación con comercios, que no se realizó.")
lst = prs.slides._sldIdLst
nuevo = list(lst)[-1]
lst.remove(nuevo)
lst.insert(6, nuevo)  # antes de Gracias

# ---------- Gracias
g = S[6]
set_shape(sp(g, 4), [["Gabriel López · William Ortola · Víctor Rodas · Facundo Mármol · Isaías Rojas"],
                     ["Aplicación: " + URL]], size=15)
notas(g, "Cierre. Verificado: base de datos, aplicación y pruebas con datos de demostración. No realizado: consulta a comercios (tiempo insuficiente) y revisión de soluciones existentes. Etapa posterior posible: aplicar el instrumento de consulta ya preparado.")

prs.save(str(SALIDA))
print("OK", SALIDA)
