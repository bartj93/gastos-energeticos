/* =============================================================================
   verificar_bd.sql  -  Autoverificación de la base (ejecutar DESPUÉS de db/01..07)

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
      14087,00 - 11996,00 = 2091,00 */
INSERT #r (caso, esperado, obtenido)
SELECT N'01 Consumo DEMO-A-001 lectura 2026-06-02 (kWh)', N'2091.00',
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

/* 2b. Consumo mensual de Casa Central 2026-08: DEMO-A-001 (19148-16283=2865) + DEMO-A-002 (reinicio=120) = 2985,00 */
INSERT #r (caso, esperado, obtenido)
SELECT N'02b Consumo mensual Casa Central 2026-08 (2865 + 120)', N'2985.00',
       ISNULL(CAST(CAST(SUM(consumo_kwh) AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM dbo.vw_consumo_mensual WHERE establecimiento_id = 1 AND periodo = '2026-08';

/* 3. Gasto total: Casa Central 2026-06 = una factura de 1.050.015 */
INSERT #r (caso, esperado, obtenido)
SELECT N'03 Gasto total Casa Central 2026-06', N'1050015',
       ISNULL(CAST(CAST(gasto_total AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 1 AND g.periodo = '2026-06';

/* 3b. Local Único 2026-07: dos facturas, 218.540 + 180.104 = 398.644; cantidad 2; kWh 520 + 446 = 966 */
INSERT #r (caso, esperado, obtenido)
SELECT N'03b Gasto total Local Único 2026-07 (218540 + 180104)', N'398644',
       ISNULL(CAST(CAST(gasto_total AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 3 AND g.periodo = '2026-07';
INSERT #r (caso, esperado, obtenido)
SELECT N'03c Cantidad de facturas Local Único 2026-07', N'2', ISNULL(CAST(cantidad_facturas AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 3 AND g.periodo = '2026-07';
INSERT #r (caso, esperado, obtenido)
SELECT N'03d kWh facturados Local Único 2026-07 (520 + 446)', N'966.00',
       ISNULL(CAST(CAST(kwh_facturados_total AS DECIMAL(18,2)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_gasto_mensual AS g ON g.establecimiento_id = 3 AND g.periodo = '2026-07';

/* 4. Costo estimado (D-1).
      a) Casa Central 2026-10: la factura de 2026-10 no tiene kWh; referencia = factura 2026-09
         (1.150.182 PYG / 2.641 kWh = 435,51 PYG/kWh). Consumo 2026-10 = (23828-21459) + (790-450) = 2369 + 340 = 2709 kWh.
         Costo = 2709 * 1.150.182 / 2641 = 3.115.843.038 / 2641 = 1.179.796,68 -> 1.179.797 */
INSERT #r (caso, esperado, obtenido)
SELECT N'04a Costo estimado Casa Central 2026-10 (referencia 2026-09)', N'1179797',
       ISNULL(CAST(CAST(costo_estimado AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_costo_estimado_mensual AS c ON c.establecimiento_id = 1 AND c.periodo = '2026-10';

/*    b) Local Único 2026-07: hay dos facturas de 2026-07; desempate por fecha_emision más reciente
         (2026-07-25: 180.104 / 446 kWh = 403,8206 PYG/kWh). Consumo = 3717 - 2751 = 966 kWh.
         Costo = 966 * 180.104 / 446 = 173.980.464 / 446 = 390.090,73 -> 390.091 (con la otra factura, 2026-07-10:
         218.540 / 520 kWh = 420,27, habría dado 966 * 218.540 / 520 = 211.109.640 / 520 = 405.980,08 -> 405.980). */
INSERT #r (caso, esperado, obtenido)
SELECT N'04b Costo estimado Local Único 2026-07 (desempate por fecha_emision)', N'390091',
       ISNULL(CAST(CAST(costo_estimado AS DECIMAL(18,0)) AS NVARCHAR(60)), N'NULL')
FROM (SELECT 1 AS x) AS d
LEFT JOIN dbo.vw_costo_estimado_mensual AS c ON c.establecimiento_id = 3 AND c.periodo = '2026-07';

/* 5. Alertas esperadas (calculadas a mano sobre el seed):
      - Casa Central 2026-08: gasto 1.299.997 > presupuesto por defecto 1.200.000 -> PRESUPUESTO.
        Aumento (1.299.997-1.100.098)/1.100.098 = 199.899/1.100.098 = 18,17 % < 20 % -> sin UMBRAL.
      - Sucursal Norte 2026-08: (800.032-640.200)/640.200 = 159.832/640.200 = 24,97 % > 20 % -> UMBRAL;
        800.032 <= 850.000 -> sin PRESUPUESTO.
      - Sucursal Norte 2026-10: 759.965 > 700.000 -> PRESUPUESTO; sin UMBRAL (disminuye).
      - Local Único 2026-09: 469.915 > 450.000 (fila de Presupuesto, no el 500.000 por defecto) -> PRESUPUESTO.
      - Local Único 2026-08: (439.865-398.644)/398.644 = 41.221/398.644 = 10,34 % < 20 % -> sin UMBRAL.
      Total de alertas: 4. */
INSERT #r (caso, esperado, obtenido)
SELECT N'05a Alerta PRESUPUESTO Casa Central 2026-08', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 1 AND periodo = '2026-08' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05b Sin alerta UMBRAL Casa Central 2026-08 (18,17 %)', N'0',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 1 AND periodo = '2026-08' AND tipo = 'UMBRAL') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05c Alerta UMBRAL Sucursal Norte 2026-08 (24,97 %)', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 2 AND periodo = '2026-08' AND tipo = 'UMBRAL') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05d Sin alerta PRESUPUESTO Sucursal Norte 2026-08', N'0',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 2 AND periodo = '2026-08' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05e Alerta PRESUPUESTO Local Único 2026-09 (fila de Presupuesto)', N'1',
       CAST((SELECT COUNT(*) FROM dbo.Alerta WHERE establecimiento_id = 3 AND periodo = '2026-09' AND tipo = 'PRESUPUESTO') AS NVARCHAR(60));
INSERT #r (caso, esperado, obtenido)
SELECT N'05f Sin alerta UMBRAL Local Único 2026-08 (10,34 %)', N'0',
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
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-05-02', @valor_kwh = 12000; END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'07a Lectura con fecha duplicada -> error 50002', N'50002', CAST(@e AS NVARCHAR(60)));

-- 50003: 100 < 23828 (última lectura del medidor 1) sin reinicio
SET @e = 0;
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-11-02', @valor_kwh = 100; END TRY
BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'07b Lectura decreciente sin reinicio -> error 50003', N'50003', CAST(@e AS NVARCHAR(60)));

-- 50004: fecha intermedia 2026-05-15 con 15000 > 14087 (lectura posterior del 2026-06-02), y 15000 >= 11996 (anterior)
SET @e = 0;
BEGIN TRY EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-05-15', @valor_kwh = 15000; END TRY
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

/* 7f. Caso válido (se revierte): lectura 2026-11-02 con 24000 >= 23828 devuelve un id; luego ROLLBACK.
       7g. Un reinicio con valor menor es aceptado (se revierte). */
CREATE TABLE #id (id INT);
DECLARE @e INT = 0, @ids INT = 0, @antes INT = (SELECT COUNT(*) FROM dbo.Lectura);
BEGIN TRANSACTION;
BEGIN TRY
    INSERT #id EXEC dbo.sp_registrar_lectura @medidor_id = 1, @fecha = '2026-11-02', @valor_kwh = 24000;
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
      gasto_a = 610.150; gasto_b = 800.032; variación = 189.882; pct = 189882 * 100 / 610150 = 31,120... -> 31,12.
      consumo_a = 1401 (4779 - 3378); consumo_b = 1837 (8086 - 6249); variación = 436 * 100 / 1401 = 31,120... % -> 31,12. */
CREATE TABLE #cp (establecimiento_id INT, periodo_a CHAR(7), periodo_b CHAR(7), gasto_a DECIMAL(18,0), gasto_b DECIMAL(18,0),
                  variacion_abs DECIMAL(18,0), variacion_pct DECIMAL(12,2), consumo_a DECIMAL(18,2), consumo_b DECIMAL(18,2), variacion_consumo_pct DECIMAL(12,2));
INSERT #cp EXEC dbo.sp_comparar_periodos @establecimiento_id = 2, @periodo_a = '2026-06', @periodo_b = '2026-08';
INSERT #r (caso, esperado, obtenido) SELECT N'08a Comparar períodos: variacion_abs (800032 - 610150)', N'189882', CAST(variacion_abs AS NVARCHAR(60)) FROM #cp;
INSERT #r (caso, esperado, obtenido) SELECT N'08b Comparar períodos: variacion_pct', N'31.12', CAST(variacion_pct AS NVARCHAR(60)) FROM #cp;
INSERT #r (caso, esperado, obtenido) SELECT N'08c Comparar períodos: variacion_consumo_pct', N'31.12', CAST(variacion_consumo_pct AS NVARCHAR(60)) FROM #cp;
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
      Casa Central: 1.299.997 vs 1.100.098 -> abs 199.899, pct 199899*100/1100098 = 18,17.
      Sucursal Norte: 800.032 vs 640.200 -> abs 159.832, pct 159832*100/640200 = 24,97. */
CREATE TABLE #cs (establecimiento_id INT, nombre NVARCHAR(100), sucursal NVARCHAR(100), gasto_periodo DECIMAL(18,0), gasto_anterior DECIMAL(18,0),
                  variacion_abs DECIMAL(18,0), variacion_pct DECIMAL(12,2), consumo_kwh DECIMAL(18,2));
INSERT #cs EXEC dbo.sp_comparar_sucursales @comercio_id = 1, @periodo = '2026-08';
INSERT #r (caso, esperado, obtenido) SELECT N'09a Comparar sucursales: filas del Comercio Demo A', N'2', CAST(COUNT(*) AS NVARCHAR(60)) FROM #cs;
INSERT #r (caso, esperado, obtenido) SELECT N'09b Casa Central: variacion_abs', N'199899', ISNULL(CAST(MAX(variacion_abs) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 1;
INSERT #r (caso, esperado, obtenido) SELECT N'09c Casa Central: variacion_pct', N'18.17', ISNULL(CAST(MAX(variacion_pct) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 1;
INSERT #r (caso, esperado, obtenido) SELECT N'09d Sucursal Norte: variacion_pct', N'24.97', ISNULL(CAST(MAX(variacion_pct) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 2;
INSERT #r (caso, esperado, obtenido) SELECT N'09e Sucursal Norte: consumo_kwh 2026-08 (8086 - 6249)', N'1837.00', ISNULL(CAST(MAX(consumo_kwh) AS NVARCHAR(60)), N'NULL') FROM #cs WHERE establecimiento_id = 2;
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

/* 12. fn_resumen_mensual (función con valor de tabla en línea), valores calculados a mano del seed.
       a) Casa Central (id 1), 2026-08: única factura DEMO-A1-0008 = 1.299.997; presupuesto vigente = valor por
          defecto del establecimiento (sin fila en Presupuesto) = 1.200.000; 1.299.997 > 1.200.000 -> supera = 1.
          Consumo = DEMO-A-001 (19148 - 16283 = 2865) + DEMO-A-002 (reinicio = 120) = 2985,00. */
INSERT #r (caso, esperado, obtenido)
SELECT N'12a1 fn_resumen_mensual(1) 2026-08: gasto_total', N'1299997', ISNULL(CAST(MAX(gasto_total) AS NVARCHAR(60)), N'NULL')
FROM dbo.fn_resumen_mensual(1, '2026-08', '2026-08');
INSERT #r (caso, esperado, obtenido)
SELECT N'12a2 fn_resumen_mensual(1) 2026-08: presupuesto_vigente', N'1200000', ISNULL(CAST(MAX(presupuesto_vigente) AS NVARCHAR(60)), N'NULL')
FROM dbo.fn_resumen_mensual(1, '2026-08', '2026-08');
INSERT #r (caso, esperado, obtenido)
SELECT N'12a3 fn_resumen_mensual(1) 2026-08: supera_presupuesto', N'1', ISNULL(CAST(MAX(CAST(supera_presupuesto AS INT)) AS NVARCHAR(60)), N'NULL')
FROM dbo.fn_resumen_mensual(1, '2026-08', '2026-08');
INSERT #r (caso, esperado, obtenido)
SELECT N'12a4 fn_resumen_mensual(1) 2026-08: consumo_kwh (2865 + 120)', N'2985.00', ISNULL(CAST(MAX(consumo_kwh) AS NVARCHAR(60)), N'NULL')
FROM dbo.fn_resumen_mensual(1, '2026-08', '2026-08');

/*    b) Cantidad de filas. Casa Central sin límites: períodos con facturas o consumo = 2026-05 a 2026-10 = 6
          (2026-04 no cuenta: sin facturas y su única lectura no tiene consumo calculable).
          Sucursal Norte (id 2), 2026-06 a 2026-08 = 3. Rango 2026-04 a 2026-04 = 0. Establecimiento inexistente = 0. */
INSERT #r (caso, esperado, obtenido)
SELECT N'12b1 fn_resumen_mensual(1) sin límites: filas (2026-05 a 2026-10)', N'6', CAST(COUNT(*) AS NVARCHAR(60))
FROM dbo.fn_resumen_mensual(1, NULL, NULL);
INSERT #r (caso, esperado, obtenido)
SELECT N'12b2 fn_resumen_mensual(2) 2026-06 a 2026-08: filas', N'3', CAST(COUNT(*) AS NVARCHAR(60))
FROM dbo.fn_resumen_mensual(2, '2026-06', '2026-08');
INSERT #r (caso, esperado, obtenido)
SELECT N'12b3 fn_resumen_mensual(1) 2026-04 a 2026-04: filas (sin datos)', N'0', CAST(COUNT(*) AS NVARCHAR(60))
FROM dbo.fn_resumen_mensual(1, '2026-04', '2026-04');
INSERT #r (caso, esperado, obtenido)
SELECT N'12b4 fn_resumen_mensual(99999): filas (establecimiento inexistente)', N'0', CAST(COUNT(*) AS NVARCHAR(60))
FROM dbo.fn_resumen_mensual(99999, NULL, NULL);

/*    c) Local Único (id 3), 2026-09: factura DEMO-B1-0010 = 469.915; la fila de Presupuesto (450.000) prevalece
          sobre el valor por defecto (500.000); 469.915 > 450.000 -> supera = 1.
          2026-07: dos facturas, 218.540 + 180.104 = 398.644 y cantidad 2; presupuesto por defecto 500.000 -> supera = 0. */
INSERT #r (caso, esperado, obtenido)
SELECT N'12c1 fn_resumen_mensual(3) 2026-09: presupuesto 450000 y supera = 1', N'450000 / 1',
       ISNULL(CAST(MAX(presupuesto_vigente) AS NVARCHAR(30)), N'NULL') + N' / ' + ISNULL(CAST(MAX(CAST(supera_presupuesto AS INT)) AS NVARCHAR(30)), N'NULL')
FROM dbo.fn_resumen_mensual(3, '2026-09', '2026-09');
INSERT #r (caso, esperado, obtenido)
SELECT N'12c2 fn_resumen_mensual(3) 2026-07: gasto 398644, 2 facturas, supera = 0', N'398644 / 2 / 0',
       ISNULL(CAST(MAX(gasto_total) AS NVARCHAR(30)), N'NULL') + N' / ' + ISNULL(CAST(MAX(cantidad_facturas) AS NVARCHAR(30)), N'NULL')
       + N' / ' + ISNULL(CAST(MAX(CAST(supera_presupuesto AS INT)) AS NVARCHAR(30)), N'NULL')
FROM dbo.fn_resumen_mensual(3, '2026-07', '2026-07');
GO

/* 13. Esquema de auditoría y trigger (db/07_auditoria.sql). */
INSERT #r (caso, esperado, obtenido)
VALUES (N'13a Existe el esquema auditoria', N'1', CAST((SELECT COUNT(*) FROM sys.schemas WHERE name = N'auditoria') AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido)
VALUES (N'13b Existe el trigger tr_Factura_auditoria sobre Factura', N'1',
        CAST((SELECT COUNT(*) FROM sys.triggers WHERE name = N'tr_Factura_auditoria' AND parent_id = OBJECT_ID(N'dbo.Factura')) AS NVARCHAR(60)));
GO

/* 14. Trigger tr_Factura_auditoria. Cada caso se ejecuta dentro de una transacción que termina en ROLLBACK
       (los resultados se guardan en variables antes del ROLLBACK porque #r también se revertiría).
       a) UPDATE del importe de DEMO-A1-0008 (Casa Central 2026-08): 1.299.997 -> 1.100.000.
          Esperado: 1 fila 'UPDATE' con importe_anterior = 1299997 e importe_nuevo = 1100000.
       b) DELETE de DEMO-N1-0010 (Sucursal Norte 2026-10, 759.965 PYG, 1.745,00 kWh).
          Esperado: 1 fila 'DELETE' con importe_anterior = 759965, importe_nuevo NULL y kwh_anterior = 1745.00.
       c) UPDATE de 2 facturas en una sola sentencia: DEMO-A1-0005 (999.931) y DEMO-A1-0006 (1.050.015), cada
          una + 500. Esperado: 2 filas 'UPDATE'; suma de importes anteriores = 999931 + 1050015 = 2.049.946;
          de nuevos = 2.049.946 + 2 * 500 = 2.050.946.
       d) UPDATE que no afecta filas (WHERE 1 = 0): no agrega filas.
       e) Tras el ROLLBACK, la tabla de auditoría queda con las mismas filas que antes. */
DECLARE @antes INT = (SELECT COUNT(*) FROM auditoria.FacturaCambio), @base INT = ISNULL((SELECT MAX(id) FROM auditoria.FacturaCambio), 0);
DECLARE @a_n INT, @a_acc VARCHAR(6), @a_ant DECIMAL(14,0), @a_nue DECIMAL(14,0), @a_usr NVARCHAR(128);
DECLARE @b_n INT, @b_acc VARCHAR(6), @b_ant DECIMAL(14,0), @b_nue DECIMAL(14,0), @b_kwh DECIMAL(12,2), @b_hist INT;
DECLARE @c_n INT, @c_sant DECIMAL(18,0), @c_snue DECIMAL(18,0), @d_n INT, @fid INT;

BEGIN TRANSACTION;
    UPDATE dbo.Factura SET importe = 1100000 WHERE numero = 'DEMO-A1-0008';
    SELECT @a_n = COUNT(*), @a_acc = MAX(accion), @a_ant = MAX(importe_anterior), @a_nue = MAX(importe_nuevo), @a_usr = MAX(usuario)
    FROM auditoria.FacturaCambio WHERE id > @base;
ROLLBACK TRANSACTION;

SET @base = ISNULL((SELECT MAX(id) FROM auditoria.FacturaCambio), 0);
BEGIN TRANSACTION;
    SELECT @fid = id FROM dbo.Factura WHERE numero = 'DEMO-N1-0010';
    DELETE FROM dbo.Factura WHERE numero = 'DEMO-N1-0010';
    SELECT @b_n = COUNT(*), @b_acc = MAX(accion), @b_ant = MAX(importe_anterior), @b_nue = MAX(importe_nuevo), @b_kwh = MAX(kwh_anterior)
    FROM auditoria.FacturaCambio WHERE id > @base;
    SELECT @b_hist = COUNT(*) FROM auditoria.FacturaCambio
    WHERE id > @base AND factura_id = @fid AND NOT EXISTS (SELECT 1 FROM dbo.Factura WHERE id = @fid);
ROLLBACK TRANSACTION;

SET @base = ISNULL((SELECT MAX(id) FROM auditoria.FacturaCambio), 0);
BEGIN TRANSACTION;
    UPDATE dbo.Factura SET importe = importe + 500 WHERE numero IN ('DEMO-A1-0005', 'DEMO-A1-0006');
    SELECT @c_n = COUNT(*), @c_sant = SUM(importe_anterior), @c_snue = SUM(importe_nuevo)
    FROM auditoria.FacturaCambio WHERE id > @base AND accion = 'UPDATE';
    SET @base = ISNULL((SELECT MAX(id) FROM auditoria.FacturaCambio), 0);
    UPDATE dbo.Factura SET importe = importe WHERE 1 = 0;
    SELECT @d_n = COUNT(*) FROM auditoria.FacturaCambio WHERE id > @base;
ROLLBACK TRANSACTION;

INSERT #r (caso, esperado, obtenido) VALUES (N'14a1 UPDATE de una factura: filas de auditoría', N'1', CAST(@a_n AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'14a2 UPDATE: acción / importe anterior / importe nuevo', N'UPDATE / 1299997 / 1100000',
    ISNULL(@a_acc, N'NULL') + N' / ' + ISNULL(CAST(@a_ant AS NVARCHAR(30)), N'NULL') + N' / ' + ISNULL(CAST(@a_nue AS NVARCHAR(30)), N'NULL'));
INSERT #r (caso, esperado, obtenido) VALUES (N'14a3 UPDATE: el usuario queda registrado', N'1', CASE WHEN @a_usr IS NOT NULL AND LEN(@a_usr) > 0 THEN N'1' ELSE N'0' END);
INSERT #r (caso, esperado, obtenido) VALUES (N'14b1 DELETE de una factura: filas de auditoría', N'1', CAST(@b_n AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'14b2 DELETE: acción / importe anterior / importe nuevo / kWh anterior', N'DELETE / 759965 / NULL / 1745.00',
    ISNULL(@b_acc, N'NULL') + N' / ' + ISNULL(CAST(@b_ant AS NVARCHAR(30)), N'NULL') + N' / ' + ISNULL(CAST(@b_nue AS NVARCHAR(30)), N'NULL')
    + N' / ' + ISNULL(CAST(@b_kwh AS NVARCHAR(30)), N'NULL'));
INSERT #r (caso, esperado, obtenido) VALUES (N'14b3 DELETE: la auditoría conserva el id de la factura ya borrada', N'1', CAST(@b_hist AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'14c1 UPDATE de 2 facturas en una sentencia: filas de auditoría', N'2', CAST(@c_n AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'14c2 UPDATE multi-fila: suma de importes anteriores / nuevos', N'2049946 / 2050946',
    ISNULL(CAST(@c_sant AS NVARCHAR(30)), N'NULL') + N' / ' + ISNULL(CAST(@c_snue AS NVARCHAR(30)), N'NULL'));
INSERT #r (caso, esperado, obtenido) VALUES (N'14d UPDATE sin filas afectadas no genera auditoría', N'0', CAST(@d_n AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'14e Tras ROLLBACK la auditoría queda sin cambios', CAST(@antes AS NVARCHAR(60)), CAST((SELECT COUNT(*) FROM auditoria.FacturaCambio) AS NVARCHAR(60)));
GO

/* 15. sp_calcular_alertas_todos (cursor sobre los establecimientos activos), dentro de una transacción con ROLLBACK.
       Se borran las alertas de 2026-08 y se recalculan. Calculado a mano del seed (ver comprobaciones 05a a 05f):
       2026-08 tiene 2 alertas: Casa Central PRESUPUESTO (1.299.997 > 1.200.000) y Sucursal Norte UMBRAL (24,97 % > 20 %).
       Local Único: 439.865 <= 500.000 y 10,34 % <= 20 %, sin alertas. Esperado: 2 filas devueltas, 2 alertas
       insertadas, 1 de cada tipo, y una segunda ejecución devuelve 0 filas (idempotente).
       El procedimiento devuelve su resultado al cliente (no puede ir dentro de INSERT ... EXEC porque usa uno
       internamente); por eso las filas devueltas se cuentan con @@ROWCOUNT justo después del EXEC. */
DECLARE @e INT = 0, @filas1 INT, @filas2 INT, @n_ins INT, @n_pres INT, @n_umb INT, @n_total INT;
PRINT N'-- Filas devueltas por sp_calcular_alertas_todos (comprobación 15):';
BEGIN TRANSACTION;
    DELETE FROM dbo.Alerta WHERE periodo = '2026-08';
    EXEC dbo.sp_calcular_alertas_todos @periodo = '2026-08';
    SET @filas1 = @@ROWCOUNT;
    SELECT @n_ins = COUNT(*),
           @n_pres = SUM(CASE WHEN establecimiento_id = 1 AND tipo = 'PRESUPUESTO' THEN 1 ELSE 0 END),
           @n_umb  = SUM(CASE WHEN establecimiento_id = 2 AND tipo = 'UMBRAL' THEN 1 ELSE 0 END)
    FROM dbo.Alerta WHERE periodo = '2026-08';
    EXEC dbo.sp_calcular_alertas_todos @periodo = '2026-08';
    SET @filas2 = @@ROWCOUNT;
ROLLBACK TRANSACTION;
SET @n_total = (SELECT COUNT(*) FROM dbo.Alerta);

INSERT #r (caso, esperado, obtenido) VALUES (N'15a sp_calcular_alertas_todos 2026-08: filas devueltas', N'2', CAST(@filas1 AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'15b Alertas insertadas en 2026-08', N'2', CAST(@n_ins AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'15c Casa Central PRESUPUESTO y Sucursal Norte UMBRAL (1 + 1)', N'1 / 1', CAST(@n_pres AS NVARCHAR(30)) + N' / ' + CAST(@n_umb AS NVARCHAR(30)));
INSERT #r (caso, esperado, obtenido) VALUES (N'15d Segunda ejecución: filas devueltas (idempotente)', N'0', CAST(@filas2 AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'15e Tras ROLLBACK el total de alertas vuelve a 4', N'4', CAST(@n_total AS NVARCHAR(60)));

-- 15f. Período inválido -> 50010
SET @e = 0;
BEGIN TRY EXEC dbo.sp_calcular_alertas_todos @periodo = '2026-13'; END TRY BEGIN CATCH SET @e = ERROR_NUMBER(); END CATCH
INSERT #r (caso, esperado, obtenido) VALUES (N'15f sp_calcular_alertas_todos con período inválido -> error 50010', N'50010', CAST(@e AS NVARCHAR(60)));
GO

/* 16. Tabla Usuario (ADR-006): restricciones del esquema. Cada intento inválido se revierte. */
DECLARE @e16 INT, @u0 INT = (SELECT COUNT(*) FROM dbo.Usuario);

-- 16a. DUENO sin comercio -> CHECK CK_Usuario_rol_comercio (547)
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_dueno_sin_comercio', N'hash-ficticio', 'DUENO', NULL);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16a Usuario DUENO sin comercio rechazado por CHECK (547)', N'547', CAST(@e16 AS NVARCHAR(60)));

-- 16b. ADMIN con comercio -> CHECK CK_Usuario_rol_comercio (547)
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_admin_con_comercio', N'hash-ficticio', 'ADMIN', 1);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16b Usuario ADMIN con comercio rechazado por CHECK (547)', N'547', CAST(@e16 AS NVARCHAR(60)));

-- 16c. Rol inválido -> CHECK CK_Usuario_rol (547)
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_rol_invalido', N'hash-ficticio', 'JEFE', 1);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16c Usuario con rol inválido rechazado por CHECK (547)', N'547', CAST(@e16 AS NVARCHAR(60)));

-- 16d. Nombre de usuario repetido -> UNIQUE UQ_Usuario_nombre_usuario (2627)
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_repetido', N'hash-ficticio', 'DUENO', 1);
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_repetido', N'hash-ficticio', 'DUENO', 2);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16d Nombre de usuario repetido rechazado por UNIQUE (2627)', N'2627', CAST(@e16 AS NVARCHAR(60)));

-- 16e. DUENO con comercio inexistente -> FK (547)
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_comercio_inexistente', N'hash-ficticio', 'DUENO', 99999);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16e Usuario DUENO con comercio inexistente rechazado por FK (547)', N'547', CAST(@e16 AS NVARCHAR(60)));

-- 16f. Nombre de menos de 3 caracteres -> CHECK CK_Usuario_nombre (547)
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'ab', N'hash-ficticio', 'ADMIN', NULL);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16f Usuario con nombre de 2 caracteres rechazado por CHECK (547)', N'547', CAST(@e16 AS NVARCHAR(60)));

-- 16g. Casos válidos aceptados y revertidos (ADMIN sin comercio, DUENO con comercio).
SET @e16 = 0;
BEGIN TRY
    BEGIN TRANSACTION;
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_admin_ok', N'hash-ficticio', 'ADMIN', NULL);
    INSERT dbo.Usuario (nombre_usuario, clave_hash, rol, comercio_id) VALUES (N'prueba_dueno_ok', N'hash-ficticio', 'DUENO', 1);
END TRY BEGIN CATCH SET @e16 = ERROR_NUMBER(); END CATCH
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT #r (caso, esperado, obtenido) VALUES (N'16g Usuarios ADMIN sin comercio y DUENO con comercio aceptados (0 = sin error)', N'0', CAST(@e16 AS NVARCHAR(60)));
INSERT #r (caso, esperado, obtenido) VALUES (N'16h Tras los ROLLBACK la tabla Usuario conserva sus filas', CAST(@u0 AS NVARCHAR(60)), CAST((SELECT COUNT(*) FROM dbo.Usuario) AS NVARCHAR(60)));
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
