# ADR-002: Umbral por defecto de aumento porcentual para alertas

- **Estado:** Aceptada
- **Fecha:** 2026-11-17
- **Decide:** Equipo del proyecto
- **Requisitos relacionados:** RF-08, RF-09

## Contexto

RF-08 exige un umbral de aumento porcentual del gasto respecto del mes anterior; superarlo genera una alerta de tipo `UMBRAL` (RF-09). Cada establecimiento puede definir su propio valor, pero el esquema necesita un valor por defecto para los establecimientos que no lo configuren.

No se dispone de datos históricos de los comercios participantes, por lo que el valor no puede derivarse de una medición propia. Este ADR no afirma que el 20 % sea un valor óptimo ni respaldado estadísticamente (reglas de redacción del proyecto).

## Decisión

`Establecimiento.umbral_pct_aumento` tiene `DEFAULT 20` (20 %), editable por establecimiento, con `CHECK (umbral_pct_aumento > 0)`.

La alerta `UMBRAL` de un período `P` se genera cuando:

```
gasto(P-1) > 0  y  (gasto(P) - gasto(P-1)) / gasto(P-1) * 100 > umbral_pct_aumento
```

donde `gasto(P)` es la suma de `Factura.importe` del establecimiento en el período. Si no hay gasto en `P-1`, no se evalúa (no hay base de comparación).

## Justificación

1. **Variación esperable por la duración del mes.** Un mes de 31 días frente a uno de 28 representa un 10,7 % más de días (31 / 28 = 1,107). Un umbral cercano al 10 % generaría alertas solo por calendario. El 20 % deja margen sobre esa variación.
2. **Evitar fatiga de alertas.** Un umbral bajo produciría alertas frecuentes que el usuario terminaría ignorando, lo que contradice el objetivo de detectar aumentos relevantes a tiempo.
3. **Valor redondo y fácil de explicar** a administradores no técnicos ("aviso si gasto más de un 20 % que el mes pasado").
4. **No es fijo.** Cada comercio lo ajusta según su actividad (por ejemplo, un comercio con estacionalidad marcada puede subirlo en verano).

## Consecuencias

- El valor se revisa con la retroalimentación de la validación con comercios (plan de pruebas y validación). Si los participantes lo consideran alto o bajo, se documenta en `docs/evidencias/` y se evalúa cambiar el `DEFAULT` con un nuevo ADR.
- El caso de prueba CP-08 verifica la regla con valores calculados a mano (por ejemplo: gasto anterior 1.000.000 PYG, gasto actual 1.250.000 PYG, aumento 25 % > 20 % → alerta; gasto actual 1.150.000 PYG, aumento 15 % → sin alerta).
