/* =============================================================================
   07_comparaciones.sql  -  Demostración: procedimientos de comparación y reporte
                            (SOLO LECTURA)

   Datos FICTICIOS de demostración. No modifica ninguna tabla.
   Conviene ejecutarlo después de los scripts 03 a 06, para que noviembre de 2026
   tenga datos; si no, la comparación con noviembre muestra gasto 0.

   Pantallas a recargar (F5): Comparar y Reportes (los mismos resultados).
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;

IF NOT EXISTS (SELECT 1 FROM dbo.Factura WHERE periodo = '2026-11')
    PRINT N'AVISO: no hay facturas de 2026-11. Ejecute antes los scripts 03 a 06 para ver noviembre.';

PRINT N'--- 1. sp_comparar_periodos: 2026-10 contra 2026-11, por establecimiento ---';
-- Decir: "Variación absoluta y porcentual del gasto, y del consumo, entre dos meses."
EXEC dbo.sp_comparar_periodos @establecimiento_id = 1, @periodo_a = '2026-10', @periodo_b = '2026-11';
EXEC dbo.sp_comparar_periodos @establecimiento_id = 2, @periodo_a = '2026-10', @periodo_b = '2026-11';
EXEC dbo.sp_comparar_periodos @establecimiento_id = 3, @periodo_a = '2026-10', @periodo_b = '2026-11';

PRINT N'--- 2. sp_comparar_sucursales: Comercio Demo A, 2026-11 ---';
-- Decir: "Compara las sucursales de un mismo comercio frente al mes anterior."
EXEC dbo.sp_comparar_sucursales @comercio_id = 1, @periodo = '2026-11';

PRINT N'--- 3. sp_reporte_consolidado: de 2026-05 a 2026-11, todos los comercios ---';
-- Decir: "Es el reporte que se exporta a CSV desde la pantalla Reportes."
EXEC dbo.sp_reporte_consolidado @desde = '2026-05', @hasta = '2026-11';
GO
