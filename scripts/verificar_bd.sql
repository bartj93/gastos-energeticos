/* =============================================================================
   verificar_bd.sql  -  Autoverificación de la base (ejecutar DESPUÉS de db/01..06)

   Imprime una fila por comprobación: caso | esperado | obtenido | resultado.
   Si alguna FALLA, termina con THROW 50099 (sqlcmd -b devuelve código distinto de 0).
   Los valores ESPERADOS están calculados a mano a partir de db/06_seed_demo.sql
   (datos ficticios); no se copiaron de la salida del sistema.
   No deja datos modificados (las pruebas que insertan se revierten con ROLLBACK).

   Ids del seed: comercios 1 (Demo A), 2 (Demo B); establecimientos 1 (Casa Central),
   2 (Sucursal Norte), 3 (Local Único); medidores 1 a 4.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

IF OBJECT_ID('tempdb..#r') IS NOT NULL DROP TABLE #r;
CREATE TABLE #r (n INT IDENTITY(1,1), caso NVARCHAR(120), esperado NVARCHAR(60), obtenido NVARCHAR(60));
GO

/* 1. Consumo entre dos lecturas: medidor DEMO-A-001, lectura 2026-06-02.
      11650,00 - 10800,00 = 850,00 */
INSERT #r (caso, esperado, obtenido)
SELECT N'01 Consumo DEMO-A-001 lectura 2026-06-02 (kWh)', N'850.00',
       ISNULL(CAST(CAST(v.consumo_kwh AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_consumo_lectura AS v ON v.medidor_id = 1 AND v.fecha = '2026-06-02';

/* 1b. Primera lectura del medidor (2026-04-02): sin base, consumo NULL. */
INSERT #r (caso, esperado, obtenido)
SELECT N'01b Consumo de la primera lectura (sin base)', N'NULL',
       ISNULL(CAST(CAST(v.consumo_kwh AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM dbo.vw_consumo_lectura AS v WHERE v.medidor_id = 1 AND v.fecha = '2026-04-02';

/* 2. Reinicio: DEMO-A-002, lectura 2026-08-02 marcada reinicio: consumo = su valor = 120,00 */
INSERT #r (caso, esperado, obtenido)
SELECT N'02 Consumo de la lectura de reinicio DEMO-A-002 2026-08-02', N'120.00',
       ISNULL(CAST(CAST(v.consumo_kwh AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM dbo.vw_consumo_lectura AS v WHERE v.medidor_id = 2 AND v.fecha = '2026-08-02';

/* 2b. Consumo mensual de Casa Central 2026-08: DEMO-A-001 (13400-12500=900) + DEMO-A-002 (reinicio=120) = 1020,00 */
INSERT #r (caso, esperado, obtenido)
SELECT N'02b Consumo mensual Casa Central 2026-08 (900 + 120)', N'1020.00',
       ISNULL(CAST(CAST(SUM(consumo_kwh) AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM dbo.vw_consumo_mensual WHERE establecimiento_id = 1 AND periodo = '2026-08';

/* 3. Gasto total: Casa Central 2026-06 = una factura de 1.050.000 */
INSERT #r (caso, esperado, obtenido)
SELECT N'03 Gasto total Casa Central 2026-06', N'1050000',
       ISNULL(CAST(CAST(gasto_total AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 1 AND g.periodo = '2026-06';

/* 3b. Local Único 2026-07: dos facturas, 200.000 + 180.000 = 380.000; cantidad 2; kWh 95 + 90 = 185 */
INSERT #r (caso, esperado, obtenido)
SELECT N'03b Gasto total Local Único 2026-07 (200000 + 180000)', N'380000',
       ISNULL(CAST(CAST(gasto_total AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 3 AND g.periodo = '2026-07';
INSERT #r (caso, esperado, obtenido)
SELECT N'03c Cantidad de facturas Local Único 2026-07', N'2', ISNULL(CAST(cantidad_facturas AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 3 AND g.periodo = '2026-07';
INSERT #r (caso, esperado, obtenido)
SELECT N'03d kWh facturados Local Único 2026-07 (95 + 90)', N'185.00',
       ISNULL(CAST(CAST(kwh_facturados_total AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 3 AND g.periodo = '2026-07';

/* 4. Costo estimado (D-1).
      a) Casa Central 2026-10: la factura de 2026-10 no tiene kWh; referencia = factura 2026-09
         (1.150.000 PYG / 1.230 kWh = 934,9593 PYG/kWh). Consumo 2026-10 = (15200-14300) + (790-450) = 900 + 340 = 1240 kWh.
         Costo = 1240 * 1.150.000 / 1230 = 1.426.000.000 / 1230 = 1.159.349,59 -> 1.159.350 */
INSERT #r (caso, esperado, obtenido)
SELECT N'04a Costo estimado Casa Central 2026-10 (referencia 2026-09)', N'1159350',
       ISNULL(CAST(CAST(costo_estimado AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_costo_estimado_mensual AS c ON c.establecimiento_id = 1 AND c.periodo = '2026-10';

/*    b) Local Único 2026-07: hay dos facturas de 2026-07; desempate por fecha_emision más reciente
         (2026-07-25: 180.000 / 90 kWh = 2.000 PYG/kWh). Consumo = 1400 - 1210 = 190 kWh.
         Costo = 190 * 2.000 = 380.000 (con la otra factura habría dado 190 * 200000 / 95 = 400.000). */
INSERT #r (caso, esperado, obtenido)
SELECT N'04b Costo estimado Local Único 2026-07 (desempate por fecha_emision)', N'380000',
       ISNULL(CAST(CAST(costo_estimado AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_costo_estimado_mensual AS c ON c.establecimiento_id = 3 AND c.periodo = '2026-07';

/* 5. Alertas esperadas (calculadas a mano sobre el seed):
      - Casa Central 2026-08: gasto 1.300.000 > presupuesto por defecto 1.200.000 -> PRESUPUESTO.
        Aumento (1.300.000-1.100.000)/1.100.000 = 18,18 % < 20 % -> sin UMBRAL.
      - Sucursal Norte 2026-08: (800.000-640.000)/640.000 = 25 % > 20 % -> UMBRAL; 800.000 <= 850.000 -> sin PRESUPUESTO.
      - Sucursal Norte 2026-10: 760.000 > 700.000 -> PRESUPUESTO; sin UMBRAL (disminuye).
      - Local Único 2026-09: 470.000 > 450.000 (fila de Presupuesto, no el 500.000 por defecto) -> PRESUPUESTO.
      - Local Único 2026-08: (440.000-380.000)/380.000 = 15,79 % < 20 % -> sin UMBRAL.
      Total de alertas: 4. */
INSERT #r (caso, esperado, obtenido)
SELECT N'05a Alerta PRESUPUESTO Casa Central 2026-08', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 1 AND periodo = '2026-08' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05b Sin alerta UMBRAL Casa Central 2026-08 (18,18 %)', N'0',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 1 AND periodo = '2026-08' AND tipo = 'UMBRAL') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05c Alerta UMBRAL Sucursal Norte 2026-08 (25 %)', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 2 AND periodo = '2026-08' AND tipo = 'UMBRAL') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05d Sin alerta PRESUPUESTO Sucursal Norte 2026-08', N'0',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 2 AND periodo = '2026-08' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05e Alerta PRESUPUESTO Local Único 2026-09 (fila de Presupuesto)', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 3 AND periodo = '2026-09' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05f Sin alerta UMBRAL Local Único 2026-08 (15,79 %)', N'0',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 3 AND periodo = '2026-08' AND tipo = 'UMBRAL') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05g Alerta PRESUPUESTO Sucursal Norte 2026-10', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 2 AND periodo = '2026-10' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05h Total de alertas del seed', N'4', CAST((SELECT COUNT(*) FROM dbo.Alerta) AS NVARCHAR(60));
GO

/* 6. Idempotencia: ejecutar sp_calcular_alertas de nuevo para cada período no inserta filas. */
CREATE TABLE #nuevas (id INT, establecimiento_id INT, periodo CHAR(7), tipo VARCHAR(20), mensaje NVARCHAR(300), generada_en DATETIME2(0));
INSERT #nuevas EXEC dbo.sp_calcular_alertas @periodo = '2026-05';
INSERT #nuevas EXEC dbo.sp_calcular_alertas @periodo = '2026-06';
INSERT #nuevas EXEC dbo.sp_calcular_alertas @periodo = '2026-07';
INSERT #nuevas EXEC dbo.sp_calcular_alertas @periodo = '2026-08';
INSERT #nuevas EXEC dbo.sp_calcular_alertas @periodo = '2026-09';
INSERT #nuevas EXEC dbo.sp_calcular_alertas @periodo = '2026-10';
INSERT #r (caso, esperado, obtenido)
SELECT N'06a Idempotencia: filas devueltas por una segunda ejecución', N'0', CAST((SELECT COUNT(*) FROM #nuevas) AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'06b Idempotencia: total de alertas tras repetir', N'4', CAST((SELECT COUNT(*) FROM dbo.Alerta) AS NVARCHAR(60));
DROP TABLE #nuevas;
GO

/* 7. Reglas de sp_registrar_lectura. Cada caso falla antes de insertar. */
DECLARE @antes INT = (SELECT COUNT(*) FROM dbo.Lectura), @e INT;

-- 50002: ya existe lectura del medidor 1 el 2026-05-02
SET @e = 0;
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-05-02', @valor_kwh = 10900; END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'07a Lectura con fecha duplicada -> error 50002', N'50002', CAST(@e AS NVARCHAR(60)));

-- 50003: 100 < 15200 (última lectura del medidor 1) sin reinicio
SET @e = 0;
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-11-02', @valor_kwh = 100; END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'07b Lectura decreciente sin reinicio -> error 50003', N'50003', CAST(@e AS NVARCHAR(60)));

-- 50004: fecha intermedia 2026-05-15 con 12000 > 11650 (lectura posterior del 2026-06-02), y 12000 >= 10800 (anterior)
SET @e = 0;
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-05-15', @valor_kwh = 12000; END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'07c Lectura mayor que la posterior -> error 50004', N'50004', CAST(@e AS NVARCHAR(60)));

-- 50001: medidor inexistente
SET @e = 0;
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 99999, @fecha = '2026-11-02', @valor_kwh = 100; END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'07d Medidor inexistente -> error 50001', N'50001', CAST(@e AS NVARCHAR(60)));

INSERT #r (caso, esperado, obtenido)
VALUES (N'07e Las pruebas de error no insertaron lecturas', CAST(@antes AS NVARCHAR(60)), CAST((SELECT COUNT(*) FROM dbo.Lectura) AS NVARCHAR(60)));
GO

/* 7f. Caso válido (se revierte): lectura 2026-11-02 con 15300 >= 15200 devuelve un id; luego ROLLBACK.
       7g. Un reinicio con valor menor es aceptado (se revierte). */
CREATE TABLE #id (id INT);
DECLARE @e INT = 0, @ids INT = 0, @antes INT = (SELECT COUNT(*) FROM dbo.Lectura);
BEGIN TRANSACTION;
BEGIN TRY
    INSERT #id EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-11-02', @valor_kwh = 15300;
    INSERT #id EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-12-02', @valor_kwh = 50, @es_reinicio = 1;
    SET @ids = (SELECT COUNT(*) FROM #id WHERE id IS NOT NULL);  -- antes del ROLLBACK (revierte #id)
END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'07f Lectura válida y reinicio aceptados (devuelven 2 ids, sin error)', N'0 / 2',
    CAST(@e AS NVARCHAR(20)) + N' / ' + CAST(@ids AS NVARCHAR(20)));
INSERT #r (caso, esperado, obtenido) VALUES (N'07g Tras ROLLBACK no quedan lecturas nuevas', CAST(@antes AS NVARCHAR(60)), CAST((SELECT COUNT(*) FROM dbo.Lectura) AS NVARCHAR(60)));
DROP TABLE #id;
GO

/* 8. sp_comparar_periodos, Sucursal Norte (id 2), 2026-06 -> 2026-08.
      gasto_a = 610.000; gasto_b = 800.000; variación = 190.000; pct = 190000 * 100 / 610000 = 31,147... -> 31,15.
      consumo_a = 2790 - 2400 = 390; consumo_b = 3600 - 3200 = 400; variación = 10 / 390 = 2,564... % -> 2,56. */
CREATE TABLE #cp (establecimiento_id INT, periodo_a CHAR(7), periodo_b CHAR(7), gasto_a DECIMAL(18,0), gasto_b DECIMAL(18,0),
                  variacion_abs DECIMAL(18,0), variacion_pct DECIMAL(12,2), consumo_a DECIMAL(18,2), consumo_b DECIMAL(18,2), variacion_consumo_pct DECIMAL(12,2));
INSERT #cp EXEC dbo.sp_comparar_periodos @establecimiento_id = 2, @periodo_a = '2026-06', @periodo_b = '2026-08';
INSERT #r (caso, esperado, obtenido) SELECT N'08a Comparar períodos: variacion_abs (800000 - 610000)', N'190000', CAST(variacion_abs AS NVARCHAR(60)) FROM #cp;
INSERT #r (caso, esperado, obtenido) SELECT N'08b Comparar períodos: variacion_pct', N'31.15', CAST(variacion_pct AS NVARCHAR(60)) FROM #cp;
INSERT #r (caso, esperado, obtenido) SELECT N'08c Comparar períodos: variacion_consumo_pct', N'2.56', CAST(variacion_consumo_pct AS NVARCHAR(60)) FROM #cp;
DROP TABLE #cp;

-- 8d. Período inválido -> 50010; 8e. Establecimiento inexistente -> 50011
DECLARE @e INT = 0;
BEGIN TRY EXEC dbo.sp_comparar_periodos 2, '2026-13', '2026-08'; END TRY BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'08d Comparar con período inválido -> error 50010', N'50010', CAST(@e AS NVARCHAR(60)));
SET @e = 0;
BEGIN TRY EXEC dbo.sp_comparar_periodos 99999, '2026-06', '2026-08'; END TRY BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'08e Comparar con establecimiento inexistente -> error 50011', N'50011', CAST(@e AS NVARCHAR(60)));
GO

/* 9. sp_comparar_sucursales, Comercio Demo A (id 1), 2026-08: una fila por sucursal activa (2).
      Casa Central: 1.300.000 vs 1.100.000 -> abs 200.000, pct 200000*100/1100000 = 18,18.
      Sucursal Norte: 800.000 vs 640.000 -> abs 160.000, pct 25,00. */
CREATE TABLE #cs (establecimiento_id INT, nombre NVARCHAR(100), sucursal NVARCHAR(100), gasto_periodo DECIMAL(18,0), gasto_anterior DECIMAL(18,0),
                  variacion_abs DECIMAL(18,0), variacion_pct DECIMAL(12,2), consumo_kwh DECIMAL(18,2));
INSERT #cs EXEC dbo.sp_comparar_sucursales @comercio_id = 1, @periodo = '2026-08';
INSERT #r (caso, esperado, obtenido) SELECT N'09a Comparar sucursales: filas del Comercio Demo A', N'2', CAST(COUNT(*) AS NVARCHAR(60)) FROM #cs;
INSERT #r (caso, esperado, obtenido) SELECT N'09b Casa Central: variacion_abs', N'200000', ISNULL(CAST(MAX(variacion_abs) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 1;
INSERT #r (caso, esperado, obtenido) SELECT N'09c Casa Central: variacion_pct', N'18.18', ISNULL(CAST(MAX(variacion_pct) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 1;
INSERT #r (caso, esperado, obtenido) SELECT N'09d Sucursal Norte: variacion_pct', N'25.00', ISNULL(CAST(MAX(variacion_pct) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 2;
INSERT #r (caso, esperado, obtenido) SELECT N'09e Sucursal Norte: consumo_kwh 2026-08 (3600 - 3200)', N'400.00', ISNULL(CAST(MAX(consumo_kwh) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 2;
DROP TABLE #cs;
GO

/* 10. Funciones. */
INSERT #r (caso, esperado, obtenido) VALUES (N'10a fn_periodo_anterior(2026-01)', N'2025-12', ISNULL(CAST(dbo.fn_periodo_anterior('2026-01') AS NVARCHAR(60)), N'NULL'));
INSERT #r (caso, esperado, obtenido) VALUES (N'10b fn_periodo_anterior(2026-07)', N'2026-06', ISNULL(CAST(dbo.fn_periodo_anterior('2026-07') AS NVARCHAR(60)), N'NULL'));
-- Con fila de Presupuesto (Sucursal Norte 2026-08 = 850.000)
INSERT #r (caso, esperado, obtenido) VALUES (N'10c Presupuesto vigente con fila (Sucursal Norte 2026-08)', N'850000', ISNULL(CAST(dbo.fn_presupuesto_vigente(2, '2026-08') AS NVARCHAR(60)), N'NULL'));
-- Sin fila: valor por defecto (Casa Central = 1.200.000)
INSERT #r (caso, esperado, obtenido) VALUES (N'10d Presupuesto vigente por defecto (Casa Central 2026-08)', N'1200000', ISNULL(CAST(dbo.fn_presupuesto_vigente(1, '2026-08') AS NVARCHAR(60)), N'NULL'));
-- La fila prevalece sobre el valor por defecto (Local Único 2026-09: 450.000 en vez de 500.000)
INSERT #r (caso, esperado, obtenido) VALUES (N'10e La fila de Presupuesto prevalece (Local Único 2026-09)', N'450000', ISNULL(CAST(dbo.fn_presupuesto_vigente(3, '2026-09') AS NVARCHAR(60)), N'NULL'));
-- Sin fila y sin valor por defecto (Sucursal Norte 2026-11): NULL
INSERT #r (caso, esperado, obtenido) VALUES (N'10f Sin presupuesto (Sucursal Norte 2026-11) -> NULL', N'NULL', ISNULL(CAST(dbo.fn_presupuesto_vigente(2, '2026-11') AS NVARCHAR(60)), N'NULL'));
GO

/* 11. sp_reporte_consolidado: 3 establecimientos x 6 períodos (2026-05 a 2026-10) = 18 filas;
       Casa Central 2026-08: 1 alerta (PRESUPUESTO). */
CREATE TABLE #rc (comercio NVARCHAR(100), establecimiento NVARCHAR(100), sucursal NVARCHAR(100), periodo CHAR(7), gasto_total DECIMAL(18,0),
                  consumo_kwh DECIMAL(18,2), costo_estimado DECIMAL(18,0), presupuesto_vigente DECIMAL(14,0), cantidad_alertas INT);
INSERT #rc EXEC dbo.sp_reporte_consolidado @desde = '2026-05', @hasta = '2026-10';
INSERT #r (caso, esperado, obtenido) SELECT N'11a Reporte consolidado: filas 2026-05 a 2026-10', N'18', CAST(COUNT(*) AS NVARCHAR(60)) FROM #rc;
INSERT #r (caso, esperado, obtenido) SELECT N'11b Reporte: alertas Casa Central 2026-08', N'1', ISNULL(CAST(MAX(cantidad_alertas) AS NVARCHAR(60)), N'NULL')
  FROM #rc WHERE establecimiento = N'Demo A - Casa Central' AND periodo = '2026-08';
DROP TABLE #rc;
DECLARE @e INT = 0;
BEGIN TRY EXEC dbo.sp_reporte_consolidado '2026-10', '2026-05'; END TRY BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'11c Reporte con @desde > @hasta -> error 50012', N'50012', CAST(@e AS NVARCHAR(60)));
GO

/* Resultado */
SELECT n, caso, esperado, obtenido,
       CASE WHEN esperado = obtenido THEN 'PASA' ELSE 'FALLA' END AS resultado
FROM #r ORDER BY n;

DECLARE @fallas INT = (SELECT COUNT(*) FROM #r WHERE esperado <> obtenido OR esperado IS NULL OR obtenido IS NULL);
DECLARE @total INT = (SELECT COUNT(*) FROM #r);
PRINT 'Comprobaciones: ' + CAST(@total AS VARCHAR(10)) + ', fallas: ' + CAST(@fallas AS VARCHAR(10));
IF @fallas > 0
    THROW 50099, N'La verificación de la base de datos tiene comprobaciones en FALLA.', 1;
GO
