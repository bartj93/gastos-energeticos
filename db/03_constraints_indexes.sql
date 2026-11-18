/* =============================================================================
   03_constraints_indexes.sql  -  Índices no agrupados de apoyo (ADR-003)
   Requiere: 02_tables.sql.   Repetible: sí (DROP INDEX IF EXISTS + CREATE).

   No se duplican los índices que ya crean las PK y UNIQUE de 02_tables.sql:
   - Lectura(medidor_id, fecha)            -> UQ_Lectura_medidor_fecha
   - Presupuesto(establecimiento_id, periodo) -> UQ_Presupuesto_establecimiento_periodo
   - Alerta(establecimiento_id, periodo, tipo) -> UQ_Alerta_establecimiento_periodo_tipo
   - Factura(establecimiento_id, numero)   -> UQ_Factura_establecimiento_numero
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

-- Listar sucursales de un comercio (sp_comparar_sucursales, FK sin índice).
DROP INDEX IF EXISTS IX_Establecimiento_comercio_id ON dbo.Establecimiento;
CREATE NONCLUSTERED INDEX IX_Establecimiento_comercio_id
    ON dbo.Establecimiento (comercio_id) INCLUDE (activo);
GO

-- Listar medidores de un establecimiento y unir lecturas con su establecimiento
-- (vw_consumo_lectura, GET /medidores?establecimiento_id=).
DROP INDEX IF EXISTS IX_Medidor_establecimiento_id ON dbo.Medidor;
CREATE NONCLUSTERED INDEX IX_Medidor_establecimiento_id
    ON dbo.Medidor (establecimiento_id);
GO

-- Gasto mensual y factura de referencia (vw_gasto_mensual, D-1, sp_calcular_alertas).
DROP INDEX IF EXISTS IX_Factura_establecimiento_periodo ON dbo.Factura;
CREATE NONCLUSTERED INDEX IX_Factura_establecimiento_periodo
    ON dbo.Factura (establecimiento_id, periodo) INCLUDE (importe, kwh_facturados);
GO

-- Facturas por medidor (apoyo de la FK compuesta FK_Factura_Medidor).
DROP INDEX IF EXISTS IX_Factura_medidor_id ON dbo.Factura;
CREATE NONCLUSTERED INDEX IX_Factura_medidor_id
    ON dbo.Factura (medidor_id, establecimiento_id);
GO

-- Listado de alertas por período (GET /alertas?periodo=, sp_reporte_consolidado).
DROP INDEX IF EXISTS IX_Alerta_periodo ON dbo.Alerta;
CREATE NONCLUSTERED INDEX IX_Alerta_periodo
    ON dbo.Alerta (periodo) INCLUDE (establecimiento_id, tipo);
GO

PRINT '03_constraints_indexes.sql: índices creados.';
GO
