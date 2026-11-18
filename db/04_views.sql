/* =============================================================================
   04_views.sql  -  Vistas de consumo y gasto (ADR-003 §3)
   Requiere: 02_tables.sql.   Repetible: sí (CREATE OR ALTER).
   Sin WITH SCHEMABINDING (impediría que 02_tables.sql recree las tablas).
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   vw_consumo_lectura
   Propósito: consumo de cada lectura respecto de la anterior del mismo medidor.
   RF: RF-03, RF-05.
   Reglas (ADR-003): reinicio -> valor_kwh; primera lectura -> NULL;
   resto -> valor_kwh - valor de la lectura anterior.
   El período es el mes de la propia lectura (regla D-2).
   --------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_consumo_lectura
AS
SELECT
    l.id                            AS lectura_id,
    l.medidor_id,
    m.establecimiento_id,
    e.comercio_id,
    l.fecha,
    CONVERT(CHAR(7), l.fecha, 126)  AS periodo,
    l.valor_kwh,
    l.es_reinicio,
    l.fecha_anterior,
    l.valor_anterior_kwh,
    CASE
        WHEN l.es_reinicio = 1          THEN l.valor_kwh
        WHEN l.fecha_anterior IS NULL   THEN NULL
        ELSE l.valor_kwh - l.valor_anterior_kwh
    END                             AS consumo_kwh
FROM (
    SELECT
        id, medidor_id, fecha, valor_kwh, es_reinicio,
        LAG(fecha)     OVER (PARTITION BY medidor_id ORDER BY fecha) AS fecha_anterior,
        LAG(valor_kwh) OVER (PARTITION BY medidor_id ORDER BY fecha) AS valor_anterior_kwh
    FROM dbo.Lectura
) AS l
JOIN dbo.Medidor         AS m ON m.id = l.medidor_id
JOIN dbo.Establecimiento AS e ON e.id = m.establecimiento_id;
GO

/* ---------------------------------------------------------------------------
   vw_consumo_mensual
   Propósito: consumo (kWh) por medidor y período; suma los consumos no nulos.
   RF: RF-05, RF-06.
   --------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_consumo_mensual
AS
SELECT
    establecimiento_id,
    comercio_id,
    medidor_id,
    periodo,
    SUM(consumo_kwh) AS consumo_kwh
FROM dbo.vw_consumo_lectura
WHERE consumo_kwh IS NOT NULL
GROUP BY establecimiento_id, comercio_id, medidor_id, periodo;
GO

/* ---------------------------------------------------------------------------
   vw_gasto_mensual
   Propósito: importe facturado por establecimiento y período.
   RF: RF-06, RF-07.
   --------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_gasto_mensual
AS
SELECT
    f.establecimiento_id,
    e.comercio_id,
    f.periodo,
    SUM(f.importe)         AS gasto_total,
    SUM(f.kwh_facturados)  AS kwh_facturados_total,
    COUNT(*)               AS cantidad_facturas
FROM dbo.Factura AS f
JOIN dbo.Establecimiento AS e ON e.id = f.establecimiento_id
GROUP BY f.establecimiento_id, e.comercio_id, f.periodo;
GO

/* ---------------------------------------------------------------------------
   vw_costo_estimado_mensual
   Propósito: costo estimado = consumo del período x precio por kWh de referencia.
   RF: RF-05.
   Regla D-1 (ADR-003): precio de referencia = importe / kwh_facturados de la
   factura más reciente del establecimiento con kwh_facturados > 0 y
   periodo <= P (mayor periodo; luego mayor fecha_emision; luego mayor id).
   El costo se calcula como ROUND(consumo * importe / kwh_facturados, 0)
   (equivale a consumo * precio, multiplicando primero para no perder precisión).
   El consumo suma todos los medidores del establecimiento.
   Es un valor orientativo; el gasto real es la suma de facturas.
   --------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_costo_estimado_mensual
AS
SELECT
    c.establecimiento_id,
    c.comercio_id,
    c.periodo,
    c.consumo_kwh,
    CAST(ref.importe / ref.kwh_facturados AS DECIMAL(18,4)) AS precio_kwh_referencia,
    CAST(ROUND(c.consumo_kwh * ref.importe / ref.kwh_facturados, 0) AS DECIMAL(18,0)) AS costo_estimado
FROM (
    SELECT establecimiento_id, comercio_id, periodo, SUM(consumo_kwh) AS consumo_kwh
    FROM dbo.vw_consumo_mensual
    GROUP BY establecimiento_id, comercio_id, periodo
) AS c
OUTER APPLY (
    SELECT TOP (1) f.importe, f.kwh_facturados
    FROM dbo.Factura AS f
    WHERE f.establecimiento_id = c.establecimiento_id
      AND f.kwh_facturados > 0
      AND f.periodo <= c.periodo
    ORDER BY f.periodo DESC, f.fecha_emision DESC, f.id DESC
) AS ref;
GO

PRINT '04_views.sql: 4 vistas creadas.';
GO
