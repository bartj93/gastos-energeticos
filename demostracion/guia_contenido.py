"""Contenido de la guía: portada, tutorial, resumen, capturas y anexos."""
from guia_base import CSS, code, tabla, fig, ul, ol
import guia_scripts


def construir():
    P = []
    P.append("""
<div class="portada">
<div class="franja"></div>
<h1>Guía de los scripts de demostración de la base de datos</h1>
<div class="proy">Sistema de gestión y análisis de gastos energéticos para pequeños comercios</div>
<table>
<tr><td><b>Institución</b></td><td>UNIDA, Paraguay</td></tr>
<tr><td><b>Asignatura</b></td><td>Base de Datos II</td></tr>
<tr><td><b>Carrera</b></td><td>Ingeniería en Informática</td></tr>
<tr><td><b>Fecha</b></td><td>25/11/2026</td></tr>
<tr><td><b>Alcance</b></td><td>Scripts <code>db/demostracion/01</code> a <code>10</code></td></tr>
</table>
<p style="margin-top:30px;color:#475467">Todos los datos mostrados son ficticios (Comercio Demo A y Comercio Demo B). Los resultados indicados
en esta guía provienen de una ejecución real de los scripts sobre la base local <code>GastosEnergeticos</code>.</p>
</div>""")

    P.append("""<h1>Contenido</h1>
<ol>
<li>Tutorial paso a paso</li>
<li>Tabla resumen de los scripts</li>
<li>Los diez scripts: propósito, pasos, resultados y texto para la defensa</li>
<li>Capturas de la aplicación local</li>
<li>Anexo A: datos de noviembre de 2026</li>
<li>Anexo B: tarifas ANDE utilizadas</li>
</ol>""")

    # Tutorial
    P.append("<h1>1. Tutorial paso a paso</h1>")
    P.append("<h3>1.1 Requisitos</h3>" + ul([
        "SQL Server instalado en el equipo (instancia por defecto, accesible como <code>localhost</code>) con autenticación de Windows.",
        "La base <code>GastosEnergeticos</code> creada con los scripts <code>db/01</code> a <code>db/07</code> (la carpeta <code>db/demostracion/</code> no crea la base).",
        "SQL Server Management Studio (SSMS) o la herramienta de línea de comandos <code>sqlcmd</code>.",
        "La aplicación web local (Python y el entorno virtual de <code>app/backend/.venv</code>), solo para ver los cambios en pantalla.",
        "Un navegador web para abrir http://localhost:5000.",
    ]))
    P.append("""<div class="nota"><b>Uso exclusivo local.</b> Estos scripts modifican datos de la base local. No deben ejecutarse
contra la base publicada en internet. Los datos son ficticios.</div>""")

    P.append("<h3>1.2 Dejar la base en el estado inicial</h3><p>Antes de empezar (y antes de cada repetición), desde la raíz del repositorio:</p>")
    P.append(code("sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql"))
    P.append("""<p>Este script borra los datos de las tablas y recarga los datos ficticios (incluye el vaciado de la auditoría). Conteos verificados
en la ejecución de esta guía:</p>""")
    P.append(tabla(["Tabla", "Filas en el estado inicial", "Filas después de los scripts 03 a 06"], [
        ["Lectura", "28", "32 (+4)"], ["Factura", "19", "22 (+3)"], ["Presupuesto", "7", "8 (+1)"],
        ["Alerta", "4", "6 (+2)"], ["auditoria.FacturaCambio", "0", "2 (UPDATE y DELETE)"]]))

    P.append("<h3>1.3 Levantar la aplicación local</h3><p>Desde la raíz del repositorio (en Git Bash):</p>")
    P.append(code("app/backend/.venv/Scripts/python app/backend/app.py"))
    P.append("""<p>La aplicación queda disponible en <b>http://localhost:5000</b>. En local no pide inicio de sesión. Para comprobar la conexión con la base,
abrir <code>http://localhost:5000/api/salud</code>: debe responder <code>{"estado":"ok","bd":"ok"}</code>. La aplicación lee la misma
base que los scripts, por lo que los cambios se ven al recargar la pantalla (tecla F5).</p>""")

    P.append("<h3>1.4 Ejecutar un script en SSMS</h3>" + ol([
        "Conectarse a la instancia <code>localhost</code> con autenticación de Windows.",
        "Menú Archivo, Abrir, Archivo (Ctrl+O) y elegir el script, por ejemplo <code>db/demostracion/01_consultas_y_vistas.sql</code>.",
        "Verificar en la barra de herramientas que la base activa sea <code>GastosEnergeticos</code>. Los scripts 01 a 08 incluyen <code>USE GastosEnergeticos</code>; el 09 usa <code>master</code> a propósito.",
        "Presionar <b>F5</b> (Ejecutar).",
        "Leer la salida: la pestaña <b>Resultados</b> muestra las tablas de cada consulta y la pestaña <b>Mensajes</b> muestra los textos de <code>PRINT</code>, los números de error de los bloques TRY/CATCH y los avisos del servidor.",
    ]))
    P.append("<h3>1.5 Ejecutar un script con sqlcmd</h3><p>Desde la raíz del repositorio, con rutas relativas (con rutas absolutas del tipo <code>C:/...</code> en Git Bash puede aparecer un error engañoso sobre las opciones <code>-E</code> y <code>-U/-P</code>):</p>")
    P.append(code("sqlcmd -S localhost -E -b -f 65001 -i db/demostracion/01_consultas_y_vistas.sql"))
    P.append(ul([
        "<code>-E</code>: autenticación de Windows. <code>-b</code>: corta ante el primer error. <code>-f 65001</code>: lee el archivo como UTF-8 (conserva tildes y eñes).",
        "Funciona en <b>Git Bash</b> y en <b>PowerShell</b> (en PowerShell: <code>sqlcmd -S localhost -E -b -f 65001 -i db\\demostracion\\01_consultas_y_vistas.sql</code>).",
    ]))
    P.append("""<div class="nota"><b>Tildes en la consola.</b> La consola de Windows puede mostrar mal las tildes y las eñes en la salida de
<code>sqlcmd</code> (por ejemplo, «demostraci?n»). Es solo un problema de presentación de la consola; los datos y los scripts están correctos.
En SSMS no ocurre.</div>""")

    P.append("<h3>1.6 Orden recomendado para la defensa</h3>")
    P.append(tabla(["Orden", "Script", "Tiempo aproximado de exposición"], [
        ["1", "01_consultas_y_vistas", "2 a 3 min"], ["2", "02_funciones", "2 min"],
        ["3", "03_procedimientos_lecturas", "3 min"], ["4", "04_transacciones", "3 a 4 min"],
        ["5", "05_trigger_auditoria", "2 a 3 min"], ["6", "06_alertas_cursor", "3 min"],
        ["7", "07_comparaciones", "2 min"], ["8", "08_restricciones", "2 min"],
        ["9", "09_backup", "1 a 2 min"], ["10", "10_restaurar_datos_demo (al final)", "1 min"]]))
    P.append("<p>Duración total estimada: de <b>20 a 25 minutos</b> con las explicaciones. La ejecución de cada script toma menos de un segundo; el tiempo lo consume la explicación y la recarga de las pantallas de la aplicación.</p>")

    P.append("<h3>1.7 La cadena 03, 04, 05, 06</h3>")
    P.append("""<p>Los scripts 03 a 06 dependen unos de otros (lecturas, luego facturas, luego auditoría, luego alertas) y deben ejecutarse
<b>en ese orden</b>, una sola vez cada uno. Cada script comprueba al inicio si el anterior se ejecutó y si él mismo ya se ejecutó; si no se cumple,
se detiene con un mensaje claro y sin modificar datos. Los mensajes reales son:</p>""")
    P.append("<h4>Si se saltea un paso (base en estado inicial)</h4>")
    P.append(code("""Ejecutar 04 sin haber ejecutado 03:
Msg 50111, Level 16, State 1 ...
Falta el paso anterior: ejecute primero 03_procedimientos_lecturas.sql (lecturas del 2026-11-02).

Ejecutar 05 sin haber ejecutado 04:
Msg 50121, Level 16, State 1 ...
Falta el paso anterior: ejecute primero 04_transacciones.sql (3 facturas de 2026-11).

Ejecutar 06 sin haber ejecutado 05:
Msg 50131, Level 16, State 1 ...
Falta el paso anterior: ejecute primero 05_trigger_auditoria.sql."""))
    P.append("<h4>Si se repite un paso (después de la cadena completa)</h4>")
    P.append(code("""Repetir 03:  Msg 50102 ... Este script ya se ejecutó: existen lecturas de noviembre de 2026.
             Restaure los datos con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql
Repetir 04:  Msg 50112 ... Este script ya se ejecutó: existen facturas o presupuestos de 2026-11. Restaure ...
Repetir 05:  Msg 50122 ... Este script ya se ejecutó (existe la factura DEMO-B1-0013 o su auditoría). Restaure ...
Repetir 06:  Msg 50132 ... Este script ya se ejecutó: existen alertas de 2026-11. Restaure ..."""))
    P.append("<p>En todos los casos <code>sqlcmd</code> devuelve el código de salida 1 y no se altera ningún dato. Para repetir la demostración basta con restaurar el estado inicial (apartado 1.8).</p>")
    P.append("<p>Los scripts 01, 02, 07, 08 y 09 son independientes y pueden ejecutarse en cualquier momento (el 07 solo muestra noviembre después de los pasos 03 a 06; si no, imprime el aviso <i>no hay facturas de 2026-11</i> y la comparación con noviembre da gasto 0).</p>")

    P.append("<h3>1.8 Restaurar al final</h3>" + ul([
        "<b>sqlcmd</b> (desde la raíz del repositorio): <code>sqlcmd -S localhost -E -b -f 65001 -i db/demostracion/10_restaurar_datos_demo.sql</code>. Equivale a <code>-i db/06_seed_demo.sql</code>. El script 10 usa el comando <code>:r</code> de sqlcmd y por eso solo funciona con sqlcmd y desde la raíz del repositorio.",
        "<b>SSMS</b>: no usar el script 10. Abrir y ejecutar directamente <code>db/06_seed_demo.sql</code> (F5).",
        "Comprobación opcional: <code>sqlcmd -S localhost -E -b -f 65001 -i scripts/verificar_bd.sql</code> debe terminar con 0 fallas.",
    ]))
    P.append("""<p>El mensaje final de la restauración es <i>06_seed_demo.sql: datos FICTICIOS de demostración cargados.</i> Durante la carga aparece una advertencia
sobre un valor nulo eliminado por una función de agregado; es inofensiva.</p>""")

    P.append("<h3>1.9 Los archivos .bak del script 09</h3>")
    P.append("""<p>El script 09 crea un respaldo <code>GastosEnergeticos_demo_AAAAMMDD_HHMMSS.bak</code> en la carpeta de respaldos por defecto de la instancia
de SQL Server (en una instalación estándar de SQL Server 2022: <code>C:\\Program Files\\Microsoft SQL Server\\MSSQL16.MSSQLSERVER\\MSSQL\\Backup\\</code>),
<b>fuera del repositorio</b>. Cada ejecución genera un archivo nuevo (el nombre incluye fecha y hora). Pesa alrededor de 9 MB
(1.162 páginas de 8 KB) y puede borrarse sin consecuencias cuando ya no se necesite. No debe agregarse a git. Es un respaldo
<code>COPY_ONLY</code>, que no altera la cadena normal de respaldos de la instancia. La restauración no se hace en vivo.</p>""")

    # Resumen
    P.append("<h1>2. Tabla resumen de los scripts</h1>")
    P.append(tabla(["Script", "Objeto de la cátedra que muestra", "Modifica datos", "Pantalla a recargar"], [
        ["<code>01_consultas_y_vistas</code>", "Estructuras de control (WHILE, IF, CASE), vistas, JOIN y agregación", "No", "(ninguna)"],
        ["<code>02_funciones</code>", "Funciones escalares (<code>fn_periodo_anterior</code>, <code>fn_presupuesto_vigente</code>) y de tabla (<code>fn_resumen_mensual</code>), CROSS APPLY", "No", "(ninguna)"],
        ["<code>03_procedimientos_lecturas</code>", "Procedimiento almacenado <code>sp_registrar_lectura</code>; manejo de errores con TRY/CATCH", "Sí (4 lecturas)", "Lecturas, Tablero"],
        ["<code>04_transacciones</code>", "Transacciones: COMMIT y ROLLBACK (con XACT_ABORT y TRY/CATCH); restricciones UNIQUE y CHECK", "Sí (3 facturas y 1 presupuesto)", "Facturas, Tablero, Inicio"],
        ["<code>05_trigger_auditoria</code>", "Trigger <code>tr_Factura_auditoria</code> y esquema <code>auditoria</code>", "Efecto neto: ninguno (se agrega y se quita una factura; quedan 2 registros de auditoría)", "Facturas"],
        ["<code>06_alertas_cursor</code>", "Cursor (<code>sp_calcular_alertas_todos</code> y cursor propio), procedimiento idempotente", "Sí (2 alertas)", "Alertas, Inicio"],
        ["<code>07_comparaciones</code>", "Procedimientos de comparación y de reporte consolidado", "No", "Comparar, Reportes"],
        ["<code>08_restricciones</code>", "Restricciones UNIQUE, CHECK y de clave foránea (rechazo de datos inválidos)", "No (todo se revierte)", "(ninguna)"],
        ["<code>09_backup</code>", "Copia de seguridad (BACKUP COPY_ONLY) y verificación (RESTORE VERIFYONLY)", "No (crea un archivo .bak)", "(ninguna)"],
        ["<code>10_restaurar_datos_demo</code>", "Restauración al estado inicial (recarga <code>db/06_seed_demo.sql</code>)", "Sí (restaura)", "Todas"],
    ]))
    P.append("<p>Los esquemas <code>dbo</code> (todos los objetos de los scripts 01 a 07) y <code>auditoria</code> (script 05) quedan cubiertos.</p>")

    P.append("<h1>3. Los diez scripts</h1><p>Cada sección indica lo que hace el script, el resultado real observado al ejecutarlo en SQL Server y su efecto en la aplicación local. Las tablas reproducen las filas obtenidas con <code>sqlcmd</code>.</p>")
    P.extend(guia_scripts.secciones())

    # Capturas
    P.append("<h1>4. Capturas de la aplicación local</h1>")
    P.append("<p>Capturas tomadas con la aplicación local (http://localhost:5000) conectada a la base <code>GastosEnergeticos</code>, primero en el estado inicial y luego después de ejecutar los scripts 03 a 06. Datos ficticios.</p>")
    P.append("<h3>4.1 Estado inicial (antes de los scripts 03 a 06)</h3>")
    P.append(fig("alertas_inicial.png", "Figura 1. Alertas en el estado inicial: 4 alertas, la más reciente de octubre de 2026.", "125mm"))
    P.append(fig("inicio_inicial.png", "Figura 2. Inicio en el estado inicial: el último período con facturas es octubre de 2026.", "150mm"))
    P.append("<h3>4.2 Estado posterior al script 06</h3>")
    P.append(fig("inicio.png", "Figura 3. Inicio después del script 06: gasto facturado de Nov 2026 por Gs. 2.665.321 y 2 alertas de noviembre.", "200mm"))
    P.append(fig("tablero_sucursal_norte.png", "Figura 4. Tablero de Demo A - Sucursal Norte, de mayo a noviembre de 2026: noviembre Gs. 958.122 (+26,07 % sobre octubre), presupuesto Gs. 1.000.000.", "215mm"))
    P.append(fig("facturas_noviembre.png", "Figura 5. Facturas filtradas por el período 2026-11: 3 facturas, total Gs. 2.665.321.", "170mm"))
    P.append(fig("alertas.png", "Figura 6. Alertas después del script 06: 6 alertas; las dos nuevas son de Nov 2026.", "150mm"))
    P.append(fig("comparar_periodos.png", "Figura 7. Comparar entre períodos, Sucursal Norte, 2026-10 contra 2026-11: gasto +Gs. 198.157 (+26,07 %) y consumo +455 kWh.", "130mm"))

    # Anexos
    P.append("<h1>Anexo A: datos de noviembre de 2026 (ficticios)</h1>")
    P.append(tabla(["Establecimiento", "kWh", "Tarifa (Gs/kWh)", "Cuenta", "Importe (PYG)", "Presupuesto", "Resultado"], [
        ["Casa Central", "2.740", "435,51", "2.740 x 435,51 = 1.193.297,40", "1.193.297", "1.200.000", "Sin alerta (aumento de 1,14 % sobre octubre)"],
        ["Sucursal Norte", "2.200", "435,51", "2.200 x 435,51 = 958.122,00", "958.122", "1.000.000", "Alerta UMBRAL (+26,07 % sobre 759.965 de octubre)"],
        ["Local Único", "1.180", "435,51", "1.180 x 435,51 = 513.901,80", "513.902", "500.000", "Alerta PRESUPUESTO (supera en 13.902)"]]))
    P.append("<p>Los kWh son el consumo de las lecturas del 2026-11-02 (script 03). Casa Central suma dos medidores: 2.400 + 340 kWh. El importe es kWh por la tarifa del rango, redondeado al guaraní, sin cargos fijos ni impuestos. Son valores de demostración ficticios que sirven para probar las reglas de alerta; no representan resultados reales de ningún comercio.</p>")
    P.append("<h2 style='break-before:avoid;margin-top:26px'>Anexo B: tarifas ANDE utilizadas</h2>")
    P.append("<p>Tarifa residencial de la ANDE tomada como referencia para los datos de demostración. Todo el consumo se cobra a la tarifa de su rango (no por tramos).</p>")
    P.append(tabla(["Rango de consumo mensual (kWh)", "Tarifa (Gs/kWh)"], [
        ["0 a 50", "311,55"], ["51 a 150", "349,89"], ["151 a 300", "365,45"], ["301 a 500", "403,82"],
        ["501 a 1.000", "420,27"], ["Más de 1.000", "435,51"]]))
    P.append("<p>Los tres establecimientos superan los 1.000 kWh en noviembre, por lo que se aplica 435,51 Gs/kWh.</p>")

    return "<!doctype html><html lang='es'><head><meta charset='utf-8'><style>" + CSS + "</style></head><body>" + "".join(P) + "</body></html>"
