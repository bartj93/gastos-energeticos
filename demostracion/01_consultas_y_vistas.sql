/* =============================================================================
   01_consultas_y_vistas.sql  -  Demostración: consultas, vistas, JOIN, agregación
                                 y estructuras de control (SOLO LECTURA)

   Datos FICTICIOS de demostración. No modifica ninguna tabla.
   Base: GastosEnergeticos (SQL Server local). Puede ejecutarse en cualquier
   momento, antes o después de los demás scripts de esta carpeta.
   Pantallas relacionadas: Inicio y Tablero (los mismos datos que se consultan aquí).
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   1. vw_consumo_lectura
   Decir: "El consumo no se guarda; la vista lo calcula como la diferencia entre
   lecturas consecutivas del mismo medidor. En un reinicio de medidor, el consumo
   es el valor de la lectura (ver DEMO-A-002 el 2026-08-02)."
   --------------------------------------------------------------------------- */
SELECT m.codigo AS medidor, v.fecha, v.valor_kwh, v.valor_anterior_kwh,
       v.es_reinicio, v.consumo_kwh
FROM dbo.vw_consumo_lectura AS v
JOIN dbo.Medidor AS m ON m.id = v.medidor_id
WHERE v.periodo >= '2026-07'
ORDER BY m.codigo, v.fecha;

/* ---------------------------------------------------------------------------
   2. vw_consumo_mensual
   Decir: "Agrupa el consumo por medidor y por mes."
   --------------------------------------------------------------------------- */
SELECT m.codigo AS medidor, v.periodo, v.consumo_kwh
FROM dbo.vw_consumo_mensual AS v
JOIN dbo.Medidor AS m ON m.id = v.medidor_id
WHERE v.periodo >= '2026-08'
ORDER BY m.codigo, v.periodo;

/* ---------------------------------------------------------------------------
   3. vw_gasto_mensual
   Decir: "Suma las facturas por establecimiento y período. Local Único en 2026-07
   tiene dos facturas en el mismo mes."
   --------------------------------------------------------------------------- */
SELECT e.nombre AS establecimiento, g.periodo, g.cantidad_facturas,
       g.kwh_facturados_total, g.gasto_total
FROM dbo.vw_gasto_mensual AS g
JOIN dbo.Establecimiento AS e ON e.id = g.establecimiento_id
WHERE g.periodo >= '2026-07'
ORDER BY e.nombre, g.periodo;

/* ---------------------------------------------------------------------------
   4. vw_costo_estimado_mensual
   Decir: "Estima el costo del consumo de las lecturas usando el precio por kWh de
   la última factura disponible. Es un valor orientativo; el gasto real es la
   suma de las facturas."
   --------------------------------------------------------------------------- */
SELECT e.nombre AS establecimiento, c.periodo, c.consumo_kwh,
       c.precio_kwh_referencia, c.costo_estimado
FROM dbo.vw_costo_estimado_mensual AS c
JOIN dbo.Establecimiento AS e ON e.id = c.establecimiento_id
WHERE c.periodo >= '2026-08'
ORDER BY e.nombre, c.periodo;

/* ---------------------------------------------------------------------------
   5. JOIN entre tablas (Comercio - Establecimiento - Factura)
   Decir: "Cada factura pertenece a un establecimiento y cada establecimiento a un
   comercio; el JOIN recorre esas relaciones."
   --------------------------------------------------------------------------- */
SELECT c.nombre AS comercio, e.sucursal, f.numero, f.periodo,
       f.fecha_emision, f.kwh_facturados, f.importe
FROM dbo.Factura AS f
JOIN dbo.Establecimiento AS e ON e.id = f.establecimiento_id
JOIN dbo.Comercio        AS c ON c.id = e.comercio_id
WHERE f.periodo >= '2026-09'
ORDER BY c.nombre, e.sucursal, f.periodo, f.numero;

/* ---------------------------------------------------------------------------
   6. Agregación por comercio (GROUP BY)
   Decir: "Gasto total y promedio mensual por comercio en el semestre mayo-octubre."
   --------------------------------------------------------------------------- */
SELECT c.nombre AS comercio,
       COUNT(*)                                     AS facturas,
       SUM(f.importe)                               AS gasto_total_PYG,
       CAST(SUM(f.importe) / 6.0 AS DECIMAL(14,0))  AS promedio_mensual_PYG
FROM dbo.Factura AS f
JOIN dbo.Establecimiento AS e ON e.id = f.establecimiento_id
JOIN dbo.Comercio        AS c ON c.id = e.comercio_id
WHERE f.periodo BETWEEN '2026-05' AND '2026-10'
GROUP BY c.nombre
ORDER BY c.nombre;
GO

/* ---------------------------------------------------------------------------
   7. Estructuras de control: WHILE, IF y CASE
   Decir: "Un WHILE recorre los meses de agosto a octubre; dentro, un IF calcula la
   variación respecto del mes anterior y un CASE la clasifica. Solo imprime."
   --------------------------------------------------------------------------- */
DECLARE @periodo CHAR(7) = '2026-08';
DECLARE @gasto DECIMAL(18,0), @anterior DECIMAL(18,0), @variacion DECIMAL(9,2);

WHILE @periodo <= '2026-10'
BEGIN
    SELECT @gasto = ISNULL(SUM(importe), 0) FROM dbo.Factura WHERE periodo = @periodo;
    SELECT @anterior = ISNULL(SUM(importe), 0) FROM dbo.Factura
        WHERE periodo = dbo.fn_periodo_anterior(@periodo);

    IF @anterior > 0
        SET @variacion = (@gasto - @anterior) * 100.0 / @anterior;
    ELSE
        SET @variacion = NULL;

    PRINT N'Período ' + @periodo + N': gasto total ' + FORMAT(@gasto, 'N0', 'en-US')
        + N' PYG, variación respecto del mes anterior: '
        + ISNULL(CAST(@variacion AS NVARCHAR(20)) + N' %', N'sin dato')
        + N' (' + CASE WHEN @variacion IS NULL THEN N'sin comparación'
                       WHEN @variacion > 10     THEN N'aumento notable'
                       WHEN @variacion < -10    THEN N'disminución notable'
                       ELSE N'variación moderada' END + N')';

    SET @periodo = CONVERT(CHAR(7), DATEADD(MONTH, 1, CAST(@periodo + '-01' AS DATE)), 126);
END;
GO
