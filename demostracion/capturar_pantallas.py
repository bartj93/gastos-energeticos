"""Captura las pantallas de la aplicación local para la guía de los scripts de demostración.

Requisitos: la base en el estado inicial (db/06_seed_demo.sql) y la aplicación local
en http://localhost:5000. Ejecuta los scripts 03 a 06 con sqlcmd entre la captura del
estado inicial y la de los estados posteriores. Uso (desde la raíz del repositorio):
    python db/demostracion/capturar_pantallas.py
"""
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
CAP = Path(__file__).resolve().parent / "capturas"
CAP.mkdir(exist_ok=True)
URL = "http://localhost:5000/#/"


def sqlcmd(archivo):
    r = subprocess.run(["sqlcmd", "-S", "localhost", "-E", "-b", "-f", "65001", "-i", archivo],
                       cwd=RAIZ, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"Falló {archivo}: {r.stdout.decode('utf-8', 'replace')}")


def elegir(page, etiqueta, texto):
    """Elige en el desplegable de la etiqueta la opción cuyo texto contiene `texto`."""
    sel = page.get_by_label(etiqueta, exact=True)
    valor = sel.evaluate("(s, t) => [...s.options].find(o => o.text.includes(t)).value", texto)
    sel.select_option(valor)


def ir(page, ruta):
    page.goto(URL + ruta)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)


def foto(page, nombre):
    page.wait_for_timeout(3000)
    page.screenshot(path=str(CAP / nombre), full_page=True)
    print("captura", nombre)


with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome")
    ctx = nav.new_context(viewport={"width": 1366, "height": 820}, device_scale_factor=1.5,
                          reduced_motion="reduce", locale="es-PY")
    page = ctx.new_page()

    if "--sin-cadena" not in sys.argv:
        # Estado inicial (base recién restaurada).
        ir(page, "alertas")
        foto(page, "alertas_inicial.png")
        ir(page, "inicio")
        foto(page, "inicio_inicial.png")

        # Cadena 03 -> 04 -> 05 -> 06.
        for f in ["03_procedimientos_lecturas", "04_transacciones", "05_trigger_auditoria", "06_alertas_cursor"]:
            sqlcmd(f"db/demostracion/{f}.sql")

    ir(page, "inicio")
    foto(page, "inicio.png")

    ir(page, "tablero")
    elegir(page, "Comercio", "Demo A")
    page.wait_for_timeout(800)
    elegir(page, "Establecimiento", "Sucursal Norte")
    page.wait_for_timeout(2000)
    page.get_by_label("Desde (período)").fill("2026-05")
    page.get_by_label("Hasta (período)").fill("2026-11")
    page.get_by_role("button", name="Actualizar").click()
    page.wait_for_timeout(1000)
    foto(page, "tablero_sucursal_norte.png")

    ir(page, "facturas")
    page.get_by_label("Período (opcional)").fill("2026-11")
    page.wait_for_timeout(1500)
    foto(page, "facturas_noviembre.png")

    ir(page, "alertas")
    foto(page, "alertas.png")

    ir(page, "comparar")
    elegir(page, "Establecimiento", "Sucursal Norte")
    page.get_by_label("Período A (base)").fill("2026-10")
    page.get_by_label("Período B (comparado)").fill("2026-11")
    page.get_by_role("button", name="Comparar").first.click()
    page.wait_for_timeout(1000)
    foto(page, "comparar_periodos.png")

    nav.close()
