/* =============================================================================
   04_transacciones.sql  -  Demostración: transacciones (COMMIT y ROLLBACK)

   Datos FICTICIOS de demostración. SOLO para la base LOCAL GastosEnergeticos.
   Paso 2 de 4 de la cadena 03 -> 04 -> 05 -> 06. Requiere haber ejecutado el 03.

   Parte A: una transacción registra las facturas de 2026-11 de los 3
            establecimientos y el presupuesto de noviembre de Sucursal Norte; COMMIT.
   Parte B: una transacción con varias facturas, donde una viola una restricción
            (número repetido); con SET XACT_ABORT ON y TRY/CATCH se hace ROLLBACK y
            un conteo antes/después muestra que no quedó nada a medias.
   Parte C: igual que B, pero con importe 0 (viola CK_Factura_importe).

   Importes: kWh x tarifa del rango, redondeado al guaraní, con la tarifa
   residencial ANDE tomada como referencia (Gs/kWh): 0-50: 311,55; 51-150: 349,89;
   151-300: 365,45; 301-500: 403,82; 501-1.000: 420,27; más de 1.000: 435,51.
   Todo el consumo se cobra a la tarifa de su rango, sin cargos fijos ni impuestos.
   Los kWh facturados son el consumo de las lecturas de noviembre (script 03).

   Cuentas (todas en el rango de más de 1.000 kWh, 435,51 Gs/kWh):
     Casa Central    2.740 kWh x 435,51 = 1.193.297,40 -> 1.193.297 PYG
                     (presupuesto 1.200.000: no lo supera; aumento 1,14 % sobre 2026-10)
     Sucursal Norte  2.200 kWh x 435,51 =   958.122,00 ->   958.122 PYG
                     (aumento 26,07 % sobre 759.965 de 2026-10: supera el umbral de 20 %;
                      presupuesto de noviembre 1.000.000: no lo supera)
     Local Único     1.180 kWh x 435,51 =   513.901,80 ->   513.902 PYG
                     (presupuesto 500.000: lo supera; aumento 4,89 % sobre 489.949)
   Alertas esperadas con el script 06: Local Único (PRESUPUESTO) y Sucursal Norte (UMBRAL).

   Pantallas a recargar (F5): Facturas, Tablero (noviembre aparece en los gráficos) e Inicio.
   Si ya se ejecutó, el script se detiene; restaurar con db/06_seed_demo.sql.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;

-- Comprobaciones previas.
IF (SELECT COUNT(*) FROM dbo.Lectura WHERE fecha = '2026-11-02') <> 4
    THROW 50111, N'Falta el paso anterior: ejecute primero 03_procedimientos_lecturas.sql (lecturas del 2026-11-02).', 1;

IF EXISTS (SELECT 1 FROM dbo.Factura WHERE periodo = '2026-11')
   OR EXISTS (SELECT 1 FROM dbo.Presupuesto WHERE periodo = '2026-11')
    THROW 50112, N'Este script ya se ejecutó: existen facturas o presupuestos de 2026-11. Restaure los datos con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql', 1;

-- kWh del mes: consumo calculado a partir de las lecturas (no se escriben a mano).
DECLARE @cuenta TABLE (
    establecimiento_id INT PRIMARY KEY, kwh DECIMAL(12,2), tarifa DECIMAL(8,2), importe DECIMAL(14,0));

INSERT INTO @cuenta (establecimiento_id, kwh)
SELECT establecimiento_id, SUM(consumo_kwh)
FROM dbo.vw_consumo_mensual
WHERE periodo = '2026-11'
GROUP BY establecimiento_id;

UPDATE @cuenta
SET tarifa = CASE WHEN kwh <= 50   THEN 311.55
                  WHEN kwh <= 150  THEN 349.89
                  WHEN kwh <= 300  THEN 365.45
                  WHEN kwh <= 500  THEN 403.82
                  WHEN kwh <= 1000 THEN 420.27
                  ELSE 435.51 END;

UPDATE @cuenta SET importe = ROUND(kwh * tarifa, 0);

-- Decir: "El importe sale de los kWh de las lecturas por la tarifa de su rango."
SELECT e.nombre AS establecimiento, c.kwh, c.tarifa AS tarifa_Gs_kWh, c.importe AS importe_PYG
FROM @cuenta AS c JOIN dbo.Establecimiento AS e ON e.id = c.establecimiento_id
ORDER BY e.id;

/* ---------------------------------------------------------------------------
   Parte A: transacción correcta (COMMIT)
   --------------------------------------------------------------------------- */
PRINT N'--- Parte A: registro de las facturas de 2026-11 en una sola transacción ---';
DECLARE @antes INT = (SELECT COUNT(*) FROM dbo.Factura), @despues INT;

BEGIN TRY
    BEGIN TRANSACTION;

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    SELECT 1, NULL, 'DEMO-A1-0011', '2026-11', '2026-11-24', importe, kwh FROM @cuenta WHERE establecimiento_id = 1;

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    SELECT 2, 3, 'DEMO-N1-0011', '2026-11', '2026-11-24', importe, kwh FROM @cuenta WHERE establecimiento_id = 2;

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    SELECT 3, 4, 'DEMO-B1-0012', '2026-11', '2026-11-24', importe, kwh FROM @cuenta WHERE establecimiento_id = 3;

    -- Presupuesto de noviembre de Sucursal Norte (fila en Presupuesto).
    INSERT INTO dbo.Presupuesto (establecimiento_id, periodo, monto) VALUES (2, '2026-11', 1000000);

    COMMIT TRANSACTION;
    SET @despues = (SELECT COUNT(*) FROM dbo.Factura);
    PRINT N'COMMIT realizado. Facturas antes: ' + CAST(@antes AS NVARCHAR(10))
        + N'; después: ' + CAST(@despues AS NVARCHAR(10));
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ERROR en la parte A: ' + ERROR_MESSAGE();
    THROW;
END CATCH;

SELECT e.nombre AS establecimiento, f.numero, f.periodo, f.kwh_facturados, f.importe
FROM dbo.Factura AS f JOIN dbo.Establecimiento AS e ON e.id = f.establecimiento_id
WHERE f.periodo = '2026-11'
ORDER BY e.id;

/* ---------------------------------------------------------------------------
   Parte B: transacción que falla por número de factura repetido (ROLLBACK)
   Decir: "La primera factura es válida, pero la segunda repite un número del mismo
   establecimiento. Como es una sola transacción, se deshace todo."
   --------------------------------------------------------------------------- */
PRINT N'';
PRINT N'--- Parte B: transacción con número de factura repetido ---';
SET @antes = (SELECT COUNT(*) FROM dbo.Factura);
PRINT N'Facturas ANTES: ' + CAST(@antes AS NVARCHAR(10));

BEGIN TRY
    BEGIN TRANSACTION;

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    VALUES (2, 3, 'DEMO-N1-0012', '2026-11', '2026-11-24', 100000, 230.00);   -- válida

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    VALUES (2, 3, 'DEMO-N1-0011', '2026-11', '2026-11-24', 100000, 230.00);   -- número repetido

    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
    SET @despues = (SELECT COUNT(*) FROM dbo.Factura);
    PRINT N'Facturas dentro de la transacción antes del ROLLBACK: ' + CAST(@despues AS NVARCHAR(10));
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ROLLBACK realizado.';
END CATCH;
SET @despues = (SELECT COUNT(*) FROM dbo.Factura);
PRINT N'Facturas DESPUÉS: ' + CAST(@despues AS NVARCHAR(10)) + N' (debe ser igual al conteo anterior)';

/* ---------------------------------------------------------------------------
   Parte C: transacción que falla por importe 0 (ROLLBACK)
   --------------------------------------------------------------------------- */
PRINT N'';
PRINT N'--- Parte C: transacción con importe igual a cero ---';
SET @antes = (SELECT COUNT(*) FROM dbo.Factura);
PRINT N'Facturas ANTES: ' + CAST(@antes AS NVARCHAR(10));

BEGIN TRY
    BEGIN TRANSACTION;

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    VALUES (3, 4, 'DEMO-B1-0098', '2026-11', '2026-11-24', 50000, 115.00);    -- válida

    INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
    VALUES (3, 4, 'DEMO-B1-0099', '2026-11', '2026-11-24', 0, 115.00);       -- importe 0

    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ROLLBACK realizado.';
END CATCH;
SET @despues = (SELECT COUNT(*) FROM dbo.Factura);
PRINT N'Facturas DESPUÉS: ' + CAST(@despues AS NVARCHAR(10)) + N' (debe ser igual al conteo anterior)';

SELECT COUNT(*) AS facturas_de_2026_11 FROM dbo.Factura WHERE periodo = '2026-11';   -- se espera 3
GO
