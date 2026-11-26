/* =============================================================================
   06_alertas_cursor.sql  -  Demostración: alertas con cursor e idempotencia

   Datos FICTICIOS de demostración. SOLO para la base LOCAL GastosEnergeticos.
   Paso 4 de 4 de la cadena 03 -> 04 -> 05 -> 06. Requiere haber ejecutado el 05.

   Qué hace:
   1. Ejecuta sp_calcular_alertas_todos para 2026-11. Ese procedimiento recorre con
      un cursor los establecimientos activos y delega en sp_calcular_alertas.
   2. Lo ejecuta de nuevo: no devuelve filas ni duplica alertas (idempotente).
   3. Cursor propio: recorre los establecimientos activos e imprime el gasto de
      noviembre frente al presupuesto vigente.

   Alertas esperadas (reglas: gasto > presupuesto vigente; aumento > umbral de 20 %):
   - Demo B - Local Único   PRESUPUESTO: 513.902 > 500.000.
   - Demo A - Sucursal Norte  UMBRAL: 759.965 -> 958.122 (+26,07 %).
   Casa Central no genera alerta (1.193.297 < 1.200.000; aumento 1,14 %).

   Pantallas a recargar (F5): Alertas e Inicio.
   Si ya se ejecutó, el script se detiene; restaurar con db/06_seed_demo.sql.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;

-- Comprobaciones previas.
IF NOT EXISTS (SELECT 1 FROM auditoria.FacturaCambio WHERE numero = 'DEMO-B1-0013' AND accion = 'DELETE')
   OR (SELECT COUNT(*) FROM dbo.Factura WHERE periodo = '2026-11') <> 3
    THROW 50131, N'Falta el paso anterior: ejecute primero 05_trigger_auditoria.sql.', 1;

IF EXISTS (SELECT 1 FROM dbo.Alerta WHERE periodo = '2026-11')
    THROW 50132, N'Este script ya se ejecutó: existen alertas de 2026-11. Restaure los datos con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql', 1;

PRINT N'--- 1. Primera ejecución de sp_calcular_alertas_todos @periodo = 2026-11 (alertas nuevas) ---';
EXEC dbo.sp_calcular_alertas_todos @periodo = '2026-11';

PRINT N'';
PRINT N'--- 2. Segunda ejecución: no debe devolver filas (no duplica) ---';
EXEC dbo.sp_calcular_alertas_todos @periodo = '2026-11';

SELECT COUNT(*) AS alertas_de_2026_11 FROM dbo.Alerta WHERE periodo = '2026-11';   -- se espera 2

SELECT a.id, e.nombre AS establecimiento, a.periodo, a.tipo, a.mensaje, a.generada_en
FROM dbo.Alerta AS a JOIN dbo.Establecimiento AS e ON e.id = a.establecimiento_id
WHERE a.periodo = '2026-11'
ORDER BY a.id;

PRINT N'';
PRINT N'--- 3. Cursor propio: gasto de 2026-11 frente al presupuesto vigente ---';
DECLARE @est INT, @nombre NVARCHAR(100), @gasto DECIMAL(18,0), @presupuesto DECIMAL(14,0);

DECLARE cur_demo CURSOR LOCAL FAST_FORWARD FOR
    SELECT id, nombre FROM dbo.Establecimiento WHERE activo = 1 ORDER BY id;

OPEN cur_demo;
FETCH NEXT FROM cur_demo INTO @est, @nombre;
WHILE @@FETCH_STATUS = 0
BEGIN
    SELECT @gasto = ISNULL(SUM(importe), 0) FROM dbo.Factura WHERE establecimiento_id = @est AND periodo = '2026-11';
    SET @presupuesto = dbo.fn_presupuesto_vigente(@est, '2026-11');

    PRINT @nombre + N': gasto ' + FORMAT(@gasto, 'N0', 'en-US') + N' PYG, presupuesto vigente '
        + ISNULL(FORMAT(@presupuesto, 'N0', 'en-US') + N' PYG', N'sin presupuesto') + N' -> '
        + CASE WHEN @presupuesto IS NULL    THEN N'no se evalúa'
               WHEN @gasto > @presupuesto   THEN N'SUPERA el presupuesto'
               ELSE N'dentro del presupuesto' END;

    FETCH NEXT FROM cur_demo INTO @est, @nombre;
END;
CLOSE cur_demo;
DEALLOCATE cur_demo;
GO
