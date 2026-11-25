# Documento técnico

**Proyecto:** Sistema de gestión y análisis de gastos energéticos para pequeños comercios.
**Asignatura:** Base de Datos II, carrera Ingeniería en Informática, UNIDA Paraguay.
**Estado del documento:** describe únicamente lo construido y probado a la fecha de las pruebas registradas (2026-11-17; las cifras que dependen de los datos de demostración se verificaron de nuevo el 2026-11-24). Las pruebas se ejecutaron con datos de demostración ficticios.

**Equipo:** Gabriel López (coordinación y documentación), William Ortola (base de datos y consultas SQL), Víctor Rodas (diseño de interfaz y reportes), Facundo Mármol (desarrollo y pruebas) e Isaías Rojas (análisis y documentación).

---

## 1. Introducción

### 1.1 Propósito

El sistema es un prototipo de aplicación web con base de datos relacional que facilita a un pequeño comercio organizar sus facturas y lecturas de medidor eléctrico, observar el gasto y el consumo por mes, comparar períodos y sucursales, y recibir alertas cuando el gasto supera un presupuesto o crece más que un umbral. Los datos se ingresan manualmente.

Este documento está dirigido al docente y a quien mantenga el sistema.

### 1.2 Alcance

El sistema implementa los siguientes requisitos funcionales (requisitos del proyecto; la trazabilidad completa está en `docs/trazabilidad.md`):

| ID | Requisito | Dónde se resuelve |
|---|---|---|
| RF-01 | Comercios y establecimientos con alta, edición y baja lógica | Tablas `Comercio`, `Establecimiento`; rutas `/api/comercios`, `/api/establecimientos` |
| RF-02 | Medidores con código único asociados a un establecimiento | Tabla `Medidor`; ruta `/api/medidores` |
| RF-03 | Lecturas sin fecha repetida; lectura decreciente rechazada salvo reinicio | `sp_registrar_lectura`; ruta `/api/lecturas` |
| RF-04 | Facturas con número único por establecimiento e importe mayor que cero | Tabla `Factura`; ruta `/api/facturas` |
| RF-05 | Consumo entre lecturas consecutivas y costo estimado | `vw_consumo_lectura`, `vw_costo_estimado_mensual` |
| RF-06 | Importes y consumos agrupados por mes | `vw_gasto_mensual`, `vw_consumo_mensual` |
| RF-07 | Comparación entre períodos y entre sucursales de un comercio | `sp_comparar_periodos`, `sp_comparar_sucursales` |
| RF-08 | Presupuesto mensual y umbral de aumento (20 % por defecto) | `Presupuesto`, `Establecimiento.presupuesto_mensual`, `umbral_pct_aumento` |
| RF-09 | Alertas por presupuesto o umbral, sin duplicados | `sp_calcular_alertas`, tabla `Alerta` |
| RF-10 | Gráficos de barras (gasto) y de líneas (consumo) | Pantalla Tablero con Chart.js |
| RF-11 | Reporte consolidado imprimible y exportable en CSV | `sp_reporte_consolidado`, `/api/reportes/csv` |

### 1.3 Fuera de alcance

Conforme al alcance del proyecto, no se implementan: sensores, medidores inteligentes ni integración automática con la distribuidora eléctrica; lectura automática de facturas (OCR) ni facturación electrónica; predicciones o modelos de aprendizaje automático; aplicación móvil nativa (la interfaz es web y se adapta a pantallas pequeñas); multiempresa con facturación, planes o pagos.

El sistema no pretende ser la primera herramienta de su tipo. Su diferenciación (comparación entre sucursales y control por presupuesto, orientado a pequeños comercios) debe validarse con usuarios y con una revisión de soluciones existentes; esa validación no se realizó (sección 11).

---

## 2. Arquitectura

### 2.1 Vista general

```mermaid
flowchart LR
    N["Navegador<br/>HTML, CSS, JavaScript<br/>Chart.js 4.4.1 (copia local)"]
    F["Flask (Python)<br/>app/backend<br/>API JSON y archivos estáticos"]
    S[("SQL Server 2022<br/>base GastosEnergeticos<br/>tablas, vistas, funciones y procedimientos")]
    N -- "HTTP: / y /api/*" --> F
    F -- "pyodbc + ODBC Driver 18<br/>consultas parametrizadas<br/>{CALL dbo.sp_x (?, ?)}" --> S
```

### 2.2 Responsabilidades por capa

| Capa | Ubicación | Responsabilidad |
|---|---|---|
| Base de datos | `db/` | Integridad (PK, FK, UNIQUE, CHECK), cálculo de consumo, agregaciones por período, comparaciones, alertas y reporte consolidado. |
| Backend | `app/backend/` | Validar la entrada y devolver mensajes claros, llamar a vistas y procedimientos con parámetros, traducir errores SQL a HTTP, generar el CSV y servir los archivos de la interfaz. |
| Interfaz | `app/frontend/` | Formularios de registro, tablero, gráficos, comparaciones, alertas y reportes; validación previa de campos en el navegador. |

### 2.3 Lógica de negocio en vistas y procedimientos (ADR-003)

Las reglas de cálculo (consumo, reinicio, período, costo estimado, presupuesto vigente, alertas, variación porcentual) viven en vistas, funciones y procedimientos almacenados, y Flask actúa como capa delgada que no reimplementa esas reglas (ADR-001 y ADR-004 §1). Los motivos son: una única definición de cada regla verificable directamente en SQL (`scripts/verificar_bd.sql`), la regla de lectura decreciente concentrada en un solo procedimiento (que es la única vía de inserción de lecturas del backend) y la mención explícita de procedimientos almacenados en los requisitos no funcionales (requisitos del proyecto). La regla de lectura decreciente no puede expresarse con un `CHECK` (no puede comparar filas), por eso toda lectura se inserta mediante `sp_registrar_lectura` y nunca con `INSERT` directo (modelo de datos).

### 2.4 Stack tecnológico

| Componente | Versión | Fuente |
|---|---|---|
| SQL Server | 2022 Developer Edition (RTM-CU26, 16.0.4265.3) | ADR-001; `docs/pruebas/casos_de_prueba.md` §2 |
| Python | 3.14 (3.14.6 en las pruebas) | ADR-001; `casos_de_prueba.md` §2 |
| Flask | 3.1.3 | `app/backend/requirements.txt` |
| pyodbc | 5.5.0 | `requirements.txt` |
| python-dotenv | 1.2.4 | `requirements.txt` |
| pytest | 9.2.0 | `requirements.txt` |
| ODBC Driver for SQL Server | 18 | ADR-001; `app/backend/.env.example` |
| Chart.js | 4.4.1, cargado desde `cdn.jsdelivr.net` | `app/frontend/index.html` |
| Frontend | HTML, CSS y JavaScript sin framework ni paso de compilación | ADR-001 |

Alternativas descartadas en ADR-001: Node.js con Express, Spring Boot, ASP.NET Core y frameworks de frontend (React, Vue), por requerir runtimes no instalados o más configuración que la necesaria para un prototipo de seis semanas.

---

## 3. Modelo de datos

### 3.1 Diagrama entidad-relación

Base de datos `GastosEnergeticos`. Importes en guaraníes (PYG) sin decimales; períodos como texto `AAAA-MM`. Este diagrama es el de `db/diagrama_er.md`.

```mermaid
erDiagram
    Comercio ||--o{ Establecimiento : "tiene"
    Comercio |o--o{ Usuario : "pertenece a (NULL para ADMIN)"
    Establecimiento ||--o{ Medidor : "tiene"
    Medidor ||--o{ Lectura : "registra"
    Establecimiento ||--o{ Factura : "recibe"
    Medidor |o--o{ Factura : "asociada a (opcional)"
    Establecimiento ||--o{ Presupuesto : "define"
    Establecimiento ||--o{ Alerta : "genera"
    Factura ||..o{ FacturaCambio : "historial (relación lógica, sin FK)"

    Comercio {
        int id PK
        nvarchar nombre
        bit activo
    }
    Usuario {
        int id PK
        varchar nombre_usuario UK
        varchar clave_hash "hash de werkzeug"
        varchar rol "ADMIN o DUENO"
        int comercio_id FK "NULL para ADMIN, obligatorio para DUENO"
        bit activo
        datetime2 creado_en
    }
    Establecimiento {
        int id PK
        int comercio_id FK
        nvarchar nombre
        nvarchar sucursal "NULL"
        decimal presupuesto_mensual "NULL, DECIMAL(14,0)"
        decimal umbral_pct_aumento "DEFAULT 20"
        bit activo
    }
    Medidor {
        int id PK
        int establecimiento_id FK
        varchar codigo UK
        nvarchar descripcion "NULL"
        bit activo
    }
    Lectura {
        int id PK
        int medidor_id FK "UK con fecha"
        date fecha "UK con medidor_id"
        decimal valor_kwh "DECIMAL(12,2)"
        bit es_reinicio
        nvarchar observacion "NULL"
    }
    Factura {
        int id PK
        int establecimiento_id FK "UK con numero"
        int medidor_id FK "NULL"
        varchar numero "UK con establecimiento_id"
        char periodo "AAAA-MM"
        date fecha_emision
        decimal importe "DECIMAL(14,0)"
        decimal kwh_facturados "NULL"
    }
    Presupuesto {
        int id PK
        int establecimiento_id FK "UK con periodo"
        char periodo "UK con establecimiento_id"
        decimal monto "DECIMAL(14,0)"
    }
    Alerta {
        int id PK
        int establecimiento_id FK "UK con periodo y tipo"
        char periodo "AAAA-MM"
        varchar tipo "PRESUPUESTO o UMBRAL"
        nvarchar mensaje "NULL"
        datetime2 generada_en
    }
    FacturaCambio {
        int id PK "esquema auditoria"
        varchar accion "UPDATE o DELETE"
        int factura_id "sin FK"
        int establecimiento_id
        varchar numero
        char periodo_anterior
        char periodo_nuevo
        decimal importe_anterior
        decimal importe_nuevo
        decimal kwh_anterior
        decimal kwh_nuevo
        nvarchar usuario "SUSER_SNAME()"
        datetime2 fecha "SYSDATETIME()"
    }
```

### 3.2 Tablas

El modelo tiene 8 tablas en `dbo` (`Comercio`, `Usuario`, `Establecimiento`, `Medidor`, `Lectura`, `Factura`, `Presupuesto`, `Alerta`) y una tabla de auditoría en el esquema `auditoria`.

| Tabla | Descripción | Campos principales |
|---|---|---|
| `Comercio` | Negocio que agrupa una o más sucursales. | `nombre` (obligatorio, no vacío), `activo` (por defecto 1). |
| `Usuario` | Usuario de la aplicación con rol (ADR-006). `ADMIN` ve todos los comercios; `DUENO` solo el suyo. El administrador definido por variables de entorno no tiene fila en esta tabla. | `nombre_usuario` (único, mínimo 3 caracteres), `clave_hash` (hash de werkzeug), `rol` (`ADMIN` o `DUENO`), `comercio_id` (NULL para ADMIN, obligatorio para DUENO), `activo`, `creado_en`. |
| `Establecimiento` | Sucursal o local de un comercio. | `comercio_id`, `nombre`, `sucursal` (opcional), `presupuesto_mensual` (por defecto del establecimiento, opcional, `DECIMAL(14,0)`), `umbral_pct_aumento` (`DECIMAL(5,2)`, por defecto 20), `activo`. |
| `Medidor` | Medidor eléctrico de un establecimiento. | `establecimiento_id`, `codigo` (`VARCHAR(30)`, único global), `descripcion`, `activo`. |
| `Lectura` | Valor acumulado del medidor en una fecha. | `medidor_id`, `fecha`, `valor_kwh` (`DECIMAL(12,2)`), `es_reinicio`, `observacion`. El consumo no se guarda: se calcula. |
| `Factura` | Factura eléctrica de un establecimiento. | `establecimiento_id`, `medidor_id` (opcional), `numero`, `periodo`, `fecha_emision`, `importe` (`DECIMAL(14,0)`), `kwh_facturados` (opcional). |
| `Presupuesto` | Presupuesto de un establecimiento para un período; prevalece sobre el valor por defecto. | `establecimiento_id`, `periodo`, `monto`. |
| `Alerta` | Alerta generada por `sp_calcular_alertas`. | `establecimiento_id`, `periodo`, `tipo` (`PRESUPUESTO` o `UMBRAL`), `mensaje`, `generada_en` (por defecto `SYSDATETIME()`). |
| `auditoria.FacturaCambio` | Historial de modificaciones y eliminaciones de facturas, en el esquema `auditoria`; lo llena el trigger `tr_Factura_auditoria`. Relación lógica con `Factura`, sin clave foránea. | Ver §5.5. |

### 3.3 Restricciones con nombre (`db/02_tables.sql`)

| Tipo | Restricciones |
|---|---|
| Clave primaria | `PK_Comercio`, `PK_Establecimiento`, `PK_Medidor`, `PK_Lectura`, `PK_Factura`, `PK_Presupuesto`, `PK_Alerta` |
| Clave foránea | `FK_Establecimiento_Comercio`, `FK_Medidor_Establecimiento`, `FK_Lectura_Medidor`, `FK_Factura_Establecimiento`, `FK_Factura_Medidor`, `FK_Presupuesto_Establecimiento`, `FK_Alerta_Establecimiento` |
| Único | `UQ_Medidor_codigo`, `UQ_Medidor_id_establecimiento`, `UQ_Lectura_medidor_fecha`, `UQ_Factura_establecimiento_numero`, `UQ_Presupuesto_establecimiento_periodo`, `UQ_Alerta_establecimiento_periodo_tipo` |
| Verificación | `CK_Comercio_nombre`, `CK_Establecimiento_nombre`, `CK_Establecimiento_presupuesto` (nulo o mayor que 0), `CK_Establecimiento_umbral` (mayor que 0), `CK_Medidor_codigo`, `CK_Lectura_valor` (mayor o igual a 0), `CK_Factura_numero`, `CK_Factura_periodo`, `CK_Factura_importe` (mayor que 0), `CK_Factura_kwh` (nulo o mayor o igual a 0), `CK_Presupuesto_periodo`, `CK_Presupuesto_monto` (mayor que 0), `CK_Alerta_periodo`, `CK_Alerta_tipo` |
| Por defecto | `DF_Comercio_activo`, `DF_Establecimiento_umbral` (20), `DF_Establecimiento_activo`, `DF_Medidor_activo`, `DF_Lectura_es_reinicio`, `DF_Alerta_generada_en` |

Observaciones:

- **Período `AAAA-MM`.** `CK_Factura_periodo`, `CK_Presupuesto_periodo` y `CK_Alerta_periodo` aplican el patrón `periodo LIKE '[12][0-9][0-9][0-9]-[01][0-9]'` y `RIGHT(periodo, 2) BETWEEN '01' AND '12'`.
- **FK compuesta de `Factura`.** `FK_Factura_Medidor` referencia `(medidor_id, establecimiento_id)` de `Medidor`, apoyada en `UQ_Medidor_id_establecimiento`. Si `medidor_id` es nulo no se evalúa; si no lo es, el medidor debe pertenecer al mismo establecimiento de la factura.
- El umbral por defecto de 20 % se justifica en ADR-002. No es un valor respaldado estadísticamente; se revisará con la retroalimentación de la validación con comercios.

### 3.4 Índices (`db/03_constraints_indexes.sql`)

No se duplican los índices que ya crean las restricciones `UNIQUE`. Los índices adicionales son:

| Índice | Columnas | Motivo |
|---|---|---|
| `IX_Establecimiento_comercio_id` | `comercio_id` (incluye `activo`) | Listar las sucursales de un comercio (`sp_comparar_sucursales`); la FK no tiene índice propio. |
| `IX_Medidor_establecimiento_id` | `establecimiento_id` | Listar medidores de un establecimiento y unir lecturas con su establecimiento (`vw_consumo_lectura`). |
| `IX_Factura_establecimiento_periodo` | `establecimiento_id, periodo` (incluye `importe`, `kwh_facturados`) | Gasto mensual, factura de referencia y alertas. |
| `IX_Factura_medidor_id` | `medidor_id, establecimiento_id` | Apoyo a la FK compuesta `FK_Factura_Medidor`. |
| `IX_Alerta_periodo` | `periodo` (incluye `establecimiento_id`, `tipo`) | Listado de alertas por período y reporte consolidado. |

---

## 4. Reglas de cálculo

Los ejemplos usan los datos de demostración ficticios de `db/06_seed_demo.sql` y reproducen los cálculos hechos a mano en `docs/pruebas/casos_de_prueba.md`. En ese conjunto, el importe de cada factura se calcula como kWh facturados x tarifa residencial de la ANDE del rango de consumo (tarifa informada por el equipo; supuesto de la demostración, sin cargos fijos ni impuestos; no se afirma que sea la tarifa oficial vigente), redondeado al guaraní.

### 4.1 Consumo y reinicio (RF-05)

Para cada lectura de un medidor, ordenadas por fecha (`vw_consumo_lectura`):

| Caso | Consumo de la lectura |
|---|---|
| Marcada como reinicio | Su propio valor acumulado |
| Primera lectura del medidor (sin reinicio) | Sin valor (`NULL`); no suma en los totales |
| Resto | Valor de la lectura menos el de la lectura anterior |

Ejemplos:

- Medidor `DEMO-A-001`: 11.996 − 10.000 = 1.996 kWh en 2026-05 y 14.087 − 11.996 = 2.091 kWh en 2026-06; la lectura base del 2026-04-02 no tiene consumo. Consumo de Casa Central en 2026-05: 1.996 + (5.300 − 5.000) = 2.296 kWh (CP-04).
- Reinicio: el medidor `DEMO-A-002` se reinicia el 2026-08-02 con valor 120. Su consumo es 120 kWh y no 120 − 5.950 = −5.830. La lectura siguiente (450) da 450 − 120 = 330 kWh (CP-03).

### 4.2 Asignación de período (D-2)

El consumo entre dos lecturas consecutivas se asigna al mes de la lectura posterior (`periodo` = año y mes de la fecha de la lectura posterior). No se prorratea por días. Ejemplo: las lecturas del 2026-04-02 y del 2026-05-02 dan 1.996 kWh en el período 2026-05 (CP-04). El consumo de un establecimiento en un período es la suma de los consumos de todos sus medidores.

### 4.3 Costo estimado (D-1)

```
precio_kwh_referencia(E, P) = importe / kwh_facturados de la factura más reciente del
                              establecimiento E con kwh_facturados > 0 y periodo <= P
costo_estimado(E, P)        = ROUND(consumo_kwh(E, P) * importe / kwh_facturados, 0)
```

"Más reciente" significa mayor período; a igual período, mayor fecha de emisión y luego mayor identificador. Si no existe factura de referencia, el costo estimado es nulo. Es un valor orientativo: el gasto real es siempre la suma de facturas.

Ejemplo (valores registrados en `docs/trazabilidad.md` §3): Casa Central, período 2026-10, consumo 2.709 kWh (2.369 + 340). La factura de 2026-10 no informa kWh, así que la referencia es la de 2026-09: 1.150.182 PYG por 2.641 kWh (435,51 PYG/kWh). Costo estimado: 2.709 × 1.150.182 / 2.641 = 1.179.796,7, que redondeado da 1.179.797 PYG.

### 4.4 Gasto mensual (RF-06)

El gasto de un establecimiento en un período es la suma de los importes de sus facturas (`vw_gasto_mensual`). Ejemplo: Local Único en 2026-07 tiene dos facturas, 218.540 y 180.104 PYG, por 520 y 446 kWh: total 398.644 PYG, 2 facturas, 966 kWh facturados (CP-05). Para el costo estimado de ese mes se usa la factura más reciente (2026-07-25: 180.104 / 446 kWh): 966 × 180.104 / 446 = 390.090,7, es decir 390.091 PYG (con la factura del 2026-07-10 habría dado 405.980).

### 4.5 Presupuesto vigente (RF-08)

`fn_presupuesto_vigente(establecimiento, período)` devuelve la fila de `Presupuesto` de ese período si existe; si no, `Establecimiento.presupuesto_mensual`; si ambos son nulos, devuelve nulo y no se evalúa la alerta `PRESUPUESTO`. Ejemplo: Local Único tiene un presupuesto por defecto de 500.000 PYG, pero en 2026-09 existe una fila de `Presupuesto` por 450.000, que prevalece (CP-09 usa estos valores en la fila del CSV).

### 4.6 Alertas (RF-09, ADR-002)

Se evalúan solo establecimientos activos, con comparación estricta (`>`):

- **PRESUPUESTO:** gasto del período mayor que el presupuesto vigente. Ejemplo: Casa Central, 2026-08: 1.299.997 > 1.200.000 (presupuesto por defecto), se genera la alerta; en 2026-07, 1.100.098 ≤ 1.200.000, no se genera. Con un presupuesto de 800.000, un gasto de 800.000 no genera alerta y uno de 800.001 sí (CP-06).
- **UMBRAL:** gasto del mes anterior mayor que cero y `(gasto − gasto anterior) × 100 / gasto anterior` mayor que el umbral del establecimiento (20 % por defecto). Ejemplo: Sucursal Norte, de 640.200 a 800.032: 159.832 / 640.200 × 100 = 24,97 % > 20 %, se genera. Casa Central (199.899 / 1.100.098 = 18,17 %) y Local Único (41.221 / 398.644 = 10,34 %) no generan alerta. Un aumento de exactamente 20,00 % no genera alerta (CP-08).
- **Idempotencia:** una alerta no se duplica para el mismo establecimiento, período y tipo, tanto por la consulta previa de `sp_calcular_alertas` como por `UQ_Alerta_establecimiento_periodo_tipo`. Ejecutar el cálculo dos veces deja el conteo igual (CP-07).

### 4.7 Variación porcentual

`variacion_pct = (valor_b − valor_a) × 100 / valor_a`, redondeada a 2 decimales; es nula si `valor_a` es 0 o nulo. Ejemplo (CP-13): Casa Central de 2026-08 a 2026-09: (1.150.182 − 1.299.997) / 1.299.997 × 100 = −11,52 %. Sucursal Norte: (790.015 − 800.032) / 800.032 × 100 = −1,25 %.

---

## 5. Objetos de base de datos

Fuente: `db/04_views.sql`, `db/05_procedures.sql`, `db/07_auditoria.sql` y ADR-003. Ninguna vista usa `WITH SCHEMABINDING`. Los scripts son repetibles (`CREATE OR ALTER`; `02_tables.sql` y `06_seed_demo.sql` borran y recrean datos).

### 5.1 Vistas

| Vista | Columnas | RF |
|---|---|---|
| `vw_consumo_lectura` | `lectura_id, medidor_id, establecimiento_id, comercio_id, fecha, periodo, valor_kwh, es_reinicio, fecha_anterior, valor_anterior_kwh, consumo_kwh` | RF-03, RF-05 |
| `vw_consumo_mensual` | `establecimiento_id, comercio_id, medidor_id, periodo, consumo_kwh` | RF-05, RF-06 |
| `vw_gasto_mensual` | `establecimiento_id, comercio_id, periodo, gasto_total, kwh_facturados_total, cantidad_facturas` | RF-06, RF-07 |
| `vw_costo_estimado_mensual` | `establecimiento_id, comercio_id, periodo, consumo_kwh, precio_kwh_referencia (DECIMAL(18,4)), costo_estimado` | RF-05 |

### 5.2 Funciones

| Función | Parámetros | Devuelve | RF |
|---|---|---|---|
| `fn_periodo_anterior` | `@periodo CHAR(7)` | `CHAR(7)` con el mes anterior (`'2026-01'` da `'2025-12'`); nulo si el formato es inválido | RF-07, RF-09 |
| `fn_presupuesto_vigente` | `@establecimiento_id INT, @periodo CHAR(7)` | `DECIMAL(14,0)` o nulo | RF-08, RF-09 |

### 5.3 Procedimientos almacenados

| Procedimiento | Parámetros | Salida | RF |
|---|---|---|---|
| `sp_registrar_lectura` | `@medidor_id, @fecha, @valor_kwh, @es_reinicio = 0, @observacion = NULL` | Un conjunto de resultados con `id` de la lectura creada | RF-03 |
| `sp_comparar_periodos` | `@establecimiento_id, @periodo_a, @periodo_b` | Una fila: `establecimiento_id, periodo_a, periodo_b, gasto_a, gasto_b, variacion_abs, variacion_pct, consumo_a, consumo_b, variacion_consumo_pct` | RF-07 |
| `sp_comparar_sucursales` | `@comercio_id, @periodo` | Una fila por establecimiento activo: `establecimiento_id, nombre, sucursal, gasto_periodo, gasto_anterior, variacion_abs, variacion_pct, consumo_kwh` | RF-07 |
| `sp_calcular_alertas` | `@periodo, @establecimiento_id = NULL` | Filas insertadas en esta ejecución: `id, establecimiento_id, periodo, tipo, mensaje, generada_en` | RF-08, RF-09 |
| `sp_reporte_consolidado` | `@desde, @hasta, @comercio_id = NULL` | Una fila por establecimiento y período: `comercio, establecimiento, sucursal, periodo, gasto_total, consumo_kwh, costo_estimado, presupuesto_vigente, cantidad_alertas` | RF-11 |

Precisiones (ADR-003 §5): un período sin facturas tiene gasto 0 y uno sin consumo calculable tiene consumo nulo; `sp_reporte_consolidado` incluye establecimientos inactivos (conserva el historial) y `sp_comparar_sucursales` solo activos; `sp_calcular_alertas` ignora los establecimientos inactivos. `sp_registrar_lectura` bloquea la fila del medidor durante la transacción, lo que serializa los registros de un mismo medidor. Ambos procedimientos que escriben (`sp_registrar_lectura` y `sp_calcular_alertas`) revierten su transacción y relanzan el error original; por eso el backend no los envuelve en transacciones propias.

### 5.4 Códigos de error de negocio

Se lanzan con `THROW` desde los procedimientos, con mensaje en español.

| Código | Procedimiento | Situación | Mensaje |
|---|---|---|---|
| 50001 | `sp_registrar_lectura` | Medidor inexistente o inactivo | El medidor indicado no existe o está inactivo. |
| 50002 | `sp_registrar_lectura` | Fecha ya registrada para el medidor | Ya existe una lectura registrada para ese medidor en esa fecha. |
| 50003 | `sp_registrar_lectura` | Valor menor a la lectura anterior sin marcar reinicio | El valor es menor que la lectura anterior del medidor. Si el medidor fue reiniciado o reemplazado, marque la lectura como reinicio. |
| 50004 | `sp_registrar_lectura` | Valor mayor a la lectura posterior ya registrada | El valor es mayor que la lectura posterior ya registrada para este medidor. |
| 50010 | procedimientos que reciben período | Período con formato inválido | El período debe tener el formato AAAA-MM (por ejemplo, 2026-06). |
| 50011 | `sp_comparar_*`, `sp_calcular_alertas`, `sp_reporte_consolidado` | Establecimiento o comercio inexistente | El establecimiento indicado no existe. / El comercio indicado no existe. |
| 50012 | `sp_reporte_consolidado` | `@desde` mayor que `@hasta` | El período inicial no puede ser posterior al período final. |

### 5.5 Función con valor de tabla, cursor, esquemas y trigger (actualización del 2026-11-23)

Se agregaron los siguientes objetos para cubrir los contenidos de base de datos exigidos por la cátedra:

| Objeto | Archivo | Descripción |
|---|---|---|
| `dbo.fn_resumen_mensual(@establecimiento_id, @desde = NULL, @hasta = NULL)` | `db/05_procedures.sql` | Función con valor de tabla en línea. Devuelve por período: `periodo`, `gasto_total`, `cantidad_facturas`, `consumo_kwh`, `presupuesto_vigente` y `supera_presupuesto`. Ejemplo con datos ficticios: Casa Central 2026-08 tiene gasto 1.299.997, presupuesto 1.200.000 y `supera_presupuesto` 1; 2026-07 tiene 1.100.098 y 0. La API no la usa: se consulta desde la base. |
| `dbo.sp_calcular_alertas_todos(@periodo)` | `db/05_procedures.sql` | Recorre con un cursor `LOCAL FAST_FORWARD` los establecimientos activos y ejecuta `sp_calcular_alertas` para cada uno. La API no lo usa: es para ejecución desde la base. |
| Esquema `auditoria` | `db/07_auditoria.sql` | Separa los objetos de auditoría de los datos del sistema, que están en `dbo`. |
| `auditoria.FacturaCambio` | `db/07_auditoria.sql` | Historial de cambios de facturas: `id`, `accion` (`UPDATE` o `DELETE`), `factura_id`, `establecimiento_id`, `numero`, `periodo_anterior`, `periodo_nuevo`, `importe_anterior`, `importe_nuevo`, `kwh_anterior`, `kwh_nuevo`, `usuario` (por defecto `SUSER_SNAME()`) y `fecha` (por defecto `SYSDATETIME()`). No tiene clave foránea a `Factura`, para conservar el historial de las facturas eliminadas. |
| `dbo.tr_Factura_auditoria` | `db/07_auditoria.sql` | Trigger `AFTER UPDATE, DELETE` sobre `dbo.Factura`. Se limita a esas acciones porque el backend inserta con `OUTPUT inserted.id` sin `INTO`, que SQL Server no admite cuando existe un trigger de `INSERT`. |

Observaciones: el trigger registra también un `UPDATE` aunque los valores no cambien. `db/02_tables.sql` recrea `Factura` (lo que elimina el trigger), por eso `db/07_auditoria.sql` se ejecuta después y lo vuelve a crear. `db/06_seed_demo.sql` vacía también `auditoria.FacturaCambio`.

### 5.6 Requisitos del docente y objetos que los cubren

| Requisito del docente | Objeto | Archivo |
|---|---|---|
| Estructuras de control | `IF/ELSE`, `CASE`, `WHILE` y `TRY/CATCH` | `db/04_views.sql`, `db/05_procedures.sql`, `db/06_seed_demo.sql`, `db/07_auditoria.sql`, `scripts/backup_bd.sql` |
| Procedimientos almacenados (6) | `sp_registrar_lectura`, `sp_comparar_periodos`, `sp_comparar_sucursales`, `sp_calcular_alertas`, `sp_reporte_consolidado`, `sp_calcular_alertas_todos` | `db/05_procedures.sql` |
| Transacciones | `BEGIN TRANSACTION`, `COMMIT` y `ROLLBACK` dentro de `TRY/CATCH` en `sp_registrar_lectura` y `sp_calcular_alertas` | `db/05_procedures.sql` |
| Funciones escalares | `dbo.fn_periodo_anterior`, `dbo.fn_presupuesto_vigente` | `db/05_procedures.sql` |
| Funciones con valor de tabla | `dbo.fn_resumen_mensual` (en línea) | `db/05_procedures.sql` |
| Vistas (4) | `vw_consumo_lectura`, `vw_consumo_mensual`, `vw_gasto_mensual`, `vw_costo_estimado_mensual` | `db/04_views.sql` |
| Esquemas | `dbo` (datos del sistema) y `auditoria` | `db/02_tables.sql`, `db/07_auditoria.sql` |
| Triggers | `dbo.tr_Factura_auditoria` (`AFTER UPDATE, DELETE` sobre `Factura`) | `db/07_auditoria.sql` |
| Backup | `BACKUP DATABASE ... COPY_ONLY, INIT, CHECKSUM` y `RESTORE VERIFYONLY`; restauración con `RESTORE ... WITH REPLACE` | `scripts/backup_bd.sql`, `scripts/restaurar_bd.sql` |
| Cursores | Cursor `LOCAL FAST_FORWARD` en `sp_calcular_alertas_todos`; también hay un cursor en `db/06_seed_demo.sql` que reinicia identidades | `db/05_procedures.sql`, `db/06_seed_demo.sql` |

### 5.7 Copia de seguridad y restauración

Backup (SQL Server local con autenticación de Windows, desde la raíz del repositorio):

```bash
sqlcmd -S localhost -E -b -f 65001 -i scripts/backup_bd.sql
```

Genera `GastosEnergeticos_AAAAMMDD_HHMMSS.bak` con `COPY_ONLY` (no altera la cadena de respaldos de la instancia), `INIT` y `CHECKSUM`, y lo valida con `RESTORE VERIFYONLY`. Por defecto el destino es la carpeta de respaldos de la instancia; para otra carpeta se edita la línea `:setvar CARPETA` del script. Los `.bak` quedan fuera del repositorio y no se agregan a git.

Restauración (reemplaza la base actual: lo registrado después del respaldo se pierde). El archivo se indica con la variable de entorno `ARCHIVO`:

```bash
ARCHIVO='C:\ruta\GastosEnergeticos_AAAAMMDD_HHMMSS.bak' sqlcmd -S localhost -E -b -f 65001 -i scripts/restaurar_bd.sql
```

En PowerShell: `$env:ARCHIVO = 'C:\ruta\GastosEnergeticos_AAAAMMDD_HHMMSS.bak'` y luego el mismo `sqlcmd`. El archivo debe estar en una ruta que el servicio de SQL Server pueda leer. Backup, restauración y verificación posterior se probaron el 2026-11-23 sin fallas. No aplica a Azure SQL Database, donde el respaldo es automático del servicio.

---

## 6. API

### 6.1 Convenciones

El contrato completo (campos de cada objeto, filtros, ejemplos de entrada y respuesta) está en `docs/decisiones/ADR-004-contrato-api.md` y no se repite aquí. Resumen: base `/api`; JSON UTF-8; fechas `AAAA-MM-DD`; períodos `AAAA-MM`; importes en guaraníes como enteros; listados como arreglos JSON; creación con `201`; los listados de comercios, establecimientos y medidores muestran solo activos salvo `?incluir_inactivos=1`. Todo SQL usa parámetros (`?`).

### 6.2 Rutas

| Método y ruta | Descripción |
|---|---|
| `GET /api/salud` | Comprueba la conexión a la base (`503` si no responde). |
| `GET, POST /api/comercios`; `GET, PUT, DELETE /api/comercios/{id}` | Comercios; `DELETE` es baja lógica y no desactiva sus establecimientos. |
| `GET, POST /api/establecimientos`; `GET, PUT, DELETE /api/establecimientos/{id}` | Establecimientos; `DELETE` es baja lógica. |
| `GET, POST /api/medidores` | Medidores (filtro `establecimiento_id`). |
| `GET, POST /api/lecturas` | Lecturas (filtros `medidor_id`, `desde`, `hasta`); el alta usa `sp_registrar_lectura`. |
| `GET, POST /api/facturas` | Facturas (filtros `establecimiento_id`, `periodo`). |
| `PUT, DELETE /api/facturas/{id}` | Editar o eliminar una factura; recalcula las alertas ya generadas de los períodos afectados (ADR-004). |
| `GET, PUT /api/presupuestos` | Presupuestos por período y presupuesto vigente. El presupuesto base del establecimiento se edita con `PUT /api/establecimientos/{id}` (`presupuesto_mensual`). |
| `GET, POST /api/usuarios`; `PUT, DELETE /api/usuarios/{id}` | Usuarios (solo ADMIN; ADR-006). `DELETE` es baja lógica. Nunca se devuelve `clave_hash`. |
| `GET /api/analisis/consumo` | Gasto, consumo y costo estimado por período de un establecimiento. |
| `GET /api/analisis/comparar` | `tipo=periodos` o `tipo=sucursales`. |
| `POST /api/analisis/alertas/calcular` | Ejecuta `sp_calcular_alertas`. |
| `GET /api/alertas` | Lista alertas (filtros `establecimiento_id`, `comercio_id`, `periodo`). |
| `GET /api/reportes/consolidado` | Datos del reporte consolidado (exige `desde` y `hasta`). |
| `GET /api/reportes/csv` | CSV: `text/csv; charset=utf-8` con BOM UTF-8, separador `;`, 9 columnas, importes sin separador de miles. |


### 6.3 Formato de errores y correspondencia con SQL

Formato único: `{ "error": "<codigo>", "mensaje": "<texto en español>" }`.

| Origen | HTTP | `error` |
|---|---|---|
| Validación de entrada en el backend | 400 | `validacion` |
| Recurso o id referenciado inexistente; ruta inexistente | 404 | `no_encontrado` |
| THROW 50001 | 404 | `medidor_no_disponible` |
| THROW 50002 | 409 | `lectura_duplicada` |
| THROW 50003 | 409 | `lectura_decreciente` |
| THROW 50004 | 409 | `lectura_inconsistente` |
| THROW 50010 | 400 | `periodo_invalido` |
| THROW 50011 | 404 | `no_encontrado` |
| THROW 50012; `desde` mayor que `hasta` en consumo y lecturas | 400 | `rango_invalido` |
| UNIQUE violado (SQL 2627 o 2601) | 409 | `duplicado` |
| CHECK o FK violado (SQL 547) | 400 | `restriccion` |
| Método no permitido | 405 | `metodo_no_permitido` |
| Cualquier otro error | 500 | `error_interno`, con mensaje genérico; el detalle va al registro del servidor |

El backend extrae el número de error de SQL Server del texto de la excepción de `pyodbc` (`app/backend/basedatos.py`) y redacta mensajes comprensibles para 2627, 2601 y 547 (por ejemplo, "Ya existe una factura con ese número en este establecimiento."). Un establecimiento inactivo no admite facturas, presupuestos ni lecturas nuevas (400 `validacion`), pero su historial sigue consultable (ADR-004 §5).

---

## 7. Interfaz

La interfaz es una aplicación de una sola página (SPA) con enrutamiento por hash (`#/tablero`, `#/comercios`, etc.), escrita en HTML, CSS y JavaScript con módulos ES, sin framework ni compilación. Flask la sirve como archivos estáticos desde `app/frontend/`. Los importes se muestran con el formato "Gs. 1.179.797" y las pantallas están pensadas para adaptarse a pantallas pequeñas (revisión a 375 px registrada en `docs/trazabilidad.md` §3). La hoja de estilos incluye reglas `@media print` que ocultan menú y botones.

| Pantalla (ruta) | Archivo | Endpoints que usa | RF |
|---|---|---|---|
| Inicio (`#/inicio`) | `inicio.js` | `/comercios`, `/establecimientos`, `/medidores`, `/facturas`, `/alertas` | — |
| Tablero (`#/tablero`) | `js/pantallas/tablero.js` | `/analisis/consumo`, `/presupuestos`, `/alertas` | RF-06, RF-10 |
| Comercios y establecimientos (`#/comercios`) | `comercios.js` | `/comercios`, `/establecimientos` | RF-01 |
| Medidores (`#/medidores`) | `medidores.js` | `/establecimientos`, `/medidores` | RF-02 |
| Lecturas (`#/lecturas`) | `lecturas.js` | `/establecimientos`, `/medidores`, `/lecturas` | RF-03, RF-05 |
| Facturas (`#/facturas`) | `facturas.js` | `/establecimientos`, `/medidores`, `/facturas` | RF-04, RF-06 |
| Presupuestos (`#/presupuestos`) | `presupuestos.js` | `/establecimientos`, `/presupuestos` | RF-08 |
| Usuarios (`#/usuarios`, solo ADMIN) | `usuarios.js` | `/usuarios`, `/comercios` | ADR-006 |
| Comparar (`#/comparar`) | `comparar.js` | `/analisis/comparar` | RF-07 |
| Alertas (`#/alertas`) | `alertas.js` | `/alertas`, `/analisis/alertas/calcular` | RF-09 |
| Reportes (`#/reportes`) | `reportes.js` | `/reportes/consolidado`, `/reportes/csv` | RF-11 |

El estado de la sesión (usuario, rol y comercio) lo mantiene `js/sesion.js`; la barra superior muestra el usuario y, para un dueño, el nombre de su comercio. La pantalla Presupuestos tiene dos secciones: "Presupuesto base del establecimiento" (guardar y quitar el valor por defecto) y "Presupuesto de un mes en particular".

Decisiones: sin framework porque no hay Node.js instalado y el alcance no lo exige (ADR-001); validación previa de campos en el navegador además de la del backend y la de la base; los mensajes de la API se muestran junto al formulario; la pantalla Tablero muestra por defecto los últimos seis períodos con datos.

---

## 8. Instalación y ejecución

### 8.1 Requisitos

SQL Server (la instancia por defecto en `localhost`), `sqlcmd`, ODBC Driver 18 for SQL Server y Python 3.14 con `pip`. La autenticación a la base usa la cuenta de Windows (`Trusted_Connection=yes`).

### 8.2 Crear la base

Desde la raíz del proyecto, ejecutar los scripts en orden (debe correr sin error dos veces seguidas; `-b` corta ante el primer error y `-f 65001` lee los scripts como UTF-8):

```bash
for f in db/0*.sql; do sqlcmd -S localhost -E -b -f 65001 -i "$f" || break; done
```

Los scripts son `db/01` a `db/07` (el 07 crea el esquema `auditoria` y el trigger).

En Git Bash, `sqlcmd` debe recibir rutas relativas (`db/...`); con rutas absolutas del tipo `C:/...` falla con un error engañoso sobre `-E` y `-U/-P`.

### 8.3 Configurar e instalar el backend

Copiar `app/backend/.env.example` como `app/backend/.env` (no contiene contraseñas con la autenticación de Windows). Variables disponibles: `DB_SERVER`, `DB_NAME`, `DB_DRIVER`, `DB_TRUSTED_CONNECTION`, `DB_TRUST_SERVER_CERTIFICATE`, `DB_USER`, `DB_PASSWORD` y `PORT`. Luego, crear el entorno virtual e instalar las dependencias:

```bash
python -m venv app/backend/.venv && app/backend/.venv/Scripts/python -m pip install -r app/backend/requirements.txt
```

### 8.4 Ejecutar

```bash
app/backend/.venv/Scripts/python app/backend/app.py
```

Levanta la API y la interfaz en http://localhost:5000. `GET /api/salud` comprueba la conexión a la base. El servidor escucha en `127.0.0.1`.

### 8.5 Verificar

```bash
sqlcmd -S localhost -E -b -f 65001 -i scripts/verificar_bd.sql
app/backend/.venv/Scripts/python -m pytest tests/api -q
app/backend/.venv/Scripts/python -m pytest "tests/api/test_api.py::test_reporte_csv" -q
```

La última línea ejecuta una sola prueba. Las pruebas de `tests/api` y `tests/casos` recargan `db/06_seed_demo.sql` al inicio, por lo que borran cualquier dato cargado a mano: no deben ejecutarse sobre una base con datos reales de comercios.

---

## 9. Pruebas

Se aplican tres niveles. Los resultados que se citan son los registrados en `docs/trazabilidad.md` §3 y `docs/pruebas/casos_de_prueba.md`.

| Nivel | Ubicación | Contenido | Resultado registrado |
|---|---|---|---|
| Base de datos | `scripts/verificar_bd.sql` | 82 comprobaciones con valores esperados calculados a mano (consumo, reinicio, gasto mensual, costo estimado, alertas e idempotencia, códigos 50001 a 50004 y 50010 a 50012, comparaciones, funciones, reporte, función con valor de tabla, esquema, trigger y cursor) | 82 comprobaciones, 0 fallas (2026-11-23; eran 74 antes de agregar los casos 16a a 16h sobre `Usuario` y 46 el 2026-11-18) |
| API | `tests/api/test_api.py` | 33 pruebas de integración contra la base real (CRUD, bajas lógicas, errores 400, 404 y 409, lecturas, facturas, presupuestos, análisis, alertas idempotentes, CSV, establecimiento inactivo) | 33 passed |
| Casos de prueba | `tests/casos/test_casos.py` | 14 casos CP-01 a CP-14, con resultado esperado calculado a mano | 14 passed; 14 casos automatizados aprobados. En la verificación del 2026-11-23, `pytest tests -q` dio 121 pruebas aprobadas (eran 84 antes de usuarios por comercio y 70 el 2026-11-18; se agregaron `test_auditoria_factura`, 13 pruebas del antibot en `tests/api/test_sesion.py` y 37 pruebas de usuarios, sobre todo en `tests/api/test_usuarios.py`; el 2026-11-18 se probó además en un entorno Python nuevo instalado desde `requirements.txt`) |

Los catorce casos automatizados cubren: lectura duplicada (CP-01), lectura decreciente (CP-02), reinicio de medidor (CP-03), consumo entre lecturas (CP-04), total mensual de facturas (CP-05), presupuesto superado (CP-06), alerta no duplicada (CP-07), umbral de aumento (CP-08), exportación CSV (CP-09), factura con número repetido (CP-10), medidor sin establecimiento o con código duplicado (CP-11), establecimiento desactivado (CP-12), comparación entre sucursales (CP-13) y totales del gráfico (CP-14). Se agrega CP-15 (inicio de sesión con código de verificación), un caso manual: parcial, porque el rechazo con código incorrecto se verificó en el navegador y el ingreso con código correcto está cubierto por pruebas automáticas pero falta verificarlo manualmente en la versión publicada. Se agregan además dos casos manuales verificados en el navegador el 2026-11-23: CP-16 (un dueño solo ve su comercio) y CP-17 (presupuesto base desde Presupuestos), ambos aprobados.

Alcance y límites de lo verificado:

- Las pruebas se ejecutaron con datos de demostración ficticios; no son datos reales ni estadísticas.
- CP-09: el CSV se verificó con el módulo `csv` de Python (BOM, separador `;`, 9 columnas, tildes). No se abrió en Excel ni LibreOffice porque el equipo de pruebas no los tenía.
- CP-14: se verificó leyendo los datos del objeto Chart.js en un solo navegador (el integrado de la herramienta de desarrollo). No se guardó una captura de pantalla en `docs/evidencias/`.
- No hay prueba automática del error 500 `error_interno` (el manejador existe).
- La vista de impresión no se revisó visualmente impresa.
- Las pruebas de la interfaz fueron manuales (revisión del equipo en el navegador, 9 pantallas sin errores de JavaScript, y ancho de 375 px sin desborde horizontal); no hay pruebas automáticas de interfaz.

---

## 10. Seguridad y datos

- **Consultas parametrizadas:** todo SQL del backend usa parámetros (`?`) y llamadas `{CALL dbo.sp_x (?, ?)}`; no se concatenan valores.
- **Autenticación a la base:** autenticación de Windows (`Trusted_Connection=yes`); no hay contraseñas en archivos versionados. Si se usa un login SQL en otro equipo, el usuario y la clave van solo en `app/backend/.env`.
- **Archivo `.env`:** se mantiene fuera del control de versiones (`.gitignore`); se proporciona `.env.example` sin secretos.
- **Mensajes de error:** los errores inesperados devuelven un mensaje genérico y el detalle técnico se escribe en el registro del servidor.
- **Datos de demostración:** `db/06_seed_demo.sql` contiene datos ficticios, rotulados como tales.
- **Datos personales:** el repositorio no incluye cédulas ni matrículas de los integrantes.
- **Inicio de sesión simple:** el administrador se define con `APP_USUARIO` y `APP_CLAVE_HASH` (contraseña guardada como hash; sesión en cookie firmada); las rutas `/api/*` exigen sesión salvo `/api/salud` y las de sesión, y los intentos fallidos se limitan (ADR-005). En local queda desactivado si `.env` no define `APP_USUARIO`; el servidor local escucha en `127.0.0.1`.
- **Verificación antibot del inicio de sesión (2026-11-23):** cuando el inicio de sesión está activo, `POST /api/sesion` exige un código de 5 dígitos que el servidor dibuja como imagen SVG (`app/backend/captcha.py`; `GET /api/sesion/desafio`). Cada dígito se dibuja con trazos (sin texto legible en la imagen) con giro, escala, desplazamiento y deformación aleatorios, más líneas y puntos de ruido; no usa servicios externos ni internet, por lo que es compatible con la política CSP. En la cookie de sesión solo se guarda un HMAC-SHA256 del código (clave `SECRET_KEY`) con un nonce y el vencimiento, nunca el código; vence a los 5 minutos y sirve una sola vez. Se suma un campo trampa oculto (`sitio_web`). Los fallos de captcha y de trampa cuentan para el límite de 5 intentos fallidos por minuto por IP. Contrato en ADR-004 y decisión en la adenda de ADR-005. Cobertura: 13 pruebas nuevas en `tests/api/test_sesion.py`.
- **Límites del antibot:** es una barrera contra automatizaciones simples, no contra programas de reconocimiento de imágenes dedicados; no tiene alternativa para personas con baja visión (audio o pregunta de texto); el pedido de desafíos no tiene límite por IP.
- **Roles y control por comercio (ADR-006, 2026-11-23):** hay dos roles. `ADMIN` (el usuario de `APP_USUARIO` y los usuarios de la tabla `Usuario` con ese rol) ve y administra todos los comercios y crea usuarios. `DUENO` está asociado a un comercio y solo ve ese comercio y lo que cuelga de él (establecimientos, medidores, lecturas, facturas, presupuestos, alertas, análisis y reportes). El control se aplica en el backend (`app/backend/acceso.py`), no en la base. Ante el id de otro comercio se responde 404 (no 403) para no revelar que existe; 403 `prohibido` se reserva para acciones que el rol no tiene (crear o desactivar comercios, administrar usuarios). Un usuario desactivado, o con el comercio desactivado, pierde el acceso en su siguiente petición. La lista de usuarios no expone `clave_hash`. Se descartó la seguridad a nivel de fila de SQL Server (ADR-006). Verificado en el navegador con un dueño del Comercio Demo A: no ve el menú Usuarios, la ruta `#usuarios` lo devuelve a Inicio y ninguna de las 10 pantallas muestra datos del Comercio Demo B.
- **Limitación importante:** no hay recuperación de contraseña ni cambio de contraseña por el propio usuario; el administrador cambia las contraseñas desde la pantalla Usuarios. Las pruebas de acceso cruzado entre comercios cubren la API, no una auditoría de seguridad independiente. La versión publicada (Render y Azure SQL Database, ADR-005 y `docs/despliegue.md`) es de prueba y no un sistema de producción.

---

## 11. Limitaciones y trabajo futuro

Tomadas de `docs/pendientes.md`:

- **Autenticación sin recuperación de contraseña:** los usuarios por comercio y los roles ya están implementados (sección 10, ADR-006); quedan pendientes la recuperación y el cambio de contraseña por el propio usuario, el texto "Cómo empezar" de Inicio (genérico para el dueño), que un dueño con cuerpo inválido recibe 400 antes que el 404 por id ajeno, y que el administrador de las variables de entorno no aparece en la lista de usuarios.
- **Validación con comercios no realizada:** el equipo decidió no realizar la consulta a 5 a 10 comercios por tiempo insuficiente dentro del plazo de 6 semanas (0 comercios consultados; motivo en `docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`). La necesidad de los comercios y la diferenciación de la propuesta siguen siendo hipótesis no validadas, y los datos de demostración son ficticios. Los instrumentos de `docs/evidencias/instrumento/` quedan listos para una etapa posterior; los resultados que se obtengan serían percepciones de una muestra pequeña, no datos representativos.
- **Medidores sin baja desde la aplicación:** el contrato no tiene ruta para desactivar un medidor; hoy solo puede hacerse desde la base de datos. Falta decidir si se agrega `PUT /api/medidores/{id}` o se mantiene como limitación.
- **Despliegue sin verificar por completo:** la imagen Docker se construye en Render y la conexión a Azure SQL Database depende de la verificación del equipo (`docs/pendientes.md`, ADR-005). Chart.js ya se sirve desde una copia local (`app/frontend/vendor/`).
- **Vista de impresión** sin revisión visual impresa; **modo oscuro** no implementado (opcional).
- **Pantalla Alertas:** usa el mismo campo de período para filtrar y para calcular.
- **CP-09 y CP-14:** falta abrir el CSV en una hoja de cálculo real y guardar una captura del tablero con fecha en `docs/evidencias/`.
- **Pruebas automáticas** de `tests/api` y `tests/casos` recargan el seed; no ejecutar sobre datos reales.
- **Umbral del 20 %:** valor por defecto no respaldado estadísticamente (ADR-002); no se contrastó con la retroalimentación de comercios porque la validación no se realizó.
- **Costo estimado:** es una aproximación basada en el precio medio por kWh de la última factura que informa kWh; el sistema no pretende reemplazar el importe facturado.

---

## 12. Referencias internas

| Documento o archivo | Contenido |
|---|---|
| `docs/decisiones/ADR-001-stack.md` | Stack tecnológico |
| `docs/decisiones/ADR-002-umbral.md` | Umbral por defecto de 20 % |
| `docs/decisiones/ADR-003-calculos-y-contratos-bd.md` | Reglas de cálculo, vistas, funciones, procedimientos y códigos de error |
| `docs/decisiones/ADR-004-contrato-api.md` | Contrato detallado de la API |
| `docs/decisiones/ADR-006-usuarios-por-comercio.md` | Usuarios, roles y control de acceso por comercio |
| `db/01_create_database.sql` a `db/06_seed_demo.sql` | Scripts de la base |
| `db/diagrama_er.md` | Diagrama entidad-relación |
| `scripts/verificar_bd.sql` | Verificación de la base |
| `tests/api/`, `tests/casos/` | Pruebas automatizadas |
| `docs/pruebas/casos_de_prueba.md` | Casos CP-01 a CP-17 con resultados |
| `docs/trazabilidad.md` | Matriz RF a implementación a pruebas y verificaciones realizadas |
| `docs/pendientes.md` | Temas abiertos |
| `docs/manual_usuario.md` | Manual básico de usuario |
| `docs/evidencias/` | Instrumentos de validación con comercios |
