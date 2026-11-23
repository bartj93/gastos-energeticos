/* =============================================================================
   06_seed_demo.sql

   ###########################################################################
   #  DATOS FICTICIOS DE DEMOSTRACIÓN. No representan comercios reales.      #
   #  Nombres, códigos, importes y lecturas son inventados para probar el    #
   #  sistema. No deben presentarse como datos reales ni como estadísticas.  #
   ###########################################################################

   Requiere: 01 a 05.
   Repetible: sí. Al inicio BORRA todos los datos de las 8 tablas y reinicia
   las identidades; luego recarga el conjunto de demostración.

   Las lecturas se insertan SOLO con sp_registrar_lectura (regla RF-03).
   Las alertas se generan con sp_calcular_alertas (no por INSERT directo).

   Escenarios diseñados (períodos 2026-05 a 2026-10):
   - Comercio Demo A (2 sucursales) y Comercio Demo B (1 local).
   - Reinicio de medidor: DEMO-A-002 el 2026-08-02.
   - Gasto sobre el presupuesto: Casa Central 2026-08 (presupuesto por defecto).
   - Aumento > 20 %: Sucursal Norte 2026-08 (25 %).
   - Aumento menor al umbral: Casa Central 2026-08 (18,18 %), Local Único 2026-08 (15,79 %).
   - Presupuesto por defecto (sin fila en Presupuesto): Casa Central y Local Único.
   - Presupuesto con fila en Presupuesto: Sucursal Norte (todos los períodos) y
     Local Único 2026-09 (prevalece sobre el valor por defecto).
   - Dos facturas en un mismo período: Local Único 2026-07.
   - Factura sin kWh facturados: Casa Central 2026-10.
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   Limpieza (orden inverso de dependencias) y reinicio de identidades
   --------------------------------------------------------------------------- */
DELETE FROM dbo.Usuario;      -- ADR-006: depende de Comercio; el seed no crea usuarios
DELETE FROM dbo.Alerta;
DELETE FROM dbo.Presupuesto;
DELETE FROM dbo.Factura;
DELETE FROM dbo.Lectura;
DELETE FROM dbo.Medidor;
DELETE FROM dbo.Establecimiento;
DELETE FROM dbo.Comercio;

-- Auditoría (db/07_auditoria.sql): el DELETE de Factura dispara el trigger; se vacía la
-- tabla y se reinicia su identidad para que la demostración parta con la auditoría vacía.
-- EXEC dinámico: en la primera creación la tabla aún no existe y el script debe compilar.
IF OBJECT_ID(N'auditoria.FacturaCambio') IS NOT NULL
    EXEC (N'TRUNCATE TABLE auditoria.FacturaCambio');

-- Reinicio de identidades: en una tabla nunca usada, RESEED 0 haría que el primer
-- id fuera 0; por eso se usa 1 si la tabla no tiene ningún valor de identidad generado.
DECLARE @t NVARCHAR(300), @sql NVARCHAR(400), @semilla INT;
DECLARE cur CURSOR LOCAL FAST_FORWARD FOR
    SELECT QUOTENAME(SCHEMA_NAME(o.schema_id)) + N'.' + QUOTENAME(o.name),
           CASE WHEN ic.last_value IS NULL THEN 1 ELSE 0 END
    FROM sys.identity_columns AS ic
    JOIN sys.objects AS o ON o.object_id = ic.object_id
    WHERE o.type = 'U'
      AND o.name IN (N'Usuario', N'Alerta', N'Presupuesto', N'Factura', N'Lectura', N'Medidor', N'Establecimiento', N'Comercio');
OPEN cur;
FETCH NEXT FROM cur INTO @t, @semilla;
WHILE @@FETCH_STATUS = 0
BEGIN
    SET @sql = N'DBCC CHECKIDENT (''' + @t + N''', RESEED, ' + CAST(@semilla AS NVARCHAR(5)) + N') WITH NO_INFOMSGS;';
    EXEC (@sql);
    FETCH NEXT FROM cur INTO @t, @semilla;
END;
CLOSE cur;
DEALLOCATE cur;
GO

/* ---------------------------------------------------------------------------
   Comercios, establecimientos y medidores (ids resultantes: 1, 2, 3 / 1 a 4)
   --------------------------------------------------------------------------- */
INSERT INTO dbo.Comercio (nombre) VALUES
    (N'Comercio Demo A'),      -- id 1: dos sucursales
    (N'Comercio Demo B');      -- id 2: un local

INSERT INTO dbo.Establecimiento (comercio_id, nombre, sucursal, presupuesto_mensual) VALUES
    (1, N'Demo A - Casa Central',   N'Casa Central',   1200000),  -- id 1: presupuesto por defecto
    (1, N'Demo A - Sucursal Norte', N'Sucursal Norte', NULL),     -- id 2: usa filas de Presupuesto
    (2, N'Demo B - Local Único',    N'Local Único',     500000);  -- id 3: presupuesto por defecto

INSERT INTO dbo.Medidor (establecimiento_id, codigo, descripcion) VALUES
    (1, 'DEMO-A-001', N'Medidor principal (ficticio)'),
    (1, 'DEMO-A-002', N'Medidor del depósito (ficticio)'),
    (2, 'DEMO-N-001', N'Medidor único de la sucursal (ficticio)'),
    (3, 'DEMO-B-001', N'Medidor del local (ficticio)');
GO

/* ---------------------------------------------------------------------------
   Lecturas: solo mediante sp_registrar_lectura.
   Se cargan 2026-04-02 (base, sin consumo calculable) y 2026-05-02 a 2026-10-02.
   --------------------------------------------------------------------------- */
DECLARE @L TABLE (n INT IDENTITY(1,1), medidor_id INT, fecha DATE, valor DECIMAL(12,2), reinicio BIT, obs NVARCHAR(300));

INSERT INTO @L (medidor_id, fecha, valor, reinicio, obs) VALUES
    -- Medidor 1 (DEMO-A-001)
    (1, '2026-04-02', 10000.00, 0, N'Lectura base (ficticia)'),
    (1, '2026-05-02', 10800.00, 0, NULL),
    (1, '2026-06-02', 11650.00, 0, NULL),
    (1, '2026-07-02', 12500.00, 0, NULL),
    (1, '2026-08-02', 13400.00, 0, NULL),
    (1, '2026-09-02', 14300.00, 0, NULL),
    (1, '2026-10-02', 15200.00, 0, NULL),
    -- Medidor 2 (DEMO-A-002) con reinicio el 2026-08-02
    (2, '2026-04-02',  5000.00, 0, N'Lectura base (ficticia)'),
    (2, '2026-05-02',  5300.00, 0, NULL),
    (2, '2026-06-02',  5620.00, 0, NULL),
    (2, '2026-07-02',  5950.00, 0, NULL),
    (2, '2026-08-02',   120.00, 1, N'Reinicio por reemplazo de medidor (ficticio)'),
    (2, '2026-09-02',   450.00, 0, NULL),
    (2, '2026-10-02',   790.00, 0, NULL),
    -- Medidor 3 (DEMO-N-001)
    (3, '2026-04-02',  2000.00, 0, N'Lectura base (ficticia)'),
    (3, '2026-05-02',  2400.00, 0, NULL),
    (3, '2026-06-02',  2790.00, 0, NULL),
    (3, '2026-07-02',  3200.00, 0, NULL),
    (3, '2026-08-02',  3600.00, 0, NULL),
    (3, '2026-09-02',  4000.00, 0, NULL),
    (3, '2026-10-02',  4420.00, 0, NULL),
    -- Medidor 4 (DEMO-B-001)
    (4, '2026-04-02',   800.00, 0, N'Lectura base (ficticia)'),
    (4, '2026-05-02',  1000.00, 0, NULL),
    (4, '2026-06-02',  1210.00, 0, NULL),
    (4, '2026-07-02',  1400.00, 0, NULL),
    (4, '2026-08-02',  1620.00, 0, NULL),
    (4, '2026-09-02',  1840.00, 0, NULL),
    (4, '2026-10-02',  2050.00, 0, NULL);

CREATE TABLE #ign_lectura (id INT);

DECLARE @n INT = 1, @max INT = (SELECT MAX(n) FROM @L);
DECLARE @m INT, @f DATE, @v DECIMAL(12,2), @r BIT, @o NVARCHAR(300);
WHILE @n <= @max
BEGIN
    SELECT @m = medidor_id, @f = fecha, @v = valor, @r = reinicio, @o = obs FROM @L WHERE n = @n;
    INSERT INTO #ign_lectura EXEC dbo.sp_registrar_lectura
        @medidor_id = @m, @fecha = @f, @valor_kwh = @v, @es_reinicio = @r, @observacion = @o;
    SET @n += 1;
END;

DROP TABLE #ign_lectura;
GO

/* ---------------------------------------------------------------------------
   Facturas (importes en PYG enteros; fecha de emisión el día 28 del período,
   salvo las dos facturas de Local Único 2026-07)
   --------------------------------------------------------------------------- */
INSERT INTO dbo.Factura (establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados) VALUES
    -- Establecimiento 1: Casa Central (sin medidor asociado: tiene dos medidores)
    (1, NULL, 'DEMO-A1-0005', '2026-05', '2026-05-28', 1000000, 1100.00),
    (1, NULL, 'DEMO-A1-0006', '2026-06', '2026-06-28', 1050000, 1170.00),
    (1, NULL, 'DEMO-A1-0007', '2026-07', '2026-07-28', 1100000, 1180.00),
    (1, NULL, 'DEMO-A1-0008', '2026-08', '2026-08-28', 1300000, 1020.00),
    (1, NULL, 'DEMO-A1-0009', '2026-09', '2026-09-28', 1150000, 1230.00),
    (1, NULL, 'DEMO-A1-0010', '2026-10', '2026-10-28', 1180000, NULL),
    -- Establecimiento 2: Sucursal Norte (medidor 3)
    (2, 3, 'DEMO-N1-0005', '2026-05', '2026-05-28',  600000, 400.00),
    (2, 3, 'DEMO-N1-0006', '2026-06', '2026-06-28',  610000, 390.00),
    (2, 3, 'DEMO-N1-0007', '2026-07', '2026-07-28',  640000, 410.00),
    (2, 3, 'DEMO-N1-0008', '2026-08', '2026-08-28',  800000, 400.00),
    (2, 3, 'DEMO-N1-0009', '2026-09', '2026-09-28',  790000, 400.00),
    (2, 3, 'DEMO-N1-0010', '2026-10', '2026-10-28',  760000, 420.00),
    -- Establecimiento 3: Local Único (medidor 4); dos facturas en 2026-07
    (3, 4, 'DEMO-B1-0005', '2026-05', '2026-05-28',  400000, 200.00),
    (3, 4, 'DEMO-B1-0006', '2026-06', '2026-06-28',  420000, 210.00),
    (3, 4, 'DEMO-B1-0007', '2026-07', '2026-07-10',  200000,  95.00),
    (3, 4, 'DEMO-B1-0008', '2026-07', '2026-07-25',  180000,  90.00),
    (3, 4, 'DEMO-B1-0009', '2026-08', '2026-08-28',  440000, 220.00),
    (3, 4, 'DEMO-B1-0010', '2026-09', '2026-09-28',  470000, 220.00),
    (3, 4, 'DEMO-B1-0011', '2026-10', '2026-10-28',  490000, 210.00);
GO

/* ---------------------------------------------------------------------------
   Presupuestos por período (filas de Presupuesto)
   --------------------------------------------------------------------------- */
INSERT INTO dbo.Presupuesto (establecimiento_id, periodo, monto) VALUES
    (2, '2026-05',  700000),
    (2, '2026-06',  700000),
    (2, '2026-07',  700000),
    (2, '2026-08',  850000),
    (2, '2026-09',  850000),
    (2, '2026-10',  700000),
    (3, '2026-09',  450000);   -- prevalece sobre el presupuesto por defecto (500.000)
GO

/* ---------------------------------------------------------------------------
   Alertas: se generan con la lógica del sistema para cada período del seed
   --------------------------------------------------------------------------- */
CREATE TABLE #ign_alerta (
    id INT, establecimiento_id INT, periodo CHAR(7), tipo VARCHAR(20),
    mensaje NVARCHAR(300), generada_en DATETIME2(0)
);

INSERT INTO #ign_alerta EXEC dbo.sp_calcular_alertas @periodo = '2026-05';
INSERT INTO #ign_alerta EXEC dbo.sp_calcular_alertas @periodo = '2026-06';
INSERT INTO #ign_alerta EXEC dbo.sp_calcular_alertas @periodo = '2026-07';
INSERT INTO #ign_alerta EXEC dbo.sp_calcular_alertas @periodo = '2026-08';
INSERT INTO #ign_alerta EXEC dbo.sp_calcular_alertas @periodo = '2026-09';
INSERT INTO #ign_alerta EXEC dbo.sp_calcular_alertas @periodo = '2026-10';

DROP TABLE #ign_alerta;
GO

PRINT '06_seed_demo.sql: datos FICTICIOS de demostración cargados.';
GO
