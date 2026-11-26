/* =============================================================================
   05_trigger_auditoria.sql  -  Demostración: trigger tr_Factura_auditoria

   Datos FICTICIOS de demostración. SOLO para la base LOCAL GastosEnergeticos.
   Paso 3 de 4 de la cadena 03 -> 04 -> 05 -> 06. Requiere haber ejecutado el 04.

   Historia que se muestra (efecto neto sobre los datos de noviembre: ninguno):
   1. Se carga por error una segunda factura de Local Único (DEMO-B1-0013) con un
      dígito de más en el importe: 5.139.020 en lugar de 513.902. El INSERT no se
      audita (el trigger cubre solo UPDATE y DELETE).
   2. Se corrige el importe con UPDATE: 5.139.020 -> 513.902. El trigger registra el
      valor anterior y el nuevo en auditoria.FacturaCambio.
   3. Al revisar, se advierte que esa factura repite la DEMO-B1-0012 ya registrada
      (cargo duplicado). Se elimina con DELETE y el trigger conserva su registro.

   Pantalla a recargar (F5): Facturas (la factura DEMO-B1-0013 aparece y desaparece;
   al final quedan solo las 3 facturas de noviembre del script 04).
   Si ya se ejecutó, el script se detiene; restaurar con db/06_seed_demo.sql.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;

-- Comprobaciones previas.
IF (SELECT COUNT(*) FROM dbo.Factura WHERE periodo = '2026-11') <> 3
    THROW 50121, N'Falta el paso anterior: ejecute primero 04_transacciones.sql (3 facturas de 2026-11).', 1;

IF EXISTS (SELECT 1 FROM auditoria.FacturaCambio WHERE numero = 'DEMO-B1-0013')
   OR EXISTS (SELECT 1 FROM dbo.Factura WHERE numero = 'DEMO-B1-0013')
    THROW 50122, N'Este script ya se ejecutó (existe la factura DEMO-B1-0013 o su auditoría). Restaure los datos con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql', 1;

DECLARE @id INT;

PRINT N'--- 1. Carga por error de una factura duplicada con importe mal digitado ---';
INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados)
VALUES (3, 4, 'DEMO-B1-0013', '2026-11', '2026-11-24', 5139020, 1180.00);
SET @id = SCOPE_IDENTITY();

SELECT numero, periodo, kwh_facturados, importe FROM dbo.Factura
WHERE periodo = '2026-11' AND establecimiento_id = 3 ORDER BY id;

PRINT N'';
PRINT N'--- 2. UPDATE: corrección del importe (5.139.020 -> 513.902) ---';
UPDATE dbo.Factura SET importe = 513902 WHERE id = @id;

PRINT N'';
PRINT N'--- 3. DELETE: se elimina la factura duplicada ---';
DELETE FROM dbo.Factura WHERE id = @id;

PRINT N'';
PRINT N'--- Registro de auditoría generado por el trigger ---';
-- Decir: "El trigger guardó el valor anterior y el nuevo del UPDATE, y el valor
-- anterior del DELETE, junto con el usuario y la fecha."
SELECT id, accion, factura_id, numero, periodo_anterior, periodo_nuevo,
       importe_anterior, importe_nuevo, kwh_anterior, kwh_nuevo, usuario, fecha
FROM auditoria.FacturaCambio
WHERE numero = 'DEMO-B1-0013'
ORDER BY id;

-- Estado final: solo las 3 facturas de noviembre del script 04.
SELECT e.nombre AS establecimiento, f.numero, f.periodo, f.kwh_facturados, f.importe
FROM dbo.Factura AS f JOIN dbo.Establecimiento AS e ON e.id = f.establecimiento_id
WHERE f.periodo = '2026-11'
ORDER BY e.id, f.id;
GO
