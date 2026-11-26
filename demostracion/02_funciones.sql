/* =============================================================================
   02_funciones.sql  -  Demostración: funciones escalares y de tabla (SOLO LECTURA)

   Datos FICTICIOS de demostración. No modifica ninguna tabla.
   Funciones: fn_periodo_anterior, fn_presupuesto_vigente (escalares) y
   fn_resumen_mensual (con valor de tabla). Puede ejecutarse en cualquier momento.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   1. fn_periodo_anterior (escalar)
   Decir: "Devuelve el mes anterior de un período AAAA-MM, incluso al cruzar de año;
   si el formato es inválido devuelve NULL."
   --------------------------------------------------------------------------- */
SELECT '2026-11' AS periodo, dbo.fn_periodo_anterior('2026-11') AS anterior
UNION ALL SELECT '2026-01', dbo.fn_periodo_anterior('2026-01')
UNION ALL SELECT '2026-13', dbo.fn_periodo_anterior('2026-13')   -- inválido: NULL
UNION ALL SELECT 'abc',     dbo.fn_periodo_anterior('abc');       -- inválido: NULL

/* ---------------------------------------------------------------------------
   2. fn_presupuesto_vigente (escalar)
   Decir: "Primero busca una fila en Presupuesto para ese período; si no existe,
   usa el presupuesto por defecto del establecimiento."
   - Casa Central (id 1) usa siempre el valor por defecto (1.200.000).
   - Local Único (id 3): 2026-09 tiene fila propia (450.000); 2026-08 y 2026-10
     usan el valor por defecto (500.000).
   - Sucursal Norte (id 2) usa filas de Presupuesto en cada mes.
   --------------------------------------------------------------------------- */
SELECT e.id, e.nombre, p.periodo,
       dbo.fn_presupuesto_vigente(e.id, p.periodo) AS presupuesto_vigente
FROM dbo.Establecimiento AS e
CROSS JOIN (VALUES ('2026-08'), ('2026-09'), ('2026-10')) AS p(periodo)
ORDER BY e.id, p.periodo;

/* ---------------------------------------------------------------------------
   3. fn_resumen_mensual (de tabla), con distintos parámetros
   Decir: "Se usa como una tabla: recibe el establecimiento y un rango de períodos."
   --------------------------------------------------------------------------- */
-- 3.a Casa Central, de mayo a octubre.
SELECT * FROM dbo.fn_resumen_mensual(1, '2026-05', '2026-10') ORDER BY periodo;

-- 3.b Local Único, solo julio a septiembre (julio tiene dos facturas).
SELECT * FROM dbo.fn_resumen_mensual(3, '2026-07', '2026-09') ORDER BY periodo;

-- 3.c Sucursal Norte, sin límite inferior hasta agosto (parámetro NULL = sin límite).
SELECT * FROM dbo.fn_resumen_mensual(2, NULL, '2026-08') ORDER BY periodo;

/* ---------------------------------------------------------------------------
   4. CROSS APPLY por establecimiento
   Decir: "Aplica la función de tabla a cada establecimiento activo y muestra los
   meses en que el gasto superó el presupuesto vigente."
   --------------------------------------------------------------------------- */
SELECT e.nombre AS establecimiento, r.periodo, r.gasto_total,
       r.presupuesto_vigente, r.supera_presupuesto
FROM dbo.Establecimiento AS e
CROSS APPLY dbo.fn_resumen_mensual(e.id, '2026-05', '2026-12') AS r
WHERE e.activo = 1
  AND r.supera_presupuesto = 1
ORDER BY e.nombre, r.periodo;
GO
