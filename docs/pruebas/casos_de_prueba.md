# Casos de prueba CP-01 a CP-17

## 1. Propósito y alcance

Este documento registra los catorce casos de prueba obligatorios (plan de pruebas y validación y `docs/trazabilidad.md` §2) del sistema de gestión y análisis de gastos energéticos para pequeños comercios. Cada caso indica la precondición, los pasos, los datos de entrada, el resultado esperado calculado a mano antes de ejecutar, el resultado obtenido al ejecutar sobre el sistema real y el estado.

CP-15 se agregó el 2026-11-23 como caso manual adicional (inicio de sesión con código de verificación) y no forma parte de los catorce obligatorios. CP-16 (un dueño solo ve su comercio) y CP-17 (presupuesto base desde Presupuestos) se agregaron el mismo día, también como casos manuales adicionales.

Los resultados esperados se obtuvieron con cuentas a mano a partir de los datos de `db/06_seed_demo.sql` y de las reglas de ADR-002, ADR-003 y ADR-004; no se copiaron de la salida del sistema.

## 2. Entorno

| Elemento | Valor |
|---|---|
| Fecha de ejecución | 2026-11-17 (pasos manuales originales). Los resultados que dependen de las cifras del seed se volvieron a ejecutar el 2026-11-24 tras cambiar los importes y las lecturas de `db/06_seed_demo.sql` (ver §3); en esos casos el resultado obtenido corresponde a esa fecha |
| Base de datos | Microsoft SQL Server 2022 (RTM-CU26) 16.0.4265.3, instancia `localhost`, autenticación de Windows, base `GastosEnergeticos` |
| Aplicación | Python 3.14.6, Flask 3.1.3, pyodbc 5.5.0 (`app/backend/`) |
| Pruebas automatizadas | pytest 9.2.0 (`tests/casos/`) |
| Navegador (CP-14) | Panel de navegador integrado de la herramienta de desarrollo (motor Chromium); Chart.js cargado desde CDN por la aplicación en la fecha de ejecución (desde ADR-005 se sirve desde copia local) |
| Hoja de cálculo | Microsoft Excel no disponible en el equipo de pruebas (ver CP-09) |

## 3. Datos usados

Datos de demostración **ficticios** de `db/06_seed_demo.sql`, recargados antes de ejecutar cada caso manual y al iniciar la sesión automatizada:

```bash
sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql
```

Resumen de los datos del seed que usan los casos (todos ficticios):

- Comercio Demo A (id 1): Casa Central (establecimiento 1, presupuesto por defecto 1.200.000 PYG, medidores 1 y 2) y Sucursal Norte (establecimiento 2, sin presupuesto por defecto pero con filas de `Presupuesto`, medidor 3).
- Comercio Demo B (id 2): Local Único (establecimiento 3, presupuesto por defecto 500.000 PYG, medidor 4).
- Lecturas del 2026-04-02 al 2026-10-02 (la primera es la base y no tiene consumo). Reinicio del medidor 2 el 2026-08-02.
- Facturas de 2026-05 a 2026-10; Local Único tiene dos facturas en 2026-07.
- Los importes de las facturas se calculan como kWh facturados por la tarifa residencial de la ANDE del rango de consumo (Gs/kWh: 301-500 kWh, 403,82; 501-1.000 kWh, 420,27; más de 1.000 kWh, 435,51), redondeado al guaraní. Las tarifas son las informadas por el equipo; no se afirma que sean la tarifa oficial vigente. Es un supuesto de la demostración (sin cargos fijos ni impuestos), con datos ficticios. Ejemplo: 2.296 kWh x 435,51 = 999.930,96, es decir 999.931 Gs.
- Los kWh de cada factura coinciden con el consumo de las lecturas del período; por eso el costo estimado de cada mes del seed coincide con su gasto, salvo Local Único 2026-07, que tiene dos facturas con tarifas distintas (420,27 y 403,82) y sirve para comprobar el desempate por fecha de emisión.

## 4. Cómo reproducir

Desde la raíz del proyecto, en Git Bash:

```bash
# 1. Cargar los datos de demostración
sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql

# 2. Ejecutar los casos automatizados (recargan el seed al inicio y al final)
app/backend/.venv/Scripts/python -m pytest tests/casos -q

# 3. Para los pasos manuales por API: levantar el servidor y usar curl o el navegador
app/backend/.venv/Scripts/python app/backend/app.py      # http://localhost:5000
curl -s localhost:5000/api/salud

# 4. Consultas a la base (ejemplo)
sqlcmd -S localhost -E -b -f 65001 -d GastosEnergeticos -W -Q "SELECT periodo, gasto_total FROM dbo.vw_gasto_mensual WHERE establecimiento_id = 1"
```

En Git Bash, `sqlcmd` debe recibir rutas relativas con `-i` (con rutas `C:/...` falla con un error engañoso sobre `-E` y `-U/-P`). Las pruebas automatizadas están en `tests/casos/test_casos.py`: una función `test_cpNN_...` por caso.

Convención de los pasos manuales: `P` denota un `POST` JSON y `G` un `GET` contra `http://localhost:5000`; los códigos de error SQL se capturan con `BEGIN TRY ... END TRY BEGIN CATCH SELECT ERROR_NUMBER(), ERROR_MESSAGE(); END CATCH`.

## 5. Tabla resumen

| ID | Nombre | RF | Tipo | Estado |
|---|---|---|---|---|
| CP-01 | Lectura con fecha duplicada rechazada | RF-03 | Base de datos y API | Aprobado |
| CP-02 | Lectura decreciente rechazada | RF-03 | Base de datos y API | Aprobado |
| CP-03 | Reinicio de medidor | RF-03, RF-05 | Base de datos y API | Aprobado |
| CP-04 | Consumo entre dos lecturas consecutivas | RF-05 | Base de datos y API | Aprobado |
| CP-05 | Total mensual de facturas | RF-06 | Base de datos y API | Aprobado |
| CP-06 | Presupuesto superado genera alerta PRESUPUESTO | RF-08, RF-09 | Base de datos y API | Aprobado |
| CP-07 | Calcular alertas dos veces no duplica | RF-09 | Base de datos y API | Aprobado |
| CP-08 | Aumento mayor al umbral genera alerta UMBRAL | RF-08, RF-09 | Base de datos y API | Aprobado |
| CP-09 | Exportación CSV abre en hoja de cálculo | RF-11 | API | Aprobado (apertura en Excel no verificada) |
| CP-10 | Factura con número repetido rechazada | RF-04 | Base de datos y API | Aprobado |
| CP-11 | Medidor sin establecimiento o con código duplicado rechazado | RF-02 | Base de datos y API | Aprobado |
| CP-12 | Establecimiento desactivado no admite registros y conserva historial | RF-01 | API y base de datos | Aprobado |
| CP-13 | Comparación entre sucursales con variación absoluta y porcentual | RF-07 | API | Aprobado |
| CP-14 | Totales del gráfico de gasto coinciden con `vw_gasto_mensual` | RF-10 | Interfaz | Aprobado |
| CP-15 | Inicio de sesión con código de verificación | Seguridad (ADR-005) | Interfaz y API | Parcial (rechazo verificado; ingreso con código correcto pendiente de verificación manual) |
| CP-16 | Un dueño solo ve su comercio | Seguridad (ADR-006) | Interfaz y API | Aprobado |
| CP-17 | Presupuesto base desde Presupuestos | RF-08 | Interfaz y API | Aprobado |

Resultado de la ejecución automatizada de la sesión: `pytest tests/casos -q` da 14 passed; `pytest tests/api -q` da 33 passed. Recuento: 17 casos documentados; 16 aprobados y 1 (CP-15) parcial. Al 2026-11-24, con el seed de importes por tarifa recargado, `pytest tests -q` da 121 pruebas aprobadas y `scripts/verificar_bd.sql` da 82 comprobaciones sin fallas.

Las pruebas automatizadas se ejecutan en secuencia sobre una misma carga del seed, por lo que algunas validan sus conteos de forma relativa o limitan el rango de períodos; los pasos manuales de este documento se ejecutaron sobre el seed recién recargado.

---

## 6. Casos

### CP-01: Lectura con fecha duplicada rechazada

- **ID:** CP-01
- **Requisito:** RF-03 (no hay dos lecturas con la misma fecha para el mismo medidor).
- **Precondición:** seed recargado; el medidor 1 (DEMO-A-001) tiene 7 lecturas, una de ellas el 2026-05-02.
- **Pasos:**
  1. Contar las lecturas del medidor 1: `SELECT COUNT(*) FROM dbo.Lectura WHERE medidor_id = 1`.
  2. Enviar `POST /api/lecturas` con una lectura del medidor 1 con fecha 2026-05-02.
  3. Ejecutar el procedimiento directamente: `EXEC dbo.sp_registrar_lectura @medidor_id=1, @fecha='2026-05-02', @valor_kwh=99999` dentro de `TRY/CATCH`.
  4. Volver a contar las lecturas del medidor 1.
- **Datos de entrada:** `{"medidor_id":1,"fecha":"2026-05-02","valor_kwh":99999}`.
- **Resultado esperado:** la fecha 2026-05-02 ya existe para el medidor 1, por lo que se rechaza: HTTP 409 con `error = lectura_duplicada`; el procedimiento lanza el error 50002. Conteo de lecturas: 7 antes y 7 después (ninguna fila nueva).
- **Resultado obtenido:** `{"error":"lectura_duplicada","mensaje":"Ya existe una lectura registrada para ese medidor en esa fecha."} [HTTP 409]`. `sp_registrar_lectura`: `50002 Ya existe una lectura registrada para ese medidor en esa fecha.` Conteo antes y después: 7.
- **Estado:** Aprobado.
- **Evidencia:** pasos manuales anteriores; prueba automatizada `test_cp01_lectura_fecha_duplicada_rechazada`.

### CP-02: Lectura decreciente rechazada

- **ID:** CP-02
- **Requisito:** RF-03 (una lectura menor a la anterior se rechaza salvo reinicio).
- **Precondición:** seed recargado; la última lectura del medidor 1 es 23.828 kWh (2026-10-02).
- **Pasos:**
  1. Enviar `POST /api/lecturas` con medidor 1, fecha 2026-11-02 y valor 23.000.
  2. Ejecutar `EXEC dbo.sp_registrar_lectura @medidor_id=1, @fecha='2026-11-02', @valor_kwh=23000` dentro de `TRY/CATCH`.
  3. Contar las lecturas del medidor 1.
  4. Contraste (prueba automatizada): registrar 24.000 en la misma fecha.
- **Datos de entrada:** `{"medidor_id":1,"fecha":"2026-11-02","valor_kwh":23000}`.
- **Resultado esperado:** 23.000 < 23.828, por lo que se rechaza: HTTP 409 `lectura_decreciente` (SQL 50003); el conteo sigue en 7. En el contraste, 24.000 > 23.828 se acepta y el consumo es 24.000 − 23.828 = 172 kWh en el período 2026-11.
- **Resultado obtenido:** `{"error":"lectura_decreciente","mensaje":"El valor es menor que la lectura anterior del medidor. Si el medidor fue reiniciado o reemplazado, marque la lectura como reinicio."} [HTTP 409]`. `sp_registrar_lectura`: `50003 El valor es menor que la lectura anterior del medidor. ...`. Conteo: 7. Contraste (automatizado y repetido el 2026-11-24): HTTP 201, consumo 172,0 y período `2026-11`.
- **Estado:** Aprobado.
- **Evidencia:** pasos manuales anteriores; prueba automatizada `test_cp02_lectura_decreciente_rechazada`.

### CP-03: Reinicio de medidor

- **ID:** CP-03
- **Requisito:** RF-03 y RF-05 (el consumo de una lectura de reinicio es su valor acumulado, no una diferencia negativa).
- **Precondición:** seed recargado; el medidor 2 (DEMO-A-002) tiene una lectura marcada como reinicio el 2026-08-02 con valor 120.
- **Pasos:**
  1. `G /api/lecturas?medidor_id=2`.
  2. `SELECT fecha, valor_kwh, es_reinicio, consumo_kwh FROM dbo.vw_consumo_lectura WHERE medidor_id = 2 ORDER BY fecha`.
  3. Contraste (prueba automatizada): en un medidor nuevo registrar 1.000 y 1.350, intentar 50 sin reinicio y luego 50 con `es_reinicio = true`.
- **Datos de entrada:** lecturas del seed del medidor 2: 5.000 / 5.300 / 5.620 / 5.950 / 120 (reinicio) / 450 / 790.
- **Resultado esperado:** consumo de la lectura de reinicio = 120 kWh (y no 120 − 5.950 = −5.830). Lectura siguiente: 450 − 120 = 330 kWh. Lectura anterior al reinicio: 5.950 − 5.620 = 330 kWh. Contraste: 50 sin reinicio se rechaza (HTTP 409); 50 con reinicio se acepta con consumo 50 kWh.
- **Resultado obtenido:** consumo por fecha: 2026-05 = 300; 2026-06 = 320; 2026-07 = 330; 2026-08 (reinicio) = 120; 2026-09 = 330; 2026-10 = 340 (primera lectura sin consumo). Contraste automatizado: 50 sin reinicio devolvió 409 `lectura_decreciente`; con reinicio devolvió 201 y `consumo_kwh = 50.0`.
- **Estado:** Aprobado.
- **Evidencia:** pasos manuales anteriores; prueba automatizada `test_cp03_reinicio_de_medidor`.

### CP-04: Consumo entre dos lecturas consecutivas

- **ID:** CP-04
- **Requisito:** RF-05 (consumo = diferencia entre lecturas consecutivas; se asigna al mes de la lectura posterior, ADR-003 D-2).
- **Precondición:** seed recargado.
- **Pasos:**
  1. `SELECT fecha, valor_kwh, periodo, consumo_kwh FROM dbo.vw_consumo_lectura WHERE medidor_id = 1 ORDER BY fecha`.
  2. `SELECT periodo, SUM(consumo_kwh) FROM dbo.vw_consumo_mensual WHERE establecimiento_id = 1 AND periodo = '2026-05' GROUP BY periodo`.
- **Datos de entrada:** lecturas del medidor 1: 10.000 (2026-04-02), 11.996 (2026-05-02), 14.087 (2026-06-02), 16.283, 19.148, 21.459 y 23.828 (julio a octubre); medidor 2: 5.000 y 5.300 en las mismas fechas de abril y mayo.
- **Resultado esperado:** 11.996 − 10.000 = 1.996 kWh en 2026-05; 14.087 − 11.996 = 2.091 kWh en 2026-06; la lectura de 2026-04-02 no tiene consumo (es la base). Consumo de Casa Central en 2026-05: 1.996 + (5.300 − 5.000 = 300) = 2.296 kWh.
- **Resultado obtenido:** consumo del medidor 1 (ejecutado el 2026-11-24): 2026-04 = NULL; 2026-05 = 1996,00; 2026-06 = 2091,00; 2026-07 = 2196,00; 2026-08 = 2865,00; 2026-09 = 2311,00; 2026-10 = 2369,00. Consumo mensual de Casa Central en 2026-05: 2296,00.
- **Estado:** Aprobado.
- **Evidencia:** consultas anteriores; prueba automatizada `test_cp04_consumo_entre_lecturas_consecutivas`.

### CP-05: Total mensual de facturas

- **ID:** CP-05
- **Requisito:** RF-06 (el total por mes coincide con la suma de facturas del período).
- **Precondición:** seed recargado.
- **Pasos:**
  1. `SELECT numero, importe FROM dbo.Factura WHERE establecimiento_id = 3 AND periodo = '2026-07'`.
  2. `SELECT periodo, gasto_total, cantidad_facturas, kwh_facturados_total FROM dbo.vw_gasto_mensual WHERE establecimiento_id = 3 AND periodo = '2026-07'`.
  3. `SELECT SUM(gasto_total) FROM dbo.vw_gasto_mensual WHERE establecimiento_id = 1`.
  4. Comparar con `GET /api/analisis/consumo` (prueba automatizada).
- **Datos de entrada:** facturas del seed. Local Único 2026-07: 218.540 (520 kWh) y 180.104 (446 kWh). Casa Central: 999.931, 1.050.015, 1.100.098, 1.299.997, 1.150.182 y 1.179.797.
- **Resultado esperado:** Local Único 2026-07: 218.540 + 180.104 = 398.644 PYG, 2 facturas, 520 + 446 = 966 kWh. Casa Central, seis meses: 999.931 + 1.050.015 = 2.049.946; + 1.100.098 = 3.150.044; + 1.299.997 = 4.450.041; + 1.150.182 = 5.600.223; + 1.179.797 = 6.780.020 PYG.
- **Resultado obtenido:** (ejecutado el 2026-11-24) facturas 218540 y 180104; vista: `2026-07 | 398644 | 2 | 966.00`. Suma de Casa Central en la vista: 6780020.
- **Estado:** Aprobado.
- **Evidencia:** consultas anteriores; prueba automatizada `test_cp05_total_mensual_de_facturas`.

### CP-06: Presupuesto superado genera alerta PRESUPUESTO

- **ID:** CP-06
- **Requisito:** RF-08 y RF-09 (alerta cuando el gasto supera el presupuesto vigente; comparación estricta).
- **Precondición:** seed recargado; Casa Central no tiene fila en `Presupuesto`, por lo que rige el presupuesto por defecto de 1.200.000 PYG.
- **Pasos:**
  1. Consultar las alertas del establecimiento 1: `SELECT establecimiento_id, periodo, tipo, mensaje FROM dbo.Alerta WHERE establecimiento_id = 1`.
  2. Borrar esa alerta para regenerarla: `DELETE FROM dbo.Alerta WHERE establecimiento_id = 1 AND periodo = '2026-08' AND tipo = 'PRESUPUESTO'`.
  3. `P /api/analisis/alertas/calcular` con `{"periodo":"2026-08","establecimiento_id":1}`.
  4. `P /api/analisis/alertas/calcular` con `{"periodo":"2026-07","establecimiento_id":1}`.
  5. Límite (prueba automatizada): establecimiento nuevo con presupuesto 800.000; factura de 800.000, y luego una de 1 PYG más.
- **Datos de entrada:** gasto de Casa Central: 1.100.098 (2026-07) y 1.299.997 (2026-08).
- **Resultado esperado:** 2026-08: 1.299.997 > 1.200.000 (excede en 99.997), se genera una alerta PRESUPUESTO. 2026-07: 1.100.098 ≤ 1.200.000, no se genera. Límite: 800.000 no supera 800.000 (sin alerta); 800.001 > 800.000 (alerta).
- **Resultado obtenido:** (ejecutado el 2026-11-24) el seed contenía `1 | 2026-08 | PRESUPUESTO | Gasto de 1.299.997 PYG supera el presupuesto de 1.200.000 PYG en el período 2026-08.` Tras borrarla, el cálculo de 2026-08 devolvió `{"insertadas":[{"id":5,"establecimiento_id":1,"periodo":"2026-08","tipo":"PRESUPUESTO",...}]}` y el de 2026-07 devolvió `{"insertadas":[]}`. Límite automatizado: sin alerta con 800.000 y una alerta PRESUPUESTO con 800.001.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp06_presupuesto_superado_genera_alerta`.

### CP-07: Calcular alertas dos veces no duplica

- **ID:** CP-07
- **Requisito:** RF-09 (la alerta no se duplica para el mismo establecimiento, período y tipo).
- **Precondición:** seed recargado; la tabla `Alerta` contiene 4 filas (PRESUPUESTO 1/2026-08, UMBRAL 2/2026-08, PRESUPUESTO 2/2026-10, PRESUPUESTO 3/2026-09).
- **Pasos:**
  1. `SELECT COUNT(*) FROM dbo.Alerta`.
  2. Ejecutar dos veces `P /api/analisis/alertas/calcular` con `{"periodo":"2026-08"}` (todos los establecimientos).
  3. `SELECT COUNT(*) FROM dbo.Alerta` y listar las filas.
  4. Caso nuevo (prueba automatizada): establecimiento con una factura de 900.000 y presupuesto 800.000; ejecutar el cálculo dos veces.
- **Datos de entrada:** `{"periodo":"2026-08"}`.
- **Resultado esperado:** las alertas de 2026-08 ya existen, por lo que ambas ejecuciones insertan 0 filas y el conteo permanece en 4. Caso nuevo: la primera ejecución inserta 1 alerta, la segunda 0, y hay 1 fila en la base para ese establecimiento.
- **Resultado obtenido:** conteo antes: 4. Primera y segunda ejecución: `{"insertadas":[]}`. Conteo después: 4, con las mismas filas. Caso nuevo (automatizado): 1 inserción, luego 0, y una fila.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp07_calcular_alertas_dos_veces_no_duplica`.

### CP-08: Aumento mayor al umbral genera alerta UMBRAL

- **ID:** CP-08
- **Requisito:** RF-08 y RF-09; ADR-002 (umbral por defecto 20 %, comparación estricta).
- **Precondición:** seed recargado; los tres establecimientos tienen umbral 20 %.
- **Pasos:**
  1. Listar las alertas UMBRAL: `SELECT ... FROM dbo.Alerta WHERE tipo = 'UMBRAL'`.
  2. Borrar la de Sucursal Norte: `DELETE FROM dbo.Alerta WHERE establecimiento_id = 2 AND periodo = '2026-08' AND tipo = 'UMBRAL'`.
  3. `P /api/analisis/alertas/calcular` con `{"periodo":"2026-08"}`.
  4. Consultar el gasto de 2026-07 y 2026-08 en `vw_gasto_mensual` para los tres establecimientos.
  5. Límite (prueba automatizada): establecimiento nuevo con 100.000 (2027-03) y 120.000 (2027-04).
- **Datos de entrada:** gasto 2026-07 → 2026-08: Sucursal Norte 640.200 → 800.032; Casa Central 1.100.098 → 1.299.997; Local Único 398.644 → 439.865.
- **Resultado esperado:** Sucursal Norte: 800.032 − 640.200 = 159.832; 159.832 / 640.200 × 100 = 24,97 % > 20 %, genera UMBRAL. Contraejemplos: Casa Central 199.899 / 1.100.098 × 100 = 18,17 % < 20 %, sin alerta UMBRAL; Local Único 41.221 / 398.644 × 100 = 10,34 % < 20 %, sin alerta. Límite: 20.000 / 100.000 × 100 = 20,00 %, no es mayor que 20 %, sin alerta.
- **Resultado obtenido:** (ejecutado el 2026-11-24) alerta del seed: `2 | 2026-08 | UMBRAL | El gasto aumentó 24,97 % respecto de 2026-07 (de 640.200 PYG a 800.032 PYG), por encima del umbral de 20,00 %.` Tras borrarla, el cálculo devolvió una sola inserción: `establecimiento_id 2, tipo UMBRAL` (con el mismo mensaje). Gastos en la vista: 1.100.098 / 1.299.997, 640.200 / 800.032 y 398.644 / 439.865. Los establecimientos 1 y 3 no generaron alerta UMBRAL. Límite automatizado: sin alerta.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp08_aumento_mayor_al_umbral_genera_alerta`.

### CP-09: Exportación CSV abre en una hoja de cálculo

- **ID:** CP-09
- **Requisito:** RF-11 (reporte exportable en CSV que abre correctamente en una hoja de cálculo; ADR-004: BOM UTF-8, separador `;`).
- **Precondición:** seed recargado; servidor levantado.
- **Pasos:**
  1. Descargar `GET /api/reportes/csv?desde=2026-05&hasta=2026-10&comercio_id=2` con `curl -s -D - -o archivo.csv`.
  2. Verificar los primeros bytes y los encabezados HTTP.
  3. Leer el archivo con el módulo `csv` de Python (`encoding='utf-8-sig'`, `delimiter=';'`) y comprobar columnas, número de filas y filas conocidas.
  4. Abrir el archivo en una hoja de cálculo (no ejecutado, ver resultado).
- **Datos de entrada:** Comercio Demo B, períodos 2026-05 a 2026-10.
- **Resultado esperado:** estado 200, `Content-Type: text/csv; charset=utf-8`, archivo que empieza con el BOM `EF BB BF`, encabezado de 9 columnas y 6 filas (una por período). Fila 2026-07: gasto 218.540 + 180.104 = 398.644; consumo 3.717 − 2.751 = 966 kWh; costo estimado: precio de la factura más reciente (2026-07-25: 180.104 / 446 = 403,8206) por el consumo, 966 × 180.104 / 446 = 173.980.464 / 446 = 390.090,73, es decir 390.091 (con la factura del 2026-07-10 habría dado 966 × 218.540 / 520 = 405.980); presupuesto 500.000; 0 alertas. Fila 2026-09: gasto 469.915; consumo 5.806 − 4.727 = 1.079 kWh; presupuesto 450.000 (fila de `Presupuesto`); 1 alerta (469.915 > 450.000).
- **Resultado obtenido:** HTTP 200, `Content-Disposition: attachment; filename="reporte_2026-05_2026-10.csv"`, `Content-Type: text/csv; charset=utf-8`. Primeros bytes `ef bb bf`. Lectura con `csv`: 6 filas y 9 columnas; encabezado `comercio;establecimiento;sucursal;periodo;gasto_total;consumo_kwh;costo_estimado;presupuesto_vigente;cantidad_alertas`. Filas leídas de nuevo el 2026-11-24 con el seed actual: 2026-07: `Comercio Demo B;Demo B - Local Único;Local Único;2026-07;398644;966.0;390091;500000;0`; 2026-09: `...;2026-09;469915;1079.0;469915;450000;1`. La lectura con el módulo `csv` (delimitador `;`) separó correctamente las columnas y las tildes (`Único`) se leyeron bien. **Microsoft Excel no está disponible en el equipo de pruebas, por lo que la apertura en una hoja de cálculo real no se ejecutó**; la verificación se limita a la lectura con un analizador CSV estándar y a las convenciones (BOM, `;`) del contrato.
- **Estado:** Aprobado. Observación: pendiente abrir el archivo en Excel o LibreOffice en un equipo que lo tenga.
- **Evidencia:** descarga y lectura anteriores; prueba automatizada `test_cp09_exportacion_csv` (BOM, encabezados, 6 filas y valores conocidos leídos con `csv.reader(delimiter=';')`).

### CP-10: Factura con número repetido rechazada

- **ID:** CP-10
- **Requisito:** RF-04 (número de factura único por establecimiento).
- **Precondición:** seed recargado; el establecimiento 1 tiene 6 facturas, entre ellas `DEMO-A1-0005`.
- **Pasos:**
  1. `P /api/facturas` con una factura del establecimiento 1 y número `DEMO-A1-0005`.
  2. `SELECT COUNT(*) FROM dbo.Factura WHERE establecimiento_id = 1`.
  3. `INSERT` directo con el mismo número dentro de `TRY/CATCH`.
  4. Contraste (prueba automatizada): el mismo número en el establecimiento 2.
- **Datos de entrada:** `{"establecimiento_id":1,"numero":"DEMO-A1-0005","periodo":"2026-11","fecha_emision":"2026-11-28","importe":1000}`.
- **Resultado esperado:** el número ya existe en ese establecimiento: HTTP 409 `duplicado`; el `INSERT` directo falla por la restricción `UQ_Factura_establecimiento_numero` (error SQL 2627); el conteo sigue en 6. En el establecimiento 2 el mismo número se acepta (HTTP 201), porque la unicidad es por establecimiento.
- **Resultado obtenido:** `{"error":"duplicado","mensaje":"Ya existe una factura con ese número en este establecimiento."} [HTTP 409]`. Conteo: 6. Base: `2627 Violation of UNIQUE KEY constraint 'UQ_Factura_establecimiento_numero'. ... The duplicate key value is (1, DEMO-A1-0005).` Contraste automatizado: HTTP 201 en el establecimiento 2.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp10_factura_numero_repetido_rechazada`.

### CP-11: Medidor sin establecimiento o con código duplicado rechazado

- **ID:** CP-11
- **Requisito:** RF-02 (no hay medidor sin establecimiento; código único global).
- **Precondición:** seed recargado; existen 4 medidores, entre ellos `DEMO-A-001`.
- **Pasos:**
  1. `P /api/medidores` con `{"codigo":"SIN-EST"}` (sin establecimiento).
  2. `P /api/medidores` con establecimiento 999999.
  3. `P /api/medidores` con establecimiento 1 y código `DEMO-A-001`.
  4. En la base: `INSERT INTO dbo.Medidor (establecimiento_id, codigo) VALUES (NULL, 'X-NULO')` y otro con código `DEMO-A-001`, ambos dentro de `TRY/CATCH`.
  5. `SELECT COUNT(*) FROM dbo.Medidor`.
- **Datos de entrada:** los indicados en cada paso.
- **Resultado esperado:** sin establecimiento: HTTP 400 `validacion`. Establecimiento inexistente: HTTP 404 `no_encontrado`. Código repetido: HTTP 409 `duplicado`. En la base: `NULL` en `establecimiento_id` falla por columna no nula (error 515) y el código repetido falla por `UQ_Medidor_codigo` (error 2627). No se crea ningún medidor: el conteo sigue en 4.
- **Resultado obtenido:** `{"error":"validacion","mensaje":"El campo 'establecimiento_id' es obligatorio."} [HTTP 400]`; `{"error":"no_encontrado","mensaje":"El establecimiento indicado no existe."} [HTTP 404]`; `{"error":"duplicado","mensaje":"Ya existe un medidor con ese código."} [HTTP 409]`. Base: `515 Cannot insert the value NULL into column 'establecimiento_id' ...` y `2627 Violation of UNIQUE KEY constraint 'UQ_Medidor_codigo' ...`. Conteo: 4. La prueba automatizada comprobó además el error 547 al insertar con un establecimiento inexistente.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp11_medidor_sin_establecimiento_o_codigo_duplicado`.

### CP-12: Establecimiento desactivado no admite registros nuevos y conserva su historial

- **ID:** CP-12
- **Requisito:** RF-01 (un establecimiento inactivo no aparece en nuevos registros pero conserva su historial; ADR-004 §5). Incluye la verificación de que `sp_registrar_lectura` rechaza un medidor inactivo (error 50001).
- **Precondición:** seed recargado; servidor levantado. Se crea un comercio de prueba (id 3) con un establecimiento (id 4), un medidor (id 5), una factura y una lectura.
- **Pasos:**
  1. Crear con la API un comercio, un establecimiento con presupuesto 800.000 y un medidor `CP12-MED`; registrar la factura `H-1` (5.000 PYG, 2027-05) y la lectura de 10 kWh del 2027-05-01.
  2. `DELETE /api/establecimientos/4` (baja lógica).
  3. `G /api/establecimientos?comercio_id=3` (listado por defecto).
  4. Intentar una factura nueva, un presupuesto (`PUT /api/presupuestos`) y una lectura nueva sobre el establecimiento 4.
  5. Consultar el historial: `G /api/facturas?establecimiento_id=4` y `G /api/lecturas?medidor_id=5`.
  6. Medidor inactivo en la base: `UPDATE dbo.Medidor SET activo = 0 WHERE id = 4`, `EXEC dbo.sp_registrar_lectura @medidor_id=4, @fecha='2026-11-02', @valor_kwh=7000` dentro de `TRY/CATCH`, y restaurar `activo = 1`.
- **Datos de entrada:** los indicados en cada paso.
- **Resultado esperado:** la baja devuelve `activo = false`; el listado por defecto queda vacío; los tres registros nuevos se rechazan con HTTP 400 `validacion`; el historial muestra 1 factura (`H-1`) y 1 lectura. El procedimiento rechaza el medidor inactivo con el error 50001 y no agrega lecturas (el medidor 4 sigue con 7 lecturas); el medidor queda restaurado como activo.
- **Resultado obtenido:** baja: `"activo":false [HTTP 200]`; listado por defecto `[] [HTTP 200]`. Factura nueva: `{"error":"validacion","mensaje":"El establecimiento indicado está inactivo y no admite nuevos registros."} [HTTP 400]`. Presupuesto: el mismo error 400. Lectura nueva: `{"error":"validacion","mensaje":"El medidor pertenece a un establecimiento inactivo y no admite nuevas lecturas."} [HTTP 400]`. Historial: la factura `H-1` (importe 5000) y la lectura del 2027-05-01 (10 kWh) siguen consultables. Procedimiento: `50001 El medidor indicado no existe o está inactivo.`; luego el medidor 4 queda con `activo = 1` y 7 lecturas.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp12_establecimiento_desactivado` (incluye la restauración del medidor en un bloque `finally`).

### CP-13: Comparación entre dos sucursales

- **ID:** CP-13
- **Requisito:** RF-07 (comparación entre sucursales de un mismo comercio con variación absoluta y porcentual).
- **Precondición:** seed recargado; Comercio Demo A (id 1) tiene dos sucursales activas.
- **Pasos:**
  1. `G /api/analisis/comparar?tipo=sucursales&comercio_id=1&periodo=2026-08`.
  2. `G /api/analisis/comparar?tipo=sucursales&comercio_id=1&periodo=2026-09`.
  3. `EXEC dbo.sp_comparar_sucursales @comercio_id = 1, @periodo = '2026-08'` para contrastar la API con el procedimiento.
- **Datos de entrada:** gasto de Casa Central: 1.100.098 (2026-07), 1.299.997 (2026-08), 1.150.182 (2026-09); de Sucursal Norte: 640.200, 800.032 y 790.015.
- **Resultado esperado:** 2026-08: Casa Central 1.299.997 − 1.100.098 = +199.899; 199.899 / 1.100.098 × 100 = 18,17 %. Norte 800.032 − 640.200 = +159.832; 159.832 / 640.200 × 100 = 24,97 %. Consumo de 2026-08: Casa Central 2.865 + 120 = 2.985 kWh; Norte 8.086 − 6.249 = 1.837 kWh. 2026-09: Casa Central 1.150.182 − 1.299.997 = −149.815; −149.815 / 1.299.997 × 100 = −11,52 % (−11,524 redondeado a 2 decimales). Norte 790.015 − 800.032 = −10.017; −10.017 / 800.032 × 100 = −1,25 % (−1,252). Consumo de 2026-09: Casa Central 2.311 + 330 = 2.641 kWh; Norte 9.900 − 8.086 = 1.814 kWh.
- **Resultado obtenido:** (ejecutado el 2026-11-24) 2026-08: Casa Central `gasto_periodo 1299997, gasto_anterior 1100098, variacion_abs 199899, variacion_pct 18.17, consumo_kwh 2985.0`; Norte `800032, 640200, 159832, 24.97, 1837.0`. 2026-09: Casa Central `1150182, 1299997, -149815, -11.52, 2641.0`; Norte `790015, 800032, -10017, -1.25, 1814.0`. El procedimiento devolvió los mismos valores que la API para 2026-08.
- **Estado:** Aprobado.
- **Evidencia:** pasos anteriores; prueba automatizada `test_cp13_comparacion_entre_sucursales`.

### CP-14: Los totales del gráfico de gasto mensual coinciden con `vw_gasto_mensual`

- **ID:** CP-14
- **Requisito:** RF-10 (gráficos renderizados con datos reales de la base).
- **Precondición:** seed recargado; servidor levantado; navegador con acceso a internet (en la ejecución del 2026-11-17 Chart.js se cargaba desde CDN; hoy es copia local).
- **Pasos:**
  1. Abrir `http://localhost:5000/#/tablero`.
  2. Seleccionar el comercio "Comercio Demo A" y el establecimiento "Demo A - Casa Central" (selección por defecto de la pantalla).
  3. Leer desde la página los datos del gráfico de barras con JavaScript: `Chart.getChart(canvas).data` de cada `canvas`.
  4. `SELECT periodo, gasto_total FROM dbo.vw_gasto_mensual WHERE establecimiento_id = 1 ORDER BY periodo`.
  5. Contrastar con `G /api/analisis/consumo?establecimiento_id=1&desde=2026-05&hasta=2026-10`.
- **Datos de entrada:** facturas de Casa Central del seed.
- **Resultado esperado:** importes de las facturas por mes: 2026-05 = 999.931; 2026-06 = 1.050.015; 2026-07 = 1.100.098; 2026-08 = 1.299.997; 2026-09 = 1.150.182; 2026-10 = 1.179.797 PYG. El gráfico de barras debe mostrar esos seis valores en ese orden, igual que la vista y la API. El gráfico de líneas debe mostrar el consumo mensual 2.296, 2.411, 2.526, 2.985, 2.641 y 2.709 kWh (1.996 + 300; 2.091 + 320; 2.196 + 330; 2.865 + 120; 2.311 + 330; 2.369 + 340).
- **Resultado obtenido:** (ejecutado el 2026-11-24 con el seed de importes por tarifa, leyendo `Chart.getChart(canvas).data` en el navegador integrado) gráfico de barras (`type = bar`, dataset "Gasto (Gs.)"): etiquetas `May 2026` a `Oct 2026`, datos `[999931, 1050015, 1100098, 1299997, 1150182, 1179797]`. Gráfico de líneas (`type = line`): dataset "Consumo medido (lecturas)" con datos `[2296, 2411, 2526, 2985, 2641, 2709]` y dataset "kWh facturados" con `[2296, 2411, 2526, 2985, 2641, null]` (la factura de 2026-10 no informa kWh). La vista `vw_gasto_mensual` devolvió `999931, 1050015, 1100098, 1299997, 1150182, 1179797` y la API `[('2026-05', 999931), ..., ('2026-10', 1179797)]`, es decir los mismos valores de las barras.
- **Estado:** Aprobado.
- **Evidencia:** lectura del objeto Chart.js en el navegador integrado (2026-11-17, repetida el 2026-11-24 con el seed actual); prueba automatizada `test_cp14_totales_del_grafico_coinciden_con_la_vista` (API frente a la vista y a la suma manual). La captura de pantalla no se guardó en `docs/evidencias/`.

### CP-15: Inicio de sesión con código de verificación

- **ID:** CP-15
- **Requisito:** seguridad del acceso (ADR-005, adenda 2026-11-23; ADR-004, `GET /api/sesion/desafio`). No corresponde a un RF.
- **Tipo:** manual (interfaz y API).
- **Precondición:** inicio de sesión activo (versión publicada, o ejecución local con `APP_USUARIO`, `APP_CLAVE_HASH`, `SECRET_KEY` y `LOGIN_REQUERIDO=1` definidos en la terminal); usuario y contraseña de prueba conocidos.
- **Pasos:**
  1. Abrir la aplicación y comprobar que la pantalla de ingreso muestra usuario, contraseña, una imagen con cinco dígitos, el botón "Otro código" y el campo "Código de verificación".
  2. Escribir usuario y contraseña correctos y un código incorrecto; presionar ingresar.
  3. Presionar "Otro código" y comprobar que la imagen cambia.
  4. Escribir usuario y contraseña correctos y los cinco dígitos que muestra la imagen vigente; presionar ingresar.
- **Datos de entrada:** credenciales de prueba; códigos leídos de la imagen.
- **Resultado esperado:** en el paso 2, mensaje de error del código de verificación, campo del código vacío e imagen nueva, sin iniciar sesión. En el paso 3, una imagen distinta. En el paso 4, ingreso correcto a la aplicación. Si el código se deja más de 5 minutos o se reutiliza, el sistema lo rechaza.
- **Resultado obtenido:** Código incorrecto: mensaje de error, campo vacío e imagen nueva (verificado 2026-11-23). Ingreso con código correcto: cubierto por pruebas automáticas; pendiente de verificar manualmente por el equipo.
- **Estado:** Parcial (no se marca como aprobado completo hasta que el equipo verifique el ingreso con código correcto en la versión publicada).
- **Evidencia:** 13 pruebas automáticas en `tests/api/test_sesion.py` (código incorrecto, vencido, de un solo uso, reemplazo por un desafío nuevo, campo trampa, límite de intentos); revisión en el navegador del 2026-11-23, también a 375 px de ancho.

### CP-16: Un dueño solo ve su comercio

- **ID:** CP-16
- **Requisito:** control de acceso por comercio (ADR-006, ADR-004 adenda de usuarios). No corresponde a un RF.
- **Tipo:** manual (interfaz y API).
- **Precondición:** inicio de sesión activo; datos de demostración cargados (Comercio Demo A y Comercio Demo B); el administrador creó un usuario con rol dueño del Comercio Demo A mediante `POST /api/usuarios`.
- **Pasos:**
  1. Iniciar sesión con el usuario dueño del Comercio Demo A.
  2. Observar la barra superior y el menú.
  3. Intentar abrir la ruta `#usuarios`.
  4. Recorrer las 10 pantallas de la aplicación y revisar si aparece algún dato del Comercio Demo B.
  5. Pedir `GET /api/usuarios` y comprobar que la lista del administrador no expone `clave_hash`.
- **Datos de entrada:** usuario dueño creado para la prueba (la contraseña no se registra en este documento).
- **Resultado esperado:** la barra muestra "usuario · Comercio Demo A"; el menú no incluye Usuarios y la ruta `#usuarios` devuelve a Inicio; ninguna de las 10 pantallas muestra datos del Comercio Demo B; la lista de usuarios no contiene `clave_hash`; sin errores de consola.
- **Resultado obtenido:** coincide con lo esperado en todos los puntos (verificado por el equipo el 2026-11-23). La lista de usuarios no expone `clave_hash`.
- **Estado:** Aprobado.
- **Evidencia:** revisión en el navegador del 2026-11-23; pruebas automáticas de acceso cruzado entre dos comercios en `tests/api/test_usuarios.py`; casos 16a a 16h de `scripts/verificar_bd.sql` sobre la tabla `Usuario`. No se guardaron capturas en `docs/evidencias/`.

### CP-17: Presupuesto base desde Presupuestos

- **ID:** CP-17
- **Requisito:** RF-08 (presupuesto mensual por defecto del establecimiento, editable desde la pantalla).
- **Tipo:** manual (interfaz y API).
- **Precondición:** aplicación en ejecución con datos de demostración; un establecimiento sin presupuesto base o con uno que se pueda reemplazar.
- **Pasos:**
  1. Entrar a Presupuestos, elegir el establecimiento y, en "Presupuesto base del establecimiento", escribir 1.500.000 y presionar "Guardar presupuesto base".
  2. En la sección "Presupuesto de un mes en particular", elegir un período que no tenga presupuesto propio y leer el presupuesto vigente.
  3. Presionar "Quitar presupuesto base" y volver a leer el presupuesto vigente de ese período.
- **Datos de entrada:** monto 1.500.000 Gs. (valor de prueba).
- **Resultado esperado:** tras el paso 1, el presupuesto vigente del período es 1.500.000 con origen "defecto"; tras el paso 3, el período queda sin presupuesto.
- **Resultado obtenido:** coincide con lo esperado (verificado por el equipo el 2026-11-23): al guardar, vigente 1.500.000 con origen "defecto"; al quitar, sin presupuesto. La pantalla usa `PUT /api/establecimientos/{id}` con `presupuesto_mensual`.
- **Estado:** Aprobado.
- **Evidencia:** revisión en el navegador del 2026-11-23. No se guardó captura en `docs/evidencias/`.

---

## 7. Limitaciones

- La apertura del CSV en una hoja de cálculo real (CP-09) no se ejecutó por falta de Excel en el equipo de pruebas; se verificó con un analizador CSV estándar.
- Los casos se ejecutaron con datos de demostración ficticios; no constituyen datos reales ni estadísticas.
- CP-14 se verificó en un solo navegador; la comparación visual con diferentes tamaños de pantalla no forma parte de este caso.
- CP-16 y CP-17 son manuales y se ejecutaron una vez, sin capturas guardadas; las pruebas automáticas de `tests/api/test_usuarios.py` cubren además los casos de borde del control de acceso.
- CP-15 es manual y parcial: el ingreso con código correcto en la versión publicada no se verificó a mano. El antibot es una barrera contra automatizaciones simples y no tiene alternativa para personas con baja visión.
