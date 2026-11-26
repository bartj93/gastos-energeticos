/* =============================================================================
   08_restricciones.sql  -  Demostración: la base rechaza datos inválidos

   Datos FICTICIOS de demostración. No deja nada guardado: cada intento se hace
   dentro de una transacción que se revierte, y al final se compara el conteo de
   filas antes y después. Puede ejecutarse en cualquier momento.

   Decir: "Las reglas no dependen de la aplicación: la propia base las exige con
   restricciones UNIQUE, CHECK y de clave foránea."
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;

IF NOT EXISTS (SELECT 1 FROM dbo.Medidor WHERE codigo = 'DEMO-A-001')
    THROW 50141, N'No se encontraron los datos de demostración. Restaure con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql', 1;

DECLARE @f0 INT = (SELECT COUNT(*) FROM dbo.Factura);
DECLARE @m0 INT = (SELECT COUNT(*) FROM dbo.Medidor);
DECLARE @p0 INT = (SELECT COUNT(*) FROM dbo.Presupuesto);

PRINT N'--- 1. Factura con número repetido en el mismo establecimiento (UNIQUE) ---';
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT INTO dbo.Factura (establecimiento_id, numero, periodo, fecha_emision, importe)
    VALUES (1, 'DEMO-A1-0010', '2026-10', '2026-10-28', 1000000);
    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
PRINT N'--- 2. Factura con importe 0 (CHECK importe > 0) ---';
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT INTO dbo.Factura (establecimiento_id, numero, periodo, fecha_emision, importe)
    VALUES (1, 'DEMO-A1-0097', '2026-10', '2026-10-28', 0);
    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
PRINT N'--- 3. Factura con período mal formado ''2026-13'' (CHECK de período) ---';
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT INTO dbo.Factura (establecimiento_id, numero, periodo, fecha_emision, importe)
    VALUES (1, 'DEMO-A1-0098', '2026-13', '2026-10-28', 1000000);
    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
PRINT N'--- 4. Medidor con código repetido (UNIQUE global del código) ---';
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT INTO dbo.Medidor (establecimiento_id, codigo, descripcion)
    VALUES (3, 'DEMO-A-001', N'Medidor repetido (ficticio)');
    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
PRINT N'--- 5. Presupuesto duplicado para el mismo establecimiento y período (UNIQUE) ---';
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT INTO dbo.Presupuesto (establecimiento_id, periodo, monto) VALUES (2, '2026-05', 900000);
    COMMIT TRANSACTION;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
PRINT N'--- Comprobación: no quedó nada guardado ---';
SELECT (SELECT COUNT(*) FROM dbo.Factura)     - @f0 AS facturas_nuevas,      -- 0
       (SELECT COUNT(*) FROM dbo.Medidor)     - @m0 AS medidores_nuevos,     -- 0
       (SELECT COUNT(*) FROM dbo.Presupuesto) - @p0 AS presupuestos_nuevos;  -- 0
GO
