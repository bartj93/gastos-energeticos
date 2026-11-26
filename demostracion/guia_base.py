"""Utilidades de maquetación HTML para la guía de scripts de demostración."""
import base64
import html
from pathlib import Path

CAP = Path(__file__).resolve().parent / "capturas"


def esc(t):
    return html.escape(t, quote=False)


def code(t):
    return "<pre>" + esc(t.strip("\n")) + "</pre>"


def tabla(cab, filas, clase=""):
    h = f'<table class="{clase}"><thead><tr>' + "".join(f"<th>{c}</th>" for c in cab) + "</tr></thead><tbody>"
    for f in filas:
        h += "<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>"
    return h + "</tbody></table>"


def fig(nombre, pie, alto="150mm"):
    b = base64.b64encode((CAP / nombre).read_bytes()).decode()
    return (f'<figure><img src="data:image/png;base64,{b}" style="max-height:{alto}">'
            f'<figcaption>{pie}</figcaption></figure>')


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def ol(items):
    return "<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def seccion(num, titulo, proposito, pasos, objetos, sql, app, defensa):
    return f"""
<section class="script">
<h2>Script {num}: {titulo}</h2>
<h3>Propósito</h3><p>{proposito}</p>
<h3>Qué hace, paso a paso</h3>{ol(pasos)}
<h3>Objetos de base de datos que usa</h3><p>{objetos}</p>
<h3>Resultado esperado en SQL Server</h3>{sql}
<h3>Resultado esperado en la aplicación</h3>{app}
<h3>Qué decir en la defensa</h3><p class="defensa">{defensa}</p>
</section>"""


CSS = """
@page { size: A4; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1d2433; margin: 0; }
h1 { font-size: 20pt; color: #0b1f4d; border-bottom: 2px solid #1b4fd6; padding-bottom: 4px; margin: 0 0 10px; break-before: page; }
h2 { font-size: 15pt; color: #0b1f4d; border-bottom: 2px solid #1b4fd6; padding-bottom: 3px; margin: 0 0 8px; break-before: page; }
h3 { font-size: 11.5pt; color: #1b4fd6; margin: 12px 0 4px; break-after: avoid; }
h4 { font-size: 10.5pt; margin: 10px 0 3px; color: #0b1f4d; break-after: avoid; }
p { margin: 4px 0 6px; }
ul, ol { margin: 4px 0 8px 20px; padding: 0; }
li { margin-bottom: 3px; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9.2pt; background: #eef1f7; padding: 0 3px; border-radius: 3px; }
pre { font-family: Consolas, "Courier New", monospace; font-size: 8.4pt; line-height: 1.35; background: #f3f5fa; border: 1px solid #d5dbe8; border-left: 3px solid #1b4fd6; padding: 6px 8px; margin: 6px 0 10px; white-space: pre-wrap; word-break: break-word; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 9pt; }
tr { break-inside: avoid; }
th { background: #0b1f4d; color: #fff; text-align: left; padding: 4px 6px; border: 1px solid #0b1f4d; }
td { padding: 3px 6px; border: 1px solid #c9d1e0; vertical-align: top; }
tbody tr:nth-child(even) td { background: #f6f8fc; }
figure { margin: 8px 0 12px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; width: auto; border: 1px solid #c9d1e0; }
figcaption { font-size: 8.8pt; color: #475467; margin-top: 3px; }
.defensa { background: #eef4ff; border-left: 3px solid #1b4fd6; padding: 6px 10px; font-style: italic; }
.nota { background: #fff7e6; border-left: 3px solid #b45309; padding: 6px 10px; margin: 8px 0; break-inside: avoid; }
.portada { height: 250mm; display: flex; flex-direction: column; justify-content: center; padding: 0 10mm; }
.portada .franja { height: 8px; width: 90px; background: #1b4fd6; margin-bottom: 22px; }
.portada h1 { font-size: 30pt; border: 0; break-before: avoid; line-height: 1.15; margin-bottom: 18px; }
.portada .proy { font-size: 14pt; color: #344054; margin-bottom: 30px; }
.portada table { width: auto; font-size: 11pt; }
.portada td { border: 0; padding: 3px 18px 3px 0; background: none !important; }
.sinsalto { break-before: avoid; }
"""
