/* =============================================================================
   03_procedimientos_lecturas.sql  -  Demostración: procedimiento almacenado
                                      sp_registrar_lectura y manejo de errores

   Datos FICTICIOS de demostración. SOLO para la base LOCAL GastosEnergeticos.
   Paso 1 de 4 de la cadena 03 -> 04 -> 05 -> 06.

   Qué hace:
   1. Registra, con sp_registrar_lectura, las lecturas del 2026-11-02 de los 4
      medidores (valores mayores a la última lectura de cada medidor).
   2. Con TRY/CATCH muestra el rechazo de una lectura duplicada (error 50002) y de
      una lectura decreciente (error 50003).

   Lecturas nuevas (consumo = valor nuevo - lectura del 2026-10-02):
     DEMO-A-001  23.828 -> 26.228   consumo 2.400 kWh
     DEMO-A-002     790 ->  1.130   consumo   340 kWh   (Casa Central: 2.740 kWh)
     DEMO-N-001  11.645 -> 13.845   consumo 2.200 kWh   (Sucursal Norte)
     DEMO-B-001   6.931 ->  8.111   consumo 1.180 kWh   (Local Único)

   Pantalla a recargar (F5): Lecturas (aparece el consumo de noviembre) y Tablero.
   Si ya se ejecutó, el script se detiene; restaurar con db/06_seed_demo.sql.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;

-- Comprobaciones previas: base de demostración en su estado inicial y script no ejecutado antes.
IF (SELECT COUNT(*) FROM dbo.Lectura WHERE fecha = '2026-10-02') <> 4
    THROW 50101, N'No se encontró el estado inicial de la demostración (lecturas del 2026-10-02). Restaure con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql', 1;

IF EXISTS (SELECT 1 FROM dbo.Lectura WHERE fecha >= '2026-11-01')
    THROW 50102, N'Este script ya se ejecutó: existen lecturas de noviembre de 2026. Restaure los datos con: sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql', 1;

DECLARE @ids TABLE (id INT);

PRINT N'--- 1. Registro de las lecturas del 2026-11-02 con sp_registrar_lectura ---';

INSERT INTO @ids EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-11-02', @valor_kwh = 26228.00, @observacion = N'Lectura de demostración (ficticia)';
INSERT INTO @ids EXEC dbo.sp_registrar_lectura @medidor_id = 2, @fecha = '2026-11-02', @valor_kwh = 1130.00,  @observacion = N'Lectura de demostración (ficticia)';
INSERT INTO @ids EXEC dbo.sp_registrar_lectura @medidor_id = 3, @fecha = '2026-11-02', @valor_kwh = 13845.00, @observacion = N'Lectura de demostración (ficticia)';
INSERT INTO @ids EXEC dbo.sp_registrar_lectura @medidor_id = 4, @fecha = '2026-11-02', @valor_kwh = 8111.00,  @observacion = N'Lectura de demostración (ficticia)';

DECLARE @n INT = (SELECT COUNT(*) FROM @ids);
PRINT N'Lecturas registradas: ' + CAST(@n AS NVARCHAR(10));

-- Decir: "El consumo no se guarda: la vista lo calcula como la diferencia con la lectura anterior."
SELECT m.codigo AS medidor, v.fecha, v.valor_anterior_kwh, v.valor_kwh, v.consumo_kwh
FROM dbo.vw_consumo_lectura AS v
JOIN dbo.Medidor AS m ON m.id = v.medidor_id
WHERE v.periodo = '2026-11'
ORDER BY m.codigo;

PRINT N'';
PRINT N'--- 2. Error: lectura duplicada (mismo medidor y misma fecha) ---';
BEGIN TRY
    EXEC dbo.sp_registrar_lectura @medidor_id = 4, @fecha = '2026-11-02', @valor_kwh = 8200.00;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
PRINT N'--- 3. Error: lectura decreciente (menor a la anterior, sin marcar reinicio) ---';
BEGIN TRY
    EXEC dbo.sp_registrar_lectura @medidor_id = 4, @fecha = '2026-11-15', @valor_kwh = 7000.00;
    PRINT N'No se produjo el error esperado.';
END TRY
BEGIN CATCH
    PRINT N'ERROR_NUMBER:  ' + CAST(ERROR_NUMBER() AS NVARCHAR(10));
    PRINT N'ERROR_MESSAGE: ' + ERROR_MESSAGE();
END CATCH;

PRINT N'';
-- Comprobación: los intentos rechazados no dejaron ninguna lectura.
SELECT COUNT(*) AS lecturas_de_noviembre_guardadas   -- se espera 4
FROM dbo.Lectura WHERE fecha >= '2026-11-01';

-- Consumo mensual de noviembre por establecimiento (suma de sus medidores).
SELECT e.nombre AS establecimiento, c.periodo, SUM(c.consumo_kwh) AS consumo_kwh
FROM dbo.vw_consumo_mensual AS c
JOIN dbo.Establecimiento AS e ON e.id = c.establecimiento_id
WHERE c.periodo = '2026-11'
GROUP BY e.nombre, c.periodo
ORDER BY e.nombre;
GO
