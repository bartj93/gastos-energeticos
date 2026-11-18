# ADR-003: Reglas de cálculo y contratos de vistas, funciones y procedimientos

- **Estado:** Aceptada (D-1 y D-2 confirmadas por el usuario el 2026-11-17)
- **Fecha:** 2026-11-17
- **Decide:** Orquestador (Opus)
- **Requisitos relacionados:** RF-03, RF-05, RF-06, RF-07, RF-08, RF-09, RF-11

Los nombres, parámetros y columnas de salida de este documento son **contrato** (CLAUDE.md §1): `bd-agent` los implementa tal cual y `backend-agent` los consume. Cualquier cambio requiere aprobación del orquestador.

---

## 1. Reglas de cálculo

### D-2: Período al que se asigna el consumo

El consumo entre dos lecturas consecutivas de un mismo medidor se asigna al **mes de la lectura posterior**: `periodo = FORMAT(fecha_lectura_posterior, 'yyyy-MM')`.

Ejemplo: lecturas del 2026-05-03 (1.000 kWh) y del 2026-06-02 (1.350 kWh) → 350 kWh en el período `2026-06`.

Motivo: es la regla más simple de explicar y de verificar a mano, y coincide con la práctica habitual de leer el medidor al final o al inicio de cada mes. No se prorratea por días.

### Consumo de una lectura

Para cada lectura `L` de un medidor, ordenadas por fecha:

| Caso | `consumo_kwh` |
|---|---|
| `L.es_reinicio = 1` | `L.valor_kwh` |
| `L` es la primera lectura del medidor (sin reinicio) | `NULL` (no hay base; no suma en totales) |
| Resto | `L.valor_kwh - lectura_anterior.valor_kwh` |

### D-1: Costo estimado por período

```
precio_kwh_referencia(E, P) = importe / kwh_facturados de la factura más reciente del
                              establecimiento E con kwh_facturados > 0 y periodo <= P
                              (más reciente = mayor periodo; a igual periodo, mayor fecha_emision, luego mayor id)
costo_estimado(E, P)        = ROUND(consumo_kwh(E, P) * precio_kwh_referencia(E, P), 0)
```

Si no existe factura de referencia, `precio_kwh_referencia` y `costo_estimado` son `NULL`. El costo estimado es orientativo; el gasto real es siempre la suma de facturas.

### Presupuesto vigente

`fila de Presupuesto (E, P)` si existe; si no, `Establecimiento.presupuesto_mensual`; si ambos son `NULL`, no hay presupuesto y no se evalúa la alerta `PRESUPUESTO` (CLAUDE.md §6).

### Alertas (regla de umbral según ADR-002)

- `PRESUPUESTO`: `gasto(E, P) > presupuesto_vigente(E, P)`.
- `UMBRAL`: `gasto(E, P-1) > 0` y `(gasto(E, P) - gasto(E, P-1)) * 100.0 / gasto(E, P-1) > umbral_pct_aumento`.
- `gasto(E, P)` = suma de `Factura.importe` del establecimiento en el período (0 si no hay facturas).
- Comparación estricta (`>`): un aumento exactamente igual al umbral no genera alerta.
- Solo se evalúan establecimientos activos.

### Variación porcentual

`variacion_pct = (valor_b - valor_a) * 100.0 / valor_a`, redondeada a 2 decimales; `NULL` si `valor_a = 0` o es `NULL`.

---

## 2. Funciones

| Nombre | Parámetros | Devuelve |
|---|---|---|
| `dbo.fn_periodo_anterior` | `@periodo CHAR(7)` | `CHAR(7)`: mes anterior (`'2026-01'` → `'2025-12'`) |
| `dbo.fn_presupuesto_vigente` | `@establecimiento_id INT, @periodo CHAR(7)` | `DECIMAL(14,0)` o `NULL` |

## 3. Vistas

Ninguna vista usa `WITH SCHEMABINDING` (impediría que `02_tables.sql` borre y recree las tablas).

| Vista | Columnas (en este orden) |
|---|---|
| `dbo.vw_consumo_lectura` | `lectura_id, medidor_id, establecimiento_id, comercio_id, fecha, periodo, valor_kwh, es_reinicio, fecha_anterior, valor_anterior_kwh, consumo_kwh` |
| `dbo.vw_consumo_mensual` | `establecimiento_id, comercio_id, medidor_id, periodo, consumo_kwh` (suma de `consumo_kwh` no nulos) |
| `dbo.vw_gasto_mensual` | `establecimiento_id, comercio_id, periodo, gasto_total, kwh_facturados_total, cantidad_facturas` |
| `dbo.vw_costo_estimado_mensual` | `establecimiento_id, comercio_id, periodo, consumo_kwh, precio_kwh_referencia, costo_estimado` (consumo sumado sobre todos los medidores del establecimiento) |

## 4. Procedimientos almacenados

Errores de negocio con `THROW` y números del rango **50001–50099**, con mensaje en español apto para mostrar al usuario. `backend-agent` los traduce a HTTP 400/404/409.

| Procedimiento | Parámetros | Resultado |
|---|---|---|
| `dbo.sp_registrar_lectura` | `@medidor_id INT, @fecha DATE, @valor_kwh DECIMAL(12,2), @es_reinicio BIT = 0, @observacion NVARCHAR(300) = NULL` | Un result set con `id` de la lectura creada |
| `dbo.sp_comparar_periodos` | `@establecimiento_id INT, @periodo_a CHAR(7), @periodo_b CHAR(7)` | Una fila: `establecimiento_id, periodo_a, periodo_b, gasto_a, gasto_b, variacion_abs, variacion_pct, consumo_a, consumo_b, variacion_consumo_pct` |
| `dbo.sp_comparar_sucursales` | `@comercio_id INT, @periodo CHAR(7)` | Una fila por establecimiento activo del comercio: `establecimiento_id, nombre, sucursal, gasto_periodo, gasto_anterior, variacion_abs, variacion_pct, consumo_kwh` |
| `dbo.sp_calcular_alertas` | `@periodo CHAR(7), @establecimiento_id INT = NULL` (NULL = todos los activos) | Inserta solo las alertas que no existen; devuelve las filas insertadas: `id, establecimiento_id, periodo, tipo, mensaje, generada_en` |
| `dbo.sp_reporte_consolidado` | `@desde CHAR(7), @hasta CHAR(7), @comercio_id INT = NULL` | Una fila por establecimiento y período con datos: `comercio, establecimiento, sucursal, periodo, gasto_total, consumo_kwh, costo_estimado, presupuesto_vigente, cantidad_alertas`, ordenado por comercio, establecimiento, período |

### Códigos de error

| Código | Procedimiento | Situación |
|---|---|---|
| 50001 | `sp_registrar_lectura` | Medidor inexistente o inactivo |
| 50002 | `sp_registrar_lectura` | Ya existe una lectura en esa fecha para el medidor |
| 50003 | `sp_registrar_lectura` | Valor menor a la lectura anterior sin marcar reinicio |
| 50004 | `sp_registrar_lectura` | Valor mayor a la lectura posterior ya registrada (si la posterior no es reinicio) |
| 50010 | todos los que reciben período | Período con formato inválido |
| 50011 | `sp_comparar_*`, `sp_calcular_alertas`, `sp_reporte_consolidado` | Establecimiento o comercio inexistente |
| 50012 | `sp_reporte_consolidado` | `@desde` mayor que `@hasta` |

---

## 5. Precisiones de implementación (Fase 1, aprobadas por el orquestador)

Puntos que el contrato dejaba abiertos y que `bd-agent` resolvió así; el orquestador los aprueba y pasan a formar parte del contrato:

- `sp_comparar_periodos`: un período sin facturas tiene gasto 0; un período sin consumo calculable tiene consumo `NULL` y `variacion_consumo_pct` `NULL`.
- `sp_reporte_consolidado` incluye establecimientos inactivos (conserva el historial, RF-01). `sp_comparar_sucursales` solo incluye activos.
- `sp_calcular_alertas` ignora establecimientos inactivos aunque se pase su id (no lanza error).
- `sp_registrar_lectura` y `sp_calcular_alertas` revierten su transacción y relanzan el error original con `THROW;`. Si se los llama dentro de una transacción externa y fallan, la transacción externa también queda revertida: el backend no debe envolverlos en transacciones propias.
- `vw_costo_estimado_mensual.precio_kwh_referencia` es `DECIMAL(18,4)`; `costo_estimado` se calcula como `ROUND(consumo * importe / kwh_facturados, 0)`.
