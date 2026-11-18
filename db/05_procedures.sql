/* =============================================================================
   05_procedures.sql  -  Funciones y procedimientos almacenados (ADR-003 §2 y §4)
   Requiere: 02_tables.sql y 04_views.sql.   Repetible: sí (CREATE OR ALTER).
   Errores de negocio: THROW 50001..50012 con mensaje en español.
   Validación de período: mismo patrón que los CHECK de 02_tables.sql.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   fn_periodo_anterior
   Propósito: mes anterior de un período 'AAAA-MM' ('2026-01' -> '2025-12').
   RF: RF-07, RF-09.
   Parámetros: @periodo CHAR(7).  Devuelve CHAR(7); NULL si el formato es inválido.
   --------------------------------------------------------------------------- */
CREATE OR ALTER FUNCTION dbo.fn_periodo_anterior (@periodo CHAR(7))
RETURNS CHAR(7)
AS
BEGIN
    IF @periodo IS NULL
       OR @periodo NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]'
       OR RIGHT(@periodo, 2) NOT BETWEEN '01' AND '12'
        RETURN NULL;

    RETURN CONVERT(CHAR(7), DATEADD(MONTH, -1, CAST(@periodo + '-01' AS DATE)), 126);
END;
GO

/* ---------------------------------------------------------------------------
   fn_presupuesto_vigente
   Propósito: presupuesto aplicable a un establecimiento en un período.
   RF: RF-08, RF-09.
   Regla: fila de Presupuesto (E, P) si existe; si no, Establecimiento.presupuesto_mensual;
          si ambos son NULL, devuelve NULL (no se evalúa alerta PRESUPUESTO).
   Parámetros: @establecimiento_id INT, @periodo CHAR(7).  Devuelve DECIMAL(14,0).
   --------------------------------------------------------------------------- */
CREATE OR ALTER FUNCTION dbo.fn_presupuesto_vigente (@establecimiento_id INT, @periodo CHAR(7))
RETURNS DECIMAL(14,0)
AS
BEGIN
    DECLARE @monto DECIMAL(14,0);

    SELECT @monto = p.monto
    FROM dbo.Presupuesto AS p
    WHERE p.establecimiento_id = @establecimiento_id
      AND p.periodo = @periodo;

    IF @monto IS NULL
        SELECT @monto = e.presupuesto_mensual
        FROM dbo.Establecimiento AS e
        WHERE e.id = @establecimiento_id;

    RETURN @monto;
END;
GO

/* ---------------------------------------------------------------------------
   sp_registrar_lectura
   Propósito: única vía de inserción de lecturas; aplica la regla de RF-03.
   RF: RF-03.
   Parámetros: @medidor_id, @fecha, @valor_kwh, @es_reinicio = 0, @observacion = NULL.
   Resultado: un result set con la columna id de la lectura creada.
   Errores: 50001 medidor inexistente/inactivo; 50002 fecha duplicada;
            50003 valor menor a la lectura anterior sin reinicio;
            50004 valor mayor a la lectura posterior (si la posterior no es reinicio).
   Concurrencia: la fila del medidor se bloquea (UPDLOCK, HOLDLOCK) durante la
   transacción, lo que serializa los registros de un mismo medidor.
   --------------------------------------------------------------------------- */
CREATE OR ALTER PROCEDURE dbo.sp_registrar_lectura
    @medidor_id  INT,
    @fecha       DATE,
    @valor_kwh   DECIMAL(12,2),
    @es_reinicio BIT = 0,
    @observacion NVARCHAR(300) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    SET @es_reinicio = ISNULL(@es_reinicio, 0);

    BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @activo BIT;
    SELECT @activo = m.activo
    FROM dbo.Medidor AS m WITH (UPDLOCK, HOLDLOCK)
    WHERE m.id = @medidor_id;

    IF @activo IS NULL OR @activo = 0
        THROW 50001, N'El medidor indicado no existe o está inactivo.', 1;

    IF EXISTS (SELECT 1 FROM dbo.Lectura WHERE medidor_id = @medidor_id AND fecha = @fecha)
        THROW 50002, N'Ya existe una lectura registrada para ese medidor en esa fecha.', 1;

    DECLARE @valor_anterior DECIMAL(12,2), @valor_posterior DECIMAL(12,2), @posterior_reinicio BIT;

    SELECT TOP (1) @valor_anterior = valor_kwh
    FROM dbo.Lectura
    WHERE medidor_id = @medidor_id AND fecha < @fecha
    ORDER BY fecha DESC;

    SELECT TOP (1) @valor_posterior = valor_kwh, @posterior_reinicio = es_reinicio
    FROM dbo.Lectura
    WHERE medidor_id = @medidor_id AND fecha > @fecha
    ORDER BY fecha ASC;

    IF @es_reinicio = 0 AND @valor_anterior IS NOT NULL AND @valor_kwh < @valor_anterior
        THROW 50003, N'El valor es menor que la lectura anterior del medidor. Si el medidor fue reiniciado o reemplazado, marque la lectura como reinicio.', 1;

    IF @valor_posterior IS NOT NULL AND @posterior_reinicio = 0 AND @valor_kwh > @valor_posterior
        THROW 50004, N'El valor es mayor que la lectura posterior ya registrada para este medidor.', 1;

    INSERT INTO dbo.Lectura (medidor_id, fecha, valor_kwh, es_reinicio, observacion)
    VALUES (@medidor_id, @fecha, @valor_kwh, @es_reinicio, @observacion);

    DECLARE @id INT = SCOPE_IDENTITY();

    COMMIT TRANSACTION;

    SELECT @id AS id;
    END TRY
    BEGIN CATCH
        -- Se revierte la transacción y se relanza el mismo error (número y mensaje).
        -- Si se llamó dentro de una transacción externa, esta también se revierte.
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO

/* ---------------------------------------------------------------------------
   sp_comparar_periodos
   Propósito: compara gasto y consumo de un establecimiento entre dos períodos.
   RF: RF-07.
   Parámetros: @establecimiento_id, @periodo_a, @periodo_b.
   Resultado: una fila; variacion_* = (b - a) respecto de a; NULL si a es 0 o NULL.
   El gasto sin facturas es 0; el consumo sin lecturas calculables es NULL.
   Errores: 50010 período inválido; 50011 establecimiento inexistente.
   --------------------------------------------------------------------------- */
CREATE OR ALTER PROCEDURE dbo.sp_comparar_periodos
    @establecimiento_id INT,
    @periodo_a          CHAR(7),
    @periodo_b          CHAR(7)
AS
BEGIN
    SET NOCOUNT ON;

    IF @periodo_a IS NULL OR @periodo_a NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR RIGHT(@periodo_a, 2) NOT BETWEEN '01' AND '12'
       OR @periodo_b IS NULL OR @periodo_b NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR RIGHT(@periodo_b, 2) NOT BETWEEN '01' AND '12'
        THROW 50010, N'El período debe tener el formato AAAA-MM (por ejemplo, 2026-06).', 1;

    IF NOT EXISTS (SELECT 1 FROM dbo.Establecimiento WHERE id = @establecimiento_id)
        THROW 50011, N'El establecimiento indicado no existe.', 1;

    DECLARE @gasto_a DECIMAL(18,0), @gasto_b DECIMAL(18,0), @consumo_a DECIMAL(18,2), @consumo_b DECIMAL(18,2);

    SELECT @gasto_a = ISNULL(SUM(importe), 0) FROM dbo.Factura WHERE establecimiento_id = @establecimiento_id AND periodo = @periodo_a;
    SELECT @gasto_b = ISNULL(SUM(importe), 0) FROM dbo.Factura WHERE establecimiento_id = @establecimiento_id AND periodo = @periodo_b;
    SELECT @consumo_a = SUM(consumo_kwh) FROM dbo.vw_consumo_mensual WHERE establecimiento_id = @establecimiento_id AND periodo = @periodo_a;
    SELECT @consumo_b = SUM(consumo_kwh) FROM dbo.vw_consumo_mensual WHERE establecimiento_id = @establecimiento_id AND periodo = @periodo_b;

    SELECT
        @establecimiento_id AS establecimiento_id,
        @periodo_a          AS periodo_a,
        @periodo_b          AS periodo_b,
        @gasto_a            AS gasto_a,
        @gasto_b            AS gasto_b,
        @gasto_b - @gasto_a AS variacion_abs,
        CASE WHEN @gasto_a = 0 THEN NULL
             ELSE CAST(ROUND((@gasto_b - @gasto_a) * 100.0 / @gasto_a, 2) AS DECIMAL(12,2)) END AS variacion_pct,
        @consumo_a          AS consumo_a,
        @consumo_b          AS consumo_b,
        CASE WHEN @consumo_a IS NULL OR @consumo_a = 0 OR @consumo_b IS NULL THEN NULL
             ELSE CAST(ROUND((@consumo_b - @consumo_a) * 100.0 / @consumo_a, 2) AS DECIMAL(12,2)) END AS variacion_consumo_pct;
END;
GO

/* ---------------------------------------------------------------------------
   sp_comparar_sucursales
   Propósito: compara el gasto de las sucursales activas de un comercio en un
              período frente al período anterior.
   RF: RF-07.
   Parámetros: @comercio_id, @periodo.
   Resultado: una fila por establecimiento activo del comercio.
   Errores: 50010 período inválido; 50011 comercio inexistente.
   --------------------------------------------------------------------------- */
CREATE OR ALTER PROCEDURE dbo.sp_comparar_sucursales
    @comercio_id INT,
    @periodo     CHAR(7)
AS
BEGIN
    SET NOCOUNT ON;

    IF @periodo IS NULL OR @periodo NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR RIGHT(@periodo, 2) NOT BETWEEN '01' AND '12'
        THROW 50010, N'El período debe tener el formato AAAA-MM (por ejemplo, 2026-06).', 1;

    IF NOT EXISTS (SELECT 1 FROM dbo.Comercio WHERE id = @comercio_id)
        THROW 50011, N'El comercio indicado no existe.', 1;

    DECLARE @anterior CHAR(7) = dbo.fn_periodo_anterior(@periodo);

    SELECT
        e.id                                   AS establecimiento_id,
        e.nombre,
        e.sucursal,
        x.gasto_periodo,
        x.gasto_anterior,
        x.gasto_periodo - x.gasto_anterior     AS variacion_abs,
        CASE WHEN x.gasto_anterior = 0 THEN NULL
             ELSE CAST(ROUND((x.gasto_periodo - x.gasto_anterior) * 100.0 / x.gasto_anterior, 2) AS DECIMAL(12,2)) END AS variacion_pct,
        k.consumo_kwh
    FROM dbo.Establecimiento AS e
    CROSS APPLY (
        SELECT
            CAST(ISNULL(SUM(CASE WHEN f.periodo = @periodo  THEN f.importe END), 0) AS DECIMAL(18,0)) AS gasto_periodo,
            CAST(ISNULL(SUM(CASE WHEN f.periodo = @anterior THEN f.importe END), 0) AS DECIMAL(18,0)) AS gasto_anterior
        FROM dbo.Factura AS f
        WHERE f.establecimiento_id = e.id AND f.periodo IN (@periodo, @anterior)
    ) AS x
    OUTER APPLY (
        SELECT SUM(cm.consumo_kwh) AS consumo_kwh
        FROM dbo.vw_consumo_mensual AS cm
        WHERE cm.establecimiento_id = e.id AND cm.periodo = @periodo
    ) AS k
    WHERE e.comercio_id = @comercio_id AND e.activo = 1
    ORDER BY e.nombre, e.sucursal;
END;
GO

/* ---------------------------------------------------------------------------
   sp_calcular_alertas
   Propósito: genera alertas PRESUPUESTO y UMBRAL de un período (idempotente).
   RF: RF-08, RF-09.  Reglas: ADR-002 y ADR-003 (comparación estricta).
   Parámetros: @periodo, @establecimiento_id = NULL (NULL = todos los activos).
   Resultado: las filas insertadas en esta ejecución (id, establecimiento_id,
              periodo, tipo, mensaje, generada_en). Si ya existían, no devuelve nada.
   Errores: 50010 período inválido; 50011 establecimiento inexistente.
   --------------------------------------------------------------------------- */
CREATE OR ALTER PROCEDURE dbo.sp_calcular_alertas
    @periodo            CHAR(7),
    @establecimiento_id INT = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @periodo IS NULL OR @periodo NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR RIGHT(@periodo, 2) NOT BETWEEN '01' AND '12'
        THROW 50010, N'El período debe tener el formato AAAA-MM (por ejemplo, 2026-06).', 1;

    IF @establecimiento_id IS NOT NULL
       AND NOT EXISTS (SELECT 1 FROM dbo.Establecimiento WHERE id = @establecimiento_id)
        THROW 50011, N'El establecimiento indicado no existe.', 1;

    DECLARE @anterior CHAR(7) = dbo.fn_periodo_anterior(@periodo);

    -- Datos base por establecimiento activo.
    SELECT
        e.id                                  AS establecimiento_id,
        e.umbral_pct_aumento                  AS umbral,
        dbo.fn_presupuesto_vigente(e.id, @periodo) AS presupuesto,
        CAST(ISNULL(SUM(CASE WHEN f.periodo = @periodo  THEN f.importe END), 0) AS DECIMAL(18,0)) AS gasto,
        CAST(ISNULL(SUM(CASE WHEN f.periodo = @anterior THEN f.importe END), 0) AS DECIMAL(18,0)) AS gasto_anterior
    INTO #base
    FROM dbo.Establecimiento AS e
    LEFT JOIN dbo.Factura AS f
           ON f.establecimiento_id = e.id AND f.periodo IN (@periodo, @anterior)
    WHERE e.activo = 1
      AND (@establecimiento_id IS NULL OR e.id = @establecimiento_id)
    GROUP BY e.id, e.umbral_pct_aumento;

    DECLARE @nuevas TABLE (
        id INT, establecimiento_id INT, periodo CHAR(7), tipo VARCHAR(20),
        mensaje NVARCHAR(300), generada_en DATETIME2(0)
    );

    BEGIN TRY
    BEGIN TRANSACTION;

    -- PRESUPUESTO: gasto > presupuesto vigente.
    INSERT INTO dbo.Alerta (establecimiento_id, periodo, tipo, mensaje)
    OUTPUT inserted.id, inserted.establecimiento_id, inserted.periodo, inserted.tipo, inserted.mensaje, inserted.generada_en
    INTO @nuevas
    SELECT
        b.establecimiento_id, @periodo, 'PRESUPUESTO',
        N'Gasto de ' + REPLACE(FORMAT(b.gasto, 'N0', 'en-US'), ',', '.') + N' PYG supera el presupuesto de '
            + REPLACE(FORMAT(b.presupuesto, 'N0', 'en-US'), ',', '.') + N' PYG en el período ' + @periodo + N'.'
    FROM #base AS b
    WHERE b.presupuesto IS NOT NULL
      AND b.gasto > b.presupuesto
      AND NOT EXISTS (
          SELECT 1 FROM dbo.Alerta AS a WITH (UPDLOCK, HOLDLOCK)
          WHERE a.establecimiento_id = b.establecimiento_id AND a.periodo = @periodo AND a.tipo = 'PRESUPUESTO');

    -- UMBRAL: aumento porcentual respecto del mes anterior > umbral del establecimiento.
    INSERT INTO dbo.Alerta (establecimiento_id, periodo, tipo, mensaje)
    OUTPUT inserted.id, inserted.establecimiento_id, inserted.periodo, inserted.tipo, inserted.mensaje, inserted.generada_en
    INTO @nuevas
    SELECT
        b.establecimiento_id, @periodo, 'UMBRAL',
        N'El gasto aumentó '
            + REPLACE(REPLACE(REPLACE(FORMAT(CAST(ROUND((b.gasto - b.gasto_anterior) * 100.0 / b.gasto_anterior, 2) AS DECIMAL(12,2)), 'N2', 'en-US'), ',', '#'), '.', ','), '#', '.')
            + N' % respecto de ' + @anterior + N' (de ' + REPLACE(FORMAT(b.gasto_anterior, 'N0', 'en-US'), ',', '.')
            + N' PYG a ' + REPLACE(FORMAT(b.gasto, 'N0', 'en-US'), ',', '.')
            + N' PYG), por encima del umbral de '
            + REPLACE(REPLACE(REPLACE(FORMAT(b.umbral, 'N2', 'en-US'), ',', '#'), '.', ','), '#', '.') + N' %.'
    FROM #base AS b
    WHERE b.gasto_anterior > 0
      AND (b.gasto - b.gasto_anterior) * 100.0 / b.gasto_anterior > b.umbral
      AND NOT EXISTS (
          SELECT 1 FROM dbo.Alerta AS a WITH (UPDLOCK, HOLDLOCK)
          WHERE a.establecimiento_id = b.establecimiento_id AND a.periodo = @periodo AND a.tipo = 'UMBRAL');

    COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;

    SELECT id, establecimiento_id, periodo, tipo, mensaje, generada_en
    FROM @nuevas
    ORDER BY id;
END;
GO

/* ---------------------------------------------------------------------------
   sp_reporte_consolidado
   Propósito: reporte por establecimiento y período (base de la exportación CSV).
   RF: RF-11 (también RF-05, RF-06, RF-08, RF-09).
   Parámetros: @desde CHAR(7), @hasta CHAR(7), @comercio_id = NULL (todos).
   Resultado: una fila por establecimiento y período con gasto o consumo, ordenada
              por comercio, establecimiento y período. gasto_total es 0 si no hay
              facturas; consumo_kwh y costo_estimado son NULL si no hay dato.
   Errores: 50010 período inválido; 50011 comercio inexistente;
            50012 @desde mayor que @hasta.
   --------------------------------------------------------------------------- */
CREATE OR ALTER PROCEDURE dbo.sp_reporte_consolidado
    @desde       CHAR(7),
    @hasta       CHAR(7),
    @comercio_id INT = NULL
AS
BEGIN
    SET NOCOUNT ON;

    IF @desde IS NULL OR @desde NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR RIGHT(@desde, 2) NOT BETWEEN '01' AND '12'
       OR @hasta IS NULL OR @hasta NOT LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR RIGHT(@hasta, 2) NOT BETWEEN '01' AND '12'
        THROW 50010, N'El período debe tener el formato AAAA-MM (por ejemplo, 2026-06).', 1;

    IF @comercio_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM dbo.Comercio WHERE id = @comercio_id)
        THROW 50011, N'El comercio indicado no existe.', 1;

    IF @desde > @hasta
        THROW 50012, N'El período inicial no puede ser posterior al período final.', 1;

    ;WITH ep AS (
        SELECT establecimiento_id, periodo FROM dbo.vw_gasto_mensual
        UNION
        SELECT establecimiento_id, periodo FROM dbo.vw_costo_estimado_mensual
    )
    SELECT
        c.nombre                                 AS comercio,
        e.nombre                                 AS establecimiento,
        e.sucursal,
        ep.periodo,
        CAST(ISNULL(g.gasto_total, 0) AS DECIMAL(18,0)) AS gasto_total,
        ce.consumo_kwh,
        ce.costo_estimado,
        dbo.fn_presupuesto_vigente(e.id, ep.periodo)    AS presupuesto_vigente,
        (SELECT COUNT(*) FROM dbo.Alerta AS a
          WHERE a.establecimiento_id = e.id AND a.periodo = ep.periodo) AS cantidad_alertas
    FROM ep
    JOIN dbo.Establecimiento AS e ON e.id = ep.establecimiento_id
    JOIN dbo.Comercio        AS c ON c.id = e.comercio_id
    LEFT JOIN dbo.vw_gasto_mensual           AS g  ON g.establecimiento_id  = ep.establecimiento_id AND g.periodo  = ep.periodo
    LEFT JOIN dbo.vw_costo_estimado_mensual  AS ce ON ce.establecimiento_id = ep.establecimiento_id AND ce.periodo = ep.periodo
    WHERE ep.periodo BETWEEN @desde AND @hasta
      AND (@comercio_id IS NULL OR e.comercio_id = @comercio_id)
    ORDER BY c.nombre, e.nombre, ep.periodo;
END;
GO

PRINT '05_procedures.sql: 2 funciones y 5 procedimientos creados.';
GO
