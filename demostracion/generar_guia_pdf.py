"""Genera db/demostracion/guia_scripts_demostracion.pdf (HTML + Playwright).

Uso (desde la raíz del repositorio):  python db/demostracion/generar_guia_pdf.py
Las capturas se obtienen antes con db/demostracion/capturar_pantallas.py.
El contenido está en guia_contenido.py (funciones construir()).
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from guia_contenido import construir

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "guia_scripts_demostracion.pdf"


def main():
    contenido = construir()
    tmp = AQUI / "_guia_tmp.html"
    tmp.write_text(contenido, encoding="utf-8")
    pie = ('<div style="font-size:8px;width:100%;padding:0 18mm;color:#667085;display:flex;justify-content:space-between;">'
           '<span>Guía de los scripts de demostración - Base de Datos II - UNIDA</span>'
           '<span>Página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>')
    cab = ('<div style="font-size:8px;width:100%;padding:0 18mm;color:#667085;">'
           'Sistema de gestión y análisis de gastos energéticos para pequeños comercios (datos ficticios)</div>')
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome")
        pg = nav.new_page()
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(1000)
        pg.pdf(path=str(SALIDA), format="A4", print_background=True, display_header_footer=True,
               header_template=cab, footer_template=pie,
               margin={"top": "20mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
        nav.close()
    tmp.unlink()
    print("PDF generado:", SALIDA)


if __name__ == "__main__":
    main()
