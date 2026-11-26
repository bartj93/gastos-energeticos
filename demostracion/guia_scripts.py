"""Secciones de los scripts 01 a 10 de la guía (resultados tomados de una ejecución real)."""
from guia_base import code, tabla, seccion


def secciones():
    S = []

    S.append(seccion("01", "consultas y vistas",
        "Mostrar, solo con lectura, cómo la base calcula el consumo y el gasto mediante vistas y consultas con JOIN y agregación, y cómo se usan estructuras de control (WHILE, IF, CASE).",
        ["Consulta <code>vw_consumo_lectura</code> desde julio de 2026: el consumo es la diferencia entre lecturas consecutivas del mismo medidor; en el reinicio de DEMO-A-002 (2026-08-02) el consumo es el valor de la lectura.",
         "Consulta <code>vw_consumo_mensual</code> desde 2026-08 (consumo por medidor y mes).",
         "Consulta <code>vw_gasto_mensual</code> desde 2026-07 (suma de facturas por establecimiento y período; Local Único tiene dos facturas en 2026-07).",
         "Consulta <code>vw_costo_estimado_mensual</code> desde 2026-08 (consumo por el precio por kWh de la última factura que informa kWh; valor orientativo).",
         "JOIN Comercio, Establecimiento y Factura desde 2026-09.",
         "Agregación por comercio (GROUP BY) de mayo a octubre: cantidad de facturas, gasto total y promedio mensual.",
         "Bloque WHILE que recorre 2026-08 a 2026-10; un IF calcula la variación respecto del mes anterior y un CASE la clasifica. Solo imprime."],
        "Vistas <code>vw_consumo_lectura</code>, <code>vw_consumo_mensual</code>, <code>vw_gasto_mensual</code>, <code>vw_costo_estimado_mensual</code>; función <code>fn_periodo_anterior</code>; tablas Medidor, Establecimiento, Comercio, Factura.",
        "<p>No cambia ninguna fila. Resultados clave:</p>" +
        tabla(["Medidor", "Fecha", "Valor kWh", "Anterior", "Reinicio", "Consumo kWh"], [
            ["DEMO-A-001", "2026-10-02", "23.828", "21.459", "0", "2.369"],
            ["DEMO-A-002", "2026-08-02", "120", "5.950", "1", "120 (reinicio)"],
            ["DEMO-N-001", "2026-10-02", "11.645", "9.900", "0", "1.745"],
            ["DEMO-B-001", "2026-10-02", "6.931", "5.806", "0", "1.125"]]) +
        "<p>La consulta 1 devuelve 16 filas (4 medidores por 4 meses, de julio a octubre). La vista de gasto mensual devuelve 12 filas; por ejemplo, Local Único 2026-07: 2 facturas, 966 kWh, gasto 398.644. La consulta de agregación devuelve:</p>" +
        tabla(["Comercio", "Facturas", "Gasto total (PYG)", "Promedio mensual (PYG)"], [
            ["Comercio Demo A", "12", "10.980.515", "1.830.086"], ["Comercio Demo B", "7", "2.618.320", "436.387"]]) +
        "<p>La salida del bloque WHILE (pestaña Mensajes) es:</p>" +
        code("""Período 2026-08: gasto total 2,539,894 PYG, variación respecto del mes anterior: 18.75 % (aumento notable)
Período 2026-09: gasto total 2,410,112 PYG, variación respecto del mes anterior: -5.11 % (variación moderada)
Período 2026-10: gasto total 2,429,711 PYG, variación respecto del mes anterior: 0.81 % (variación moderada)"""),
        "<p>Sin cambios. Los mismos datos se ven en <b>Inicio</b> y en <b>Tablero</b> (por ejemplo, el gasto de octubre de 2026 sumado de los tres establecimientos, Gs. 2.429.711). No requiere recarga.</p>",
        "El consumo no se guarda: lo calcula la vista como diferencia entre lecturas consecutivas, y en un reinicio de medidor usa el valor de la lectura. Las vistas, los JOIN y la agregación entregan los totales que luego muestra la aplicación, y el WHILE, el IF y el CASE muestran las estructuras de control."))

    S.append(seccion("02", "funciones escalares y de tabla",
        "Mostrar las funciones definidas en la base y cómo se consumen desde una consulta, incluida una función de tabla usada con CROSS APPLY.",
        ["<code>fn_periodo_anterior</code> con cuatro entradas: 2026-11, 2026-01 (cruza de año), 2026-13 y «abc» (formato inválido).",
         "<code>fn_presupuesto_vigente</code> para los 3 establecimientos en 2026-08, 2026-09 y 2026-10.",
         "<code>fn_resumen_mensual</code> con tres juegos de parámetros: Casa Central de mayo a octubre; Local Único de julio a septiembre; Sucursal Norte sin límite inferior hasta agosto.",
         "CROSS APPLY de la función de tabla sobre cada establecimiento activo, filtrando los meses en que el gasto superó el presupuesto vigente."],
        "Funciones escalares <code>dbo.fn_periodo_anterior</code> y <code>dbo.fn_presupuesto_vigente</code>; función con valor de tabla <code>dbo.fn_resumen_mensual</code>.",
        "<p>No cambia ninguna fila.</p>" +
        tabla(["Entrada", "fn_periodo_anterior"], [["2026-11", "2026-10"], ["2026-01", "2025-12"], ["2026-13", "(sin valor: formato inválido)"], ["abc", "(sin valor: formato inválido)"]]) +
        tabla(["Establecimiento", "2026-08", "2026-09", "2026-10"], [
            ["Casa Central (1)", "1.200.000", "1.200.000", "1.200.000"],
            ["Sucursal Norte (2)", "850.000", "850.000", "700.000"],
            ["Local Único (3)", "500.000", "450.000", "500.000"]]) +
        "<p>La función de tabla devuelve 6 filas para Casa Central (mayo a octubre; solo agosto supera el presupuesto: 1.299.997 contra 1.200.000), 3 filas para Local Único (septiembre supera: 469.915 contra 450.000) y 4 filas para Sucursal Norte (mayo a agosto). El CROSS APPLY devuelve exactamente 3 filas:</p>" +
        tabla(["Establecimiento", "Período", "Gasto", "Presupuesto vigente", "Supera"], [
            ["Demo A - Casa Central", "2026-08", "1.299.997", "1.200.000", "1"],
            ["Demo A - Sucursal Norte", "2026-10", "759.965", "700.000", "1"],
            ["Demo B - Local Único", "2026-09", "469.915", "450.000", "1"]]),
        "<p>Sin cambios en pantalla. Los meses que superan el presupuesto coinciden con las alertas de presupuesto del estado inicial en la pantalla <b>Alertas</b> (agosto de Casa Central, septiembre de Local Único y octubre de Sucursal Norte).</p>",
        "Las funciones encapsulan reglas del negocio: el período anterior y el presupuesto vigente, que es la fila del período si existe y, si no, el valor por defecto del establecimiento. La función de tabla se usa como si fuera una tabla, con distintos parámetros y con CROSS APPLY."))

    S.append(seccion("03", "procedimiento almacenado de lecturas",
        "Registrar las lecturas de noviembre con <code>sp_registrar_lectura</code> y mostrar cómo el procedimiento rechaza una lectura duplicada y una decreciente. Es el paso 1 de 4 de la cadena 03, 04, 05, 06.",
        ["Comprobaciones previas: que existan las 4 lecturas del 2026-10-02 y que no existan lecturas de noviembre (si no, se detiene con los errores 50101 o 50102).",
         "Registra con <code>sp_registrar_lectura</code> las lecturas del 2026-11-02 de los 4 medidores (26.228; 1.130; 13.845 y 8.111 kWh).",
         "Muestra el consumo de noviembre calculado por la vista.",
         "Intenta registrar una lectura duplicada (mismo medidor y fecha) dentro de TRY/CATCH e imprime número y mensaje del error.",
         "Intenta registrar una lectura decreciente (7.000 contra 8.111 sin marcar reinicio) y muestra el error.",
         "Comprueba que los intentos rechazados no dejaron lecturas (cuenta 4) y muestra el consumo de noviembre por establecimiento."],
        "Procedimiento <code>dbo.sp_registrar_lectura</code>; vistas <code>vw_consumo_lectura</code> y <code>vw_consumo_mensual</code>; tabla Lectura; variable de tabla.",
        "<p>Modifica 4 filas de Lectura (28 pasan a 32). Salida en Mensajes:</p>" +
        code("""Lecturas registradas: 4
--- 2. Error: lectura duplicada (mismo medidor y misma fecha) ---
ERROR_NUMBER:  50002
ERROR_MESSAGE: Ya existe una lectura registrada para ese medidor en esa fecha.
--- 3. Error: lectura decreciente (menor a la anterior, sin marcar reinicio) ---
ERROR_NUMBER:  50003
ERROR_MESSAGE: El valor es menor que la lectura anterior del medidor. Si el medidor fue reiniciado o reemplazado,
               marque la lectura como reinicio.""") +
        tabla(["Medidor", "Fecha", "Anterior", "Valor nuevo", "Consumo kWh"], [
            ["DEMO-A-001", "2026-11-02", "23.828", "26.228", "2.400"], ["DEMO-A-002", "2026-11-02", "790", "1.130", "340"],
            ["DEMO-B-001", "2026-11-02", "6.931", "8.111", "1.180"], ["DEMO-N-001", "2026-11-02", "11.645", "13.845", "2.200"]]) +
        "<p>Conteo final: <code>lecturas_de_noviembre_guardadas = 4</code>. Consumo de noviembre por establecimiento: Casa Central 2.740 kWh (2.400 + 340), Sucursal Norte 2.200 kWh y Local Único 1.180 kWh.</p>",
        "<p>Recargar <b>Lecturas</b>: aparecen 4 lecturas nuevas con fecha 02/11/2026 y su consumo de noviembre. En <b>Tablero</b>, la línea de consumo (kWh) de cada establecimiento incorpora el punto de noviembre de 2026; todavía no hay gasto de noviembre porque faltan las facturas (script 04).</p>",
        "El procedimiento concentra la regla de las lecturas: rechaza la duplicada con el error 50002 y la decreciente con el 50003, salvo que se marque reinicio. Como el backend inserta lecturas solo mediante este procedimiento, la regla se cumple siempre."))

    S.append(seccion("04", "transacciones",
        "Mostrar una transacción que termina con COMMIT y dos que terminan con ROLLBACK porque una de sus sentencias viola una restricción. Es el paso 2 de 4.",
        ["Comprobaciones previas: que existan las lecturas del 2026-11-02 (error 50111 si faltan) y que no existan facturas ni presupuestos de 2026-11 (error 50112 si ya se ejecutó).",
         "Calcula los kWh de noviembre a partir de las lecturas, asigna la tarifa ANDE del rango (todo el consumo, por encima de 1.000 kWh, a 435,51 Gs/kWh) y el importe redondeado al guaraní.",
         "<b>Parte A</b>: en una sola transacción inserta las 3 facturas de 2026-11 y el presupuesto de noviembre de Sucursal Norte (1.000.000); COMMIT.",
         "<b>Parte B</b>: transacción con una factura válida y otra con número repetido; con <code>SET XACT_ABORT ON</code> y TRY/CATCH se hace ROLLBACK. Se compara el conteo antes y después.",
         "<b>Parte C</b>: igual, con una factura válida y otra con importe 0 (viola <code>CK_Factura_importe</code>); ROLLBACK.",
         "Cuenta final de facturas de 2026-11 (debe ser 3)."],
        "Tablas Factura y Presupuesto; vista <code>vw_consumo_mensual</code>; restricciones <code>UQ_Factura_establecimiento_numero</code> y <code>CK_Factura_importe</code>; BEGIN, COMMIT y ROLLBACK TRANSACTION; XACT_STATE.",
        "<p>Modifica 3 filas de Factura (19 pasan a 22) y 1 de Presupuesto (7 pasan a 8). Resultado del cálculo y de la parte A:</p>" +
        tabla(["Establecimiento", "kWh", "Tarifa Gs/kWh", "Importe (PYG)", "Factura"], [
            ["Demo A - Casa Central", "2.740", "435,51", "1.193.297", "DEMO-A1-0011"],
            ["Demo A - Sucursal Norte", "2.200", "435,51", "958.122", "DEMO-N1-0011"],
            ["Demo B - Local Único", "1.180", "435,51", "513.902", "DEMO-B1-0012"]]) +
        code("""--- Parte A ---
COMMIT realizado. Facturas antes: 19; después: 22

--- Parte B: transacción con número de factura repetido ---
Facturas ANTES: 22
ERROR_NUMBER:  2627
ERROR_MESSAGE: Violation of UNIQUE KEY constraint 'UQ_Factura_establecimiento_numero'. Cannot insert duplicate key in
               object 'dbo.Factura'. The duplicate key value is (2, DEMO-N1-0011).
Facturas dentro de la transacción antes del ROLLBACK: 23
ROLLBACK realizado.
Facturas DESPUÉS: 22 (debe ser igual al conteo anterior)

--- Parte C: transacción con importe igual a cero ---
Facturas ANTES: 22
ERROR_NUMBER:  547
ERROR_MESSAGE: The INSERT statement conflicted with the CHECK constraint "CK_Factura_importe". The conflict occurred in
               database "GastosEnergeticos", table "dbo.Factura", column 'importe'.
ROLLBACK realizado.
Facturas DESPUÉS: 22 (debe ser igual al conteo anterior)

facturas_de_2026_11 = 3""") +
        "<p>Los mensajes de los errores 2627 y 547 son los textos originales de SQL Server (en inglés). En la parte B el conteo llega a 23 dentro de la transacción y vuelve a 22 después del ROLLBACK, lo que prueba que no queda nada a medias.</p>",
        "<p>Recargar <b>Facturas</b> (filtro Período 2026-11): aparecen 3 facturas, DEMO-A1-0011 (Gs. 1.193.297, 2.740 kWh), DEMO-N1-0011 (Gs. 958.122, 2.200 kWh) y DEMO-B1-0012 (Gs. 513.902, 1.180 kWh), con un total de Gs. 2.665.321. En <b>Inicio</b>, la tarjeta «Gasto facturado» pasa a mostrar Nov 2026: Gs. 2.665.321. En <b>Tablero</b>, noviembre aparece en los gráficos; Sucursal Norte muestra +26,07 % frente a octubre y un presupuesto vigente de Gs. 1.000.000.</p>",
        "Una transacción agrupa varias operaciones en una unidad: o se confirman todas con COMMIT o se deshacen todas con ROLLBACK. Aunque la primera factura de las partes B y C es válida, el error de la segunda hace que no quede ninguna, y el conteo antes y después lo demuestra."))

    S.append(seccion("05", "trigger de auditoría",
        "Mostrar que el trigger <code>tr_Factura_auditoria</code> registra en el esquema <code>auditoria</code> el valor anterior y el nuevo de cada UPDATE y el valor anterior de cada DELETE de facturas. Es el paso 3 de 4.",
        ["Comprobaciones previas: que existan las 3 facturas de noviembre (error 50121) y que no exista DEMO-B1-0013 (error 50122 si ya se ejecutó).",
         "INSERT de una factura duplicada y mal digitada de Local Único (DEMO-B1-0013, importe 5.139.020 en lugar de 513.902). El INSERT no se audita: el trigger cubre solo UPDATE y DELETE.",
         "UPDATE que corrige el importe a 513.902; el trigger registra el valor anterior y el nuevo.",
         "DELETE de esa factura, porque repite la DEMO-B1-0012; el trigger conserva su registro.",
         "Consulta de <code>auditoria.FacturaCambio</code> y del estado final de las facturas de noviembre."],
        "Tabla Factura; trigger <code>tr_Factura_auditoria</code>; esquema <code>auditoria</code>, tabla <code>auditoria.FacturaCambio</code>; función SCOPE_IDENTITY.",
        "<p>Efecto neto sobre las facturas: ninguno (quedan las 3 de noviembre). La auditoría queda con 2 registros:</p>" +
        tabla(["Acción", "Número", "Importe anterior", "Importe nuevo", "kWh anterior", "kWh nuevo"], [
            ["UPDATE", "DEMO-B1-0013", "5.139.020", "513.902", "1.180", "1.180"],
            ["DELETE", "DEMO-B1-0013", "513.902", "(vacío)", "1.180", "(vacío)"]]) +
        "<p>Cada registro incluye además el identificador de la factura, el período anterior y el nuevo, el usuario de Windows que hizo el cambio y la fecha y hora. Tras el INSERT, la primera consulta muestra 2 facturas de Local Único en 2026-11 (DEMO-B1-0012 por 513.902 y DEMO-B1-0013 por 5.139.020); al final quedan solo las 3 facturas del script 04.</p>",
        "<p>Recargar <b>Facturas</b>: si se recarga durante el script, DEMO-B1-0013 aparece y desaparece; al final siguen las 3 facturas de noviembre (total Gs. 2.665.321). La auditoría no tiene pantalla en la aplicación: se consulta en SQL Server.</p>",
        "El trigger se dispara solo, sin que la aplicación lo invoque: ante un UPDATE o un DELETE de una factura guarda quién la cambió, cuándo y con qué valores. Así queda trazabilidad de las correcciones aunque la factura se elimine, dentro del esquema separado <code>auditoria</code>."))

    S.append(seccion("06", "alertas con cursor",
        "Generar las alertas de noviembre con el procedimiento que recorre los establecimientos mediante un cursor, comprobar que es idempotente y mostrar un cursor propio. Es el paso 4 de 4.",
        ["Comprobaciones previas: que exista la auditoría del paso 05 y las 3 facturas (error 50131) y que no existan alertas de 2026-11 (error 50132 si ya se ejecutó).",
         "Ejecuta <code>sp_calcular_alertas_todos @periodo = '2026-11'</code>, que con un cursor recorre los establecimientos activos y delega en <code>sp_calcular_alertas</code>. Devuelve las alertas nuevas.",
         "Lo ejecuta de nuevo: no devuelve filas ni duplica (idempotente).",
         "Cuenta y lista las alertas de 2026-11 (deben ser 2).",
         "Cursor propio (<code>cur_demo</code>, LOCAL FAST_FORWARD, con WHILE y <code>@@FETCH_STATUS</code>) que imprime el gasto de noviembre frente al presupuesto vigente de cada establecimiento."],
        "Procedimientos <code>dbo.sp_calcular_alertas_todos</code> y <code>dbo.sp_calcular_alertas</code>; cursor; función <code>fn_presupuesto_vigente</code>; tabla Alerta (UNIQUE por establecimiento, período y tipo).",
        "<p>Modifica 2 filas de Alerta (4 pasan a 6). La primera ejecución devuelve 2 filas y la segunda ninguna. En la consola aparecen además tres advertencias por ejecución sobre un valor nulo eliminado por una función de agregado; son avisos del servidor, no errores. Alertas generadas:</p>" +
        tabla(["Establecimiento", "Tipo", "Mensaje"], [
            ["Demo A - Sucursal Norte", "UMBRAL", "El gasto aumentó 26,07 % respecto de 2026-10 (de 759.965 PYG a 958.122 PYG), por encima del umbral de 20,00 %."],
            ["Demo B - Local Único", "PRESUPUESTO", "Gasto de 513.902 PYG supera el presupuesto de 500.000 PYG en el período 2026-11."]]) +
        "<p><code>alertas_de_2026_11 = 2</code>. Salida del cursor propio:</p>" +
        code("""Demo A - Casa Central: gasto 1,193,297 PYG, presupuesto vigente 1,200,000 PYG -> dentro del presupuesto
Demo A - Sucursal Norte: gasto 958,122 PYG, presupuesto vigente 1,000,000 PYG -> dentro del presupuesto
Demo B - Local Único: gasto 513,902 PYG, presupuesto vigente 500,000 PYG -> SUPERA el presupuesto""") +
        "<p>Casa Central no genera alerta (1.193.297 es menor que 1.200.000 y el aumento es de 1,14 %). Sucursal Norte no supera su presupuesto (958.122 contra 1.000.000) pero sí el umbral de aumento de 20 %.</p>",
        "<p>Recargar <b>Alertas</b>: la lista pasa de 4 a 6 alertas; las nuevas son «Presupuesto superado» de Local Único y «Aumento sobre el umbral» de Sucursal Norte, ambas de Nov 2026. En <b>Inicio</b>, la tarjeta «Alertas de Nov 2026» muestra 2 y «Alertas recientes» las lista primero. En <b>Tablero</b> de Sucursal Norte, la tarjeta «Alertas» muestra 1 en Nov 2026 (3 en total). Ver las capturas de la sección 4.</p>",
        "El procedimiento recorre con un cursor todos los establecimientos activos y aplica dos reglas: gasto mayor que el presupuesto vigente y aumento mayor que el umbral. Es idempotente: ejecutarlo dos veces no duplica alertas, porque existe una restricción única por establecimiento, período y tipo."))

    S.append(seccion("07", "comparaciones y reporte",
        "Mostrar los procedimientos de comparación entre períodos y entre sucursales, y el reporte consolidado que se exporta a CSV. Solo lectura.",
        ["Aviso si no hay facturas de 2026-11 (conviene ejecutarlo después de los scripts 03 a 06).",
         "<code>sp_comparar_periodos</code> para los 3 establecimientos, 2026-10 contra 2026-11: gasto, variación absoluta y porcentual, y consumo.",
         "<code>sp_comparar_sucursales</code> para el Comercio Demo A en 2026-11 (compara cada sucursal con el mes anterior).",
         "<code>sp_reporte_consolidado</code> de 2026-05 a 2026-11 para todos los comercios."],
        "Procedimientos <code>dbo.sp_comparar_periodos</code>, <code>dbo.sp_comparar_sucursales</code> y <code>dbo.sp_reporte_consolidado</code>.",
        "<p>No cambia ninguna fila. Con noviembre cargado (después de 03 a 06):</p>" +
        tabla(["Establecimiento", "Gasto 2026-10", "Gasto 2026-11", "Variación abs.", "Variación %", "Consumo 10 / 11 (kWh)"], [
            ["Casa Central (1)", "1.179.797", "1.193.297", "13.500", "1,14", "2.709 / 2.740"],
            ["Sucursal Norte (2)", "759.965", "958.122", "198.157", "26,07", "1.745 / 2.200"],
            ["Local Único (3)", "489.949", "513.902", "23.953", "4,89", "1.125 / 1.180"]]) +
        "<p><code>sp_comparar_sucursales</code> (Comercio Demo A, 2026-11) devuelve 2 filas: Casa Central (1.193.297 contra 1.179.797 del mes anterior, +1,14 %) y Sucursal Norte (958.122 contra 759.965, +26,07 %). El reporte consolidado devuelve 21 filas (3 establecimientos por 7 meses) con las columnas comercio, establecimiento, sucursal, período, gasto total, consumo, costo estimado, presupuesto vigente y cantidad de alertas. Por ejemplo, Sucursal Norte 2026-11: gasto 958.122, consumo 2.200 kWh, presupuesto 1.000.000, 1 alerta.</p>",
        "<p>En <b>Comparar</b>, pestaña «Entre períodos», con Demo A - Sucursal Norte, período A 2026-10 y período B 2026-11: gasto Gs. 759.965 contra Gs. 958.122 (+Gs. 198.157, +26,07 %) y consumo 1.745 kWh contra 2.200 kWh (455 kWh, +26,07 %). En «Entre sucursales» (Comercio Demo A, 2026-11) se ve la comparación de las dos sucursales. En <b>Reportes</b> se obtiene el consolidado, que es el que se exporta a CSV. No requiere recarga, ya que el script no modifica datos.</p>",
        "Los procedimientos entregan la variación absoluta y porcentual del gasto y del consumo; la aplicación solo muestra su resultado. El reporte consolidado es el mismo que se exporta a CSV desde la pantalla Reportes."))

    S.append(seccion("08", "restricciones",
        "Mostrar que la base rechaza datos inválidos por sí misma, con restricciones UNIQUE y CHECK, sin depender de la aplicación. No deja nada guardado.",
        ["Comprueba que existan los datos de demostración (error 50141 si no) y guarda los conteos iniciales de Factura, Medidor y Presupuesto.",
         "Cinco intentos, cada uno dentro de una transacción con TRY/CATCH que se revierte: (1) factura con número repetido; (2) factura con importe 0; (3) factura con período mal formado «2026-13»; (4) medidor con código repetido; (5) presupuesto duplicado para el mismo establecimiento y período.",
         "Comprueba que los conteos finales no cambiaron."],
        "Restricciones <code>UQ_Factura_establecimiento_numero</code>, <code>CK_Factura_importe</code>, <code>CK_Factura_periodo</code>, <code>UQ_Medidor_codigo</code>, <code>UQ_Presupuesto_establecimiento_periodo</code>.",
        "<p>No deja datos. Los cinco intentos fallan con estos errores reales:</p>" +
        tabla(["#", "Intento", "Error", "Restricción"], [
            ["1", "Número repetido", "2627", "UQ_Factura_establecimiento_numero (clave duplicada (1, DEMO-A1-0010))"],
            ["2", "Importe 0", "547", "CK_Factura_importe"],
            ["3", "Período «2026-13»", "547", "CK_Factura_periodo"],
            ["4", "Medidor repetido", "2627", "UQ_Medidor_codigo (clave duplicada DEMO-A-001)"],
            ["5", "Presupuesto duplicado", "2627", "UQ_Presupuesto_establecimiento_periodo (clave duplicada (2, 2026-05))"]]) +
        "<p>Comprobación final: <code>facturas_nuevas = 0</code>, <code>medidores_nuevos = 0</code>, <code>presupuestos_nuevos = 0</code>. Los textos de error son los originales de SQL Server, en inglés.</p>",
        "<p>Sin cambios en pantalla. Es la misma regla que la aplicación muestra como mensaje al usuario al registrar una factura repetida o un importe inválido; aquí se comprueba que la base la exige aunque se omita la aplicación.</p>",
        "Las reglas no dependen de la aplicación: la propia base las exige con restricciones UNIQUE y CHECK. Cada intento inválido falla con su número de error y, al estar dentro de una transacción, no deja ningún dato guardado."))

    S.append(seccion("09", "copia de seguridad",
        "Crear una copia de seguridad completa de la base con <code>BACKUP DATABASE ... COPY_ONLY</code> y verificarla con <code>RESTORE VERIFYONLY</code> sin restaurarla.",
        ["Se conecta a <code>master</code> y obtiene la carpeta de respaldos de la instancia (<code>SERVERPROPERTY('InstanceDefaultBackupPath')</code>); error 50151 si no se puede determinar.",
         "Arma el nombre del archivo <code>GastosEnergeticos_demo_AAAAMMDD_HHMMSS.bak</code>.",
         "Ejecuta <code>BACKUP DATABASE GastosEnergeticos ... WITH COPY_ONLY, INIT, CHECKSUM</code>.",
         "Ejecuta <code>RESTORE VERIFYONLY ... WITH CHECKSUM</code> y muestra la ruta del archivo."],
        "Sentencias BACKUP DATABASE y RESTORE VERIFYONLY; base <code>master</code> (solo como contexto). No usa tablas de la base.",
        code("""55 percent processed.
100 percent processed.
Processed 1160 pages for database 'GastosEnergeticos', file 'GastosEnergeticos' on file 1.
Processed 2 pages for database 'GastosEnergeticos', file 'GastosEnergeticos_log' on file 1.
BACKUP DATABASE successfully processed 1162 pages in 0.153 seconds (59.308 MB/sec).
The backup set on file 1 is valid.
Respaldo creado y verificado: C:\\Program Files\\Microsoft SQL Server\\MSSQL16.MSSQLSERVER\\MSSQL\\Backup\\GastosEnergeticos_demo_AAAAMMDD_HHMMSS.bak
Para restaurar (no se hace en vivo): scripts/restaurar_bd.sql con la variable de entorno ARCHIVO.""") +
        "<p>No modifica datos: solo crea un archivo <code>.bak</code> fuera del repositorio (ver apartado 1.9). Los tiempos pueden variar entre ejecuciones; el mensaje «The backup set on file 1 is valid» confirma la verificación.</p>",
        "<p>Sin cambios en pantalla.</p>",
        "El respaldo se hace con COPY_ONLY, que no altera la cadena normal de respaldos, y con CHECKSUM. Se verifica con RESTORE VERIFYONLY sin restaurarlo. La restauración completa no se ejecuta en vivo porque reemplaza la base; está en <code>scripts/restaurar_bd.sql</code>."))

    S.append(seccion("10", "restaurar los datos de demostración",
        "Volver la base local al estado inicial de la demostración, para repetirla o dejarla limpia al terminar.",
        ["Incluye con el comando <code>:r</code> de sqlcmd el archivo <code>db/06_seed_demo.sql</code>, sin duplicarlo.",
         "El seed borra los datos de todas las tablas (incluida la auditoría) y recarga los datos ficticios de demostración."],
        "Script <code>db/06_seed_demo.sql</code> mediante <code>:r</code>; todas las tablas de datos y <code>auditoria.FacturaCambio</code>.",
        code("""sqlcmd -S localhost -E -b -f 65001 -i db/demostracion/10_restaurar_datos_demo.sql
...
06_seed_demo.sql: datos FICTICIOS de demostración cargados.""") +
        tabla(["Tabla", "Filas tras la restauración"], [["Lectura", "28"], ["Factura", "19"], ["Presupuesto", "7"], ["Alerta", "4"], ["auditoria.FacturaCambio", "0"]]) +
        "<p>La salida puede incluir una advertencia sobre un valor nulo eliminado por una función de agregado (inofensiva). Se debe ejecutar desde la raíz del repositorio y con sqlcmd: en SSMS el modo SQLCMD y las rutas relativas no funcionan, por lo que allí se abre y ejecuta <code>db/06_seed_demo.sql</code>.</p>",
        "<p>Recargar cualquier pantalla: <b>Alertas</b> vuelve a mostrar 4 alertas, <b>Facturas</b> ya no tiene facturas de noviembre, <b>Lecturas</b> termina en octubre e <b>Inicio</b> vuelve a mostrar octubre de 2026 como último período.</p>",
        "Con un solo comando la base vuelve al estado inicial, de modo que la demostración puede repetirse tantas veces como se necesite. Solo se usa en la base local, nunca en la publicada."))

    return S
