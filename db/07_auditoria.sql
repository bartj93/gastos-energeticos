/* =============================================================================
   07_auditoria.sql  -  Esquema de auditoría y trigger sobre Factura

   Requiere: 02_tables.sql (tabla Factura).   Repetible: sí.
   Debe ejecutarse DESPUÉS de 02_tables.sql: ese script borra y recrea Factura,
   lo que elimina el trigger; este script lo vuelve a crear.

   Objetos:
   - Esquema auditoria.
   - Tabla auditoria.FacturaCambio: historial de modificaciones y eliminaciones
     de facturas. No tiene clave foránea a Factura a propósito: debe conservar
     el registro de las facturas ya borradas.
   - Trigger dbo.tr_Factura_auditoria (AFTER UPDATE, DELETE).
     No incluye INSERT a propósito: el backend inserta facturas con
     "INSERT ... OUTPUT inserted.id" sin INTO, y SQL Server lo prohíbe solo si
     hay un trigger habilitado para esa acción.
   - Al recrear la tabla, el historial anterior se pierde (es intencional en la
     recreación de la base desde cero).
   ============================================================================= */
USE GastosEnergeticos;
GO
SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   Esquema auditoria (solo si no existe)
   --------------------------------------------------------------------------- */
IF SCHEMA_ID(N'auditoria') IS NULL
    EXEC (N'CREATE SCHEMA auditoria AUTHORIZATION dbo');
GO

/* ---------------------------------------------------------------------------
   auditoria.FacturaCambio
   Propósito: una fila por cada factura modificada (UPDATE) o eliminada (DELETE),
              con los valores anteriores y, si corresponde, los nuevos.
   --------------------------------------------------------------------------- */
DROP TABLE IF EXISTS auditoria.FacturaCambio;
GO

CREATE TABLE auditoria.FacturaCambio (
    id                  INT IDENTITY(1,1) NOT NULL,
    accion              VARCHAR(6)        NOT NULL,   -- 'UPDATE' o 'DELETE'
    factura_id          INT               NOT NULL,   -- sin FK: se conserva tras borrar la factura
    establecimiento_id  INT               NOT NULL,
    numero              VARCHAR(30)       NOT NULL,
    periodo_anterior    CHAR(7)           NOT NULL,
    periodo_nuevo       CHAR(7)           NULL,       -- NULL en DELETE
    importe_anterior    DECIMAL(14,0)     NOT NULL,
    importe_nuevo       DECIMAL(14,0)     NULL,       -- NULL en DELETE
    kwh_anterior        DECIMAL(12,2)     NULL,
    kwh_nuevo           DECIMAL(12,2)     NULL,       -- NULL en DELETE
    usuario             NVARCHAR(128)     NOT NULL CONSTRAINT DF_FacturaCambio_usuario DEFAULT (SUSER_SNAME()),
    fecha               DATETIME2(0)      NOT NULL CONSTRAINT DF_FacturaCambio_fecha DEFAULT (SYSDATETIME()),

    CONSTRAINT PK_FacturaCambio PRIMARY KEY (id),
    CONSTRAINT CK_FacturaCambio_accion CHECK (accion IN ('UPDATE', 'DELETE'))
);
GO

CREATE INDEX IX_FacturaCambio_factura ON auditoria.FacturaCambio (factura_id);
GO

/* ---------------------------------------------------------------------------
   dbo.tr_Factura_auditoria
   Propósito: registrar en auditoria.FacturaCambio cada UPDATE y DELETE de Factura.
   Basado en conjuntos (sin cursor): una sentencia que afecta varias facturas
   genera una fila de auditoría por factura.
   Distingue UPDATE de DELETE por la existencia de filas en inserted.
   --------------------------------------------------------------------------- */
CREATE OR ALTER TRIGGER dbo.tr_Factura_auditoria
ON dbo.Factura
AFTER UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    IF NOT EXISTS (SELECT 1 FROM deleted)
        RETURN;

    IF EXISTS (SELECT 1 FROM inserted)
    BEGIN
        -- UPDATE: valores anteriores (deleted) y nuevos (inserted), unidos por id.
        INSERT INTO auditoria.FacturaCambio
            (accion, factura_id, establecimiento_id, numero,
             periodo_anterior, periodo_nuevo, importe_anterior, importe_nuevo,
             kwh_anterior, kwh_nuevo)
        SELECT 'UPDATE', d.id, d.establecimiento_id, d.numero,
               d.periodo, i.periodo, d.importe, i.importe,
               d.kwh_facturados, i.kwh_facturados
        FROM deleted AS d
        JOIN inserted AS i ON i.id = d.id;
    END
    ELSE
    BEGIN
        -- DELETE: solo valores anteriores; los nuevos quedan en NULL.
        INSERT INTO auditoria.FacturaCambio
            (accion, factura_id, establecimiento_id, numero,
             periodo_anterior, periodo_nuevo, importe_anterior, importe_nuevo,
             kwh_anterior, kwh_nuevo)
        SELECT 'DELETE', d.id, d.establecimiento_id, d.numero,
               d.periodo, NULL, d.importe, NULL,
               d.kwh_facturados, NULL
        FROM deleted AS d;
    END;
END;
GO

PRINT '07_auditoria.sql: esquema auditoria, tabla FacturaCambio y trigger tr_Factura_auditoria creados.';
GO
