# Matriz de trazabilidad

Relaciona cada requisito funcional (requisitos del proyecto) con los objetos de base de datos, los endpoints (§9), la interfaz y los casos de prueba que lo cubren. La mantiene el equipo; se actualiza al aprobar cada entrega (plan de trabajo).

**Leyenda de estado:** `Definido` (contrato fijado, sin implementar) · `BD lista` (capa de base de datos implementada y verificada; falta backend e interfaz) · `API lista` (base y API implementadas y con pruebas automáticas; falta interfaz) · `Implementado` · `Probado` · `Pendiente` (ver `docs/pendientes.md`).

Los nombres, parámetros y columnas de vistas, funciones y procedimientos son contrato y están definidos en `docs/decisiones/ADR-003-calculos-y-contratos-bd.md`.

Última actualización: 2026-11-23 (objetos de base de datos adicionales, usuarios por comercio, presupuesto base y nuevos conteos).

---

## 1. Requisitos → implementación → pruebas

| RF | Requisito (resumen) | Tablas / restricciones (`db/02_tables.sql`) | Vistas y procedimientos | Endpoints | Interfaz | Casos de prueba | Estado |
|---|---|---|---|---|---|---|---|
| RF-01 | CRUD de comercios y establecimientos; baja lógica | `Comercio`, `Establecimiento`, `FK_Establecimiento_Comercio`, `activo` | — | `/comercios`, `/comercios/{id}`, `/establecimientos`, `/establecimientos/{id}` | Pantalla de comercios y establecimientos | CP-12 | Probado |
| RF-02 | Medidores con código único, siempre asociados a un establecimiento | `Medidor`, `FK_Medidor_Establecimiento`, `UQ_Medidor_codigo` | — | `/medidores` | Pantalla de medidores | CP-11 | Probado |
| RF-03 | Lecturas sin fecha repetida; lectura decreciente rechazada salvo reinicio | `Lectura`, `UQ_Lectura_medidor_fecha`, `CK_Lectura_valor`, `es_reinicio` | `sp_registrar_lectura` | `/lecturas` | Formulario de lecturas | CP-01, CP-02, CP-03 | Probado |
| RF-04 | Facturas con número único por establecimiento e importe > 0 | `Factura`, `UQ_Factura_establecimiento_numero`, `CK_Factura_importe`, `CK_Factura_periodo`, `FK_Factura_Medidor` (compuesta) | — | `/facturas`, `/facturas/{id}` (PUT, DELETE) | Formulario de facturas; botones Editar y Eliminar | CP-10; `test_factura_editar`, `test_factura_eliminar`, `test_factura_editar_recalcula_alertas` | Probado |
| RF-05 | Consumo entre lecturas consecutivas y costo estimado | `Lectura` | `vw_consumo_lectura`, `vw_costo_estimado_mensual` | `/analisis/consumo` | Tablero | CP-03, CP-04 | Probado |
| RF-06 | Importes y consumos agrupados por mes | `Factura.periodo`, `Lectura.fecha` | `vw_consumo_mensual`, `vw_gasto_mensual` | `/analisis/consumo` | Tablero | CP-05 | Probado |
| RF-07 | Comparación entre períodos y entre sucursales de un comercio | `Establecimiento.comercio_id` | `sp_comparar_periodos`, `sp_comparar_sucursales` | `/analisis/comparar` | Vista comparativa | CP-13 | Probado |
| RF-08 | Presupuesto mensual y umbral de aumento (20 % por defecto) | `Presupuesto`, `Establecimiento.presupuesto_mensual`, `DF_Establecimiento_umbral`, `CK_Establecimiento_umbral` | — | `/presupuestos`, `/establecimientos/{id}` | Pantalla de presupuestos (sección "Presupuesto base del establecimiento" y sección por período) | CP-06, CP-08, CP-17 | Probado |
| RF-09 | Alertas por presupuesto o umbral, sin duplicados | `Alerta`, `UQ_Alerta_establecimiento_periodo_tipo`, `CK_Alerta_tipo` | `sp_calcular_alertas`, `fn_presupuesto_vigente` | `/analisis/alertas/calcular`, `/alertas` | Panel de alertas | CP-06, CP-07, CP-08 | Probado |
| RF-10 | Gráficos de barras (gasto) y líneas (consumo) | — | Usa `vw_gasto_mensual`, `vw_consumo_mensual` | `/analisis/consumo`, `/analisis/comparar` | Tablero con Chart.js (ADR-001) | CP-14 | Probado |
| RF-11 | Reporte consolidado imprimible y CSV | — | `sp_reporte_consolidado` | `/reportes/csv` | Vista imprimible | CP-09 | Probado |

### Requisitos adicionales (no son RF)

| Tema | Tablas / restricciones | Endpoints | Interfaz | Archivos | Pruebas | Estado |
|---|---|---|---|---|---|---|
| Usuarios por comercio y roles (ADR-006) | `Usuario` (`db/02_tables.sql`; `comercio_id` NULL para ADMIN, obligatorio para DUENO) | `/usuarios` (solo ADMIN), `/sesion` con `rol`, `comercio_id` y `comercio_nombre`; control por comercio en todas las rutas | Pantalla Usuarios (`app/frontend/js/pantallas/usuarios.js`, solo ADMIN), `js/sesion.js`, barra superior con usuario y comercio, Comercios restringido para el dueño | `app/backend/acceso.py`, `app/backend/rutas/usuarios.py`, `app/backend/seguridad.py` | `tests/api/test_usuarios.py`; `scripts/verificar_bd.sql`, casos 16a a 16h; CP-16 (manual) | Probado |
| Presupuesto base editable desde Presupuestos (RF-08) | `Establecimiento.presupuesto_mensual` | `PUT /establecimientos/{id}` (campo `presupuesto_mensual`), `GET /presupuestos` | Sección "Presupuesto base del establecimiento" de `app/frontend/js/pantallas/presupuestos.js` | `app/frontend/js/pantallas/presupuestos.js` | CP-17 (manual) | Probado |

---

## 2. Casos de prueba mínimos (plan de pruebas y validación)

Los catorce casos obligatorios (CP-01 a CP-14), documentados y ejecutados en `docs/pruebas/casos_de_prueba.md` y automatizados en `tests/casos/`. Se registran con precondición, pasos, resultado esperado calculado a mano, resultado obtenido y estado.

| ID | Caso | RF |
|---|---|---|
| CP-01 | Lectura con fecha duplicada para el mismo medidor es rechazada | RF-03 |
| CP-02 | Lectura menor a la anterior (sin reinicio) es rechazada | RF-03 |
| CP-03 | Reinicio de medidor: el consumo es el valor acumulado de la lectura | RF-03, RF-05 |
| CP-04 | Cálculo de consumo entre dos lecturas consecutivas | RF-05 |
| CP-05 | Total mensual de facturas coincide con la suma manual | RF-06 |
| CP-06 | Gasto que supera el presupuesto vigente genera alerta `PRESUPUESTO` | RF-08, RF-09 |
| CP-07 | Ejecutar dos veces el cálculo de alertas no duplica la alerta | RF-09 |
| CP-08 | Aumento mayor al umbral respecto del mes anterior genera alerta `UMBRAL` | RF-08, RF-09 |
| CP-09 | Exportación CSV abre correctamente en una hoja de cálculo | RF-11 |
| CP-10 | Factura con número repetido en el mismo establecimiento es rechazada | RF-04 |

**Casos adicionales obligatorios** (confirmados por el usuario el 2026-11-17): cubren RF-01, RF-02, RF-07 y RF-10, que los diez casos mínimos no cubrían. Total: 14 casos.

| ID | Caso | RF |
|---|---|---|
| CP-11 | Medidor sin establecimiento o con código duplicado es rechazado | RF-02 |
| CP-12 | Establecimiento desactivado no aparece en nuevos registros y conserva su historial | RF-01 |
| CP-13 | Comparación entre dos sucursales muestra variación absoluta y porcentual correctas | RF-07 |
| CP-14 | El gráfico de gasto mensual muestra los mismos totales que `vw_gasto_mensual` | RF-10 |

**Casos manuales adicionales** (no obligatorios; documentados en `docs/pruebas/casos_de_prueba.md`):

| ID | Caso | Requisito |
|---|---|---|
| CP-15 | Inicio de sesión con código de verificación (parcial) | Seguridad (ADR-005) |
| CP-16 | Un dueño solo ve su comercio | Seguridad (ADR-006) |
| CP-17 | Presupuesto base desde Presupuestos | RF-08 |

Total documentado: 17 casos; 16 aprobados y CP-15 parcial.

---

## 3. Verificaciones ya realizadas

Nota sobre las cifras: las filas fechadas del 2026-11-17 al 2026-11-23 citan importes y lecturas del seed anterior (importes redondos, por ejemplo Casa Central 2026-08 = 1.300.000 PYG). Desde el 2026-11-24 `db/06_seed_demo.sql` calcula cada importe como kWh x tarifa residencial de la ANDE del rango (tarifas informadas por el equipo; datos ficticios, supuesto de la demostración). Las cifras vigentes están en la fila del 2026-11-24 y en `docs/pruebas/casos_de_prueba.md`; las filas anteriores se conservan como registro de lo que se verificó en su fecha.

| Fecha | Artefacto | Verificación | Resultado |
|---|---|---|---|
| 2026-11-17 | `db/02_tables.sql` | Ejecutado dos veces seguidas con `sqlcmd` sobre SQL Server 2022 (base temporal) | Sin errores |
| 2026-11-17 | `db/02_tables.sql` | 16 inserciones inválidas (fecha duplicada, valor negativo, FK inexistente, código duplicado, número de factura repetido, importe cero, período `2026-13` y mal formado, medidor de otro establecimiento, presupuesto duplicado y en cero, alerta duplicada y de tipo inválido, establecimiento sin comercio, umbral cero, presupuesto negativo) | Las 16 rechazadas; inserciones válidas aceptadas; umbral por defecto = 20 |
| 2026-11-17 | `db/01` a `db/06` | Ejecutados por el equipo dos veces seguidas desde cero con el comando de la sección de comandos del proyecto | Código de salida 0 en ambas pasadas |
| 2026-11-17 | `scripts/verificar_bd.sql` | 46 comprobaciones con valores esperados calculados a mano (consumo, reinicio, gasto mensual, costo estimado D-1, alertas e idempotencia, códigos 50001–50004, 50010–50012, comparaciones, funciones, reporte) | 46 PASA, 0 FALLA |
| 2026-11-17 | Alertas del seed | Recalculadas a mano por el equipo a partir de facturas y presupuestos consultados directamente en la base | Coinciden las 4 alertas; sin alertas en los casos límite (+18,18 %, +15,79 %, 490.000 ≤ 500.000) |
| 2026-11-17 | API (`app/backend/`) | `pytest tests/api`: 33 pruebas de integración contra la base real (CRUD, bajas lógicas, errores 400/404/409, lecturas, facturas, presupuestos, análisis, alertas idempotentes, CSV, establecimiento inactivo) | 33 passed |
| 2026-11-17 | API por HTTP | Servidor real levantado por el equipo; `/api/salud`, comparación de sucursales, consumo y costo estimado, presupuesto `defecto`, CSV con BOM y separador `;` | Valores iguales a los calculados a mano (1.240 kWh, 1.159.350 PYG, +18,18 %) |
| 2026-11-17 | Interfaz (`app/frontend/`) | Revisión del equipo en el navegador: 9 pantallas sin errores de JavaScript; tablero (Oct 2026: Gs. 1.180.000, +2,61 %, presupuesto por defecto Gs. 1.200.000) con 2 gráficos; lectura decreciente muestra el mensaje de la API junto al formulario; comparación de sucursales Ago 2026 (+18,18 % y +25,00 %); reporte Ago–Sep 2026 con 6 filas, CSV 200 con BOM y estilos de impresión; 375 px sin desborde horizontal | Correcto; valores iguales a los calculados a mano |
| 2026-11-17 | Casos CP-01 a CP-14 | `pytest tests/casos tests/api` re-ejecutado por el equipo; esperados de CP-05, CP-08 y CP-13 recalculados a mano (6.780.000 PYG; 15,79 %; −11,54 %) | 47 passed; 14 casos Aprobados (CP-09 sin apertura en Excel) |
| 2026-11-17 | Documentación de cierre | Revisión del equipo de `docs/documento_tecnico.md`, `docs/manual_usuario.md` y `docs/formulario_proyecto/`: cifras contra trazabilidad y casos de prueba, mensajes de error del manual contra el código, búsqueda de afirmaciones prohibidas (§10) y de cédulas, matrículas y contraseñas en todo el repositorio | Sin hallazgos tras corregir 2 errores (cantidad de preguntas de la encuesta; nota errónea sobre §9) |
| 2026-11-17 | Preparación del despliegue (ADR-005) | `pytest tests` re-ejecutado por el equipo (incluye `tests/api/test_sesion.py`); revisión de `seguridad.py`, `Dockerfile`, `render.yaml`, `.dockerignore`; SHA-256 de Chart.js local; búsqueda de secretos | 63 passed; sin secretos en el repositorio. Imagen Docker y conexión a Azure SQL **no verificadas** (sin Docker ni cuenta de Azure) |
| 2026-11-18 | Despliegue `https://gastos-energeticos.onrender.com/` | Comprobación sin sesión: salud, 401 en `/api/*`, credenciales erróneas 401, encabezados de seguridad, hash de Chart.js; base de Azure pausada: primera consulta 503 y siguiente 200. Se agregan reintentos de conexión y 503 `bd_no_disponible` (ADR-005); `pytest tests`: 66 pruebas | Correcto; flujo con sesión iniciada no verificado por el equipo (lo comprueba el equipo) |
| 2026-11-18 | Cierre: `db/01` a `db/06` dos veces seguidas desde cero; `scripts/verificar_bd.sql`; `pytest tests -q` (también en un entorno Python nuevo desde `requirements.txt`); recorrido manual por API e interfaz (registro de comercio, establecimiento, medidor y dos lecturas con consumo de 350 kWh; lectura decreciente 409; factura repetida rechazada; alerta PRESUPUESTO generada y no duplicada; CSV con `;`; 9 pantallas sin errores) | Verificado por el equipo | Scripts sin error en ambas pasadas; 46 comprobaciones, 0 fallas; 70 pruebas aprobadas; recorrido correcto |
| 2026-11-23 | `db/01` a `db/07` dos veces seguidas desde cero; `scripts/verificar_bd.sql`; `pytest tests -q` | Verificado por el equipo | Scripts sin error en ambas pasadas; 74 comprobaciones, 0 fallas (antes 46); 71 pruebas aprobadas (antes 70) |
| 2026-11-23 | Verificación antibot del inicio de sesión (ADR-005, adenda) | `pytest tests -q` por el equipo; revisión en el navegador (código incorrecto: mensaje, campo vacío e imagen nueva; también a 375 px) | 84 pruebas aprobadas (antes 71; 13 nuevas en `tests/api/test_sesion.py`); ingreso con código correcto pendiente de verificación manual (CP-15 parcial) |
| 2026-11-23 | Usuarios por comercio (ADR-006) y presupuesto base: `db/01` a `db/07` dos veces seguidas desde cero; `scripts/verificar_bd.sql`; `pytest tests -q`; revisión en el navegador con un dueño del Comercio Demo A (barra "usuario · Comercio Demo A", sin menú Usuarios, `#usuarios` vuelve a Inicio, ningún dato del Comercio Demo B en las 10 pantallas, sin errores de consola); presupuesto base 1.500.000 guardado y quitado | Verificado por el equipo | Scripts sin error en ambas pasadas; 82 comprobaciones, 0 fallas (antes 74); 121 pruebas aprobadas (antes 84; 37 nuevas); CP-16 y CP-17 aprobados |
| 2026-11-23 | `scripts/backup_bd.sql` y `scripts/restaurar_bd.sql` | Backup, restauración y verificación posterior | Sin fallas |
| 2026-11-24 | Seed con importes por tarifa: `db/06_seed_demo.sql` recargado; `scripts/verificar_bd.sql` y `pytest tests -q` con los esperados recalculados a mano (por ejemplo Casa Central 2026-08: 199.899 / 1.100.098 = +18,17 %; Sucursal Norte: 159.832 / 640.200 = +24,97 %; Local Único: 41.221 / 398.644 = +10,34 %; suma de Casa Central 6.780.020 PYG; costo estimado de Casa Central 2026-10 = 2.709 x 1.150.182 / 2.641 = 1.179.797 PYG; costo estimado de Local Único 2026-07 con desempate por fecha de emisión = 966 x 180.104 / 446 = 390.091 PYG); lectura del tablero y de los dos gráficos en el navegador integrado (Oct 2026: Gs. 1.179.797, +2,57 %, presupuesto por defecto Gs. 1.200.000) | Ejecutado el 2026-11-24 | 82 comprobaciones, 0 fallas (mismo número que antes); 121 pruebas aprobadas; las mismas 4 alertas del seed; los casos CP-02, CP-04, CP-05, CP-06, CP-08, CP-09, CP-13 y CP-14 se volvieron a ejecutar con las cifras nuevas (ver `docs/pruebas/casos_de_prueba.md`) |

### 3.0 Verificación antibot del inicio de sesión (2026-11-23)

No corresponde a un RF: protege el acceso de la versión publicada (ADR-005, adenda del 2026-11-23).

| Elemento | Archivo | Prueba |
|---|---|---|
| Generación del código y del SVG, HMAC con vencimiento y un solo uso | `app/backend/captcha.py` | `tests/api/test_sesion.py` (13 pruebas nuevas) |
| `GET /api/sesion/desafio`, campos `captcha` y `sitio_web`, errores `captcha_invalido` y `verificacion_fallida` | `app/backend/seguridad.py`; contrato en `docs/decisiones/ADR-004-contrato-api.md` | `tests/api/test_sesion.py`; CP-15 (manual, parcial) |
| Imagen, botón "Otro código" y campo del código en la pantalla de ingreso | `app/frontend/` | CP-15 (manual, parcial) |

### 3.1 Objetos de base de datos adicionales (2026-11-23)

No corresponden a un RF nuevo: cubren los contenidos de base de datos exigidos por la cátedra (ver `docs/documento_tecnico.md` §5.5 a §5.7).

| Objeto | Archivo | Prueba |
|---|---|---|
| `dbo.fn_resumen_mensual` (función con valor de tabla en línea) | `db/05_procedures.sql` | `scripts/verificar_bd.sql`, caso 12 |
| Esquema `auditoria` y tabla `auditoria.FacturaCambio` | `db/07_auditoria.sql` | `scripts/verificar_bd.sql`, caso 13 |
| Trigger `dbo.tr_Factura_auditoria` (`AFTER UPDATE, DELETE`) | `db/07_auditoria.sql` | `scripts/verificar_bd.sql`, caso 14; `tests/api`, `test_auditoria_factura` |
| `dbo.sp_calcular_alertas_todos` (cursor `LOCAL FAST_FORWARD`) | `db/05_procedures.sql` | `scripts/verificar_bd.sql`, caso 15 |
| Backup y restauración | `scripts/backup_bd.sql`, `scripts/restaurar_bd.sql` | Ejecución verificada por el equipo el 2026-11-23 |

---

## 4. Decisiones resueltas

| ID | Tema | Resolución | Afecta |
|---|---|---|---|
| D-1 | Costo estimado por período | Consumo del período × precio medio por kWh de la factura más reciente con kWh facturados (ADR-003 §1) | RF-05 |
| D-2 | Mes al que se asigna el consumo | Mes de la lectura posterior (ADR-003 §1) | RF-05, RF-06 |
