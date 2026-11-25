/* =============================================================================
   02_tables.sql  -  Modelo base (modelo de datos)
   Sistema de gestión y análisis de gastos energéticos para pequeños comercios

   Autor:        equipo del proyecto (Fase 0). Refinamiento posterior: responsable de base de datos (Fase 1).
   Requiere:     01_create_database.sql (crea la base GastosEnergeticos).
   Repetible:    sí. Borra y recrea las tablas en orden inverso de dependencias.
                 ATENCIÓN: re-ejecutar elimina todos los datos.

   Convenciones:
   - Nombres de tablas y columnas = contrato (§6). No cambiar sin aprobación.
   - Restricciones con nombre explícito: PK_, FK_, UQ_, CK_, DF_.
   - Importes en guaraníes (PYG) sin decimales: DECIMAL(14,0).
   - Energía en kWh con dos decimales: DECIMAL(12,2).
   - Período: CHAR(7) con formato 'AAAA-MM' validado por CHECK.
   - Este script contiene PK, FK, UNIQUE, CHECK y DEFAULT del contrato.
     Los índices de rendimiento y restricciones adicionales van en
     03_constraints_indexes.sql.
   - La regla "lectura menor a la anterior se rechaza salvo reinicio" (RF-03)
     NO puede expresarse con CHECK; se implementa en sp_registrar_lectura
     (05_procedures.sql).
   ============================================================================= */

USE GastosEnergeticos;
GO

SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------------------
   Limpieza (orden inverso de dependencias)
   --------------------------------------------------------------------------- */
DROP TABLE IF EXISTS dbo.Usuario;
DROP TABLE IF EXISTS dbo.Alerta;
DROP TABLE IF EXISTS dbo.Presupuesto;
DROP TABLE IF EXISTS dbo.Factura;
DROP TABLE IF EXISTS dbo.Lectura;
DROP TABLE IF EXISTS dbo.Medidor;
DROP TABLE IF EXISTS dbo.Establecimiento;
DROP TABLE IF EXISTS dbo.Comercio;
GO

/* ---------------------------------------------------------------------------
   Comercio: agrupa las sucursales (establecimientos) de un mismo negocio.
   RF-01, RF-07
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Comercio (
    id      INT IDENTITY(1,1) NOT NULL,
    nombre  NVARCHAR(100)     NOT NULL,
    activo  BIT               NOT NULL CONSTRAINT DF_Comercio_activo DEFAULT (1),

    CONSTRAINT PK_Comercio PRIMARY KEY (id),
    CONSTRAINT CK_Comercio_nombre CHECK (LEN(LTRIM(RTRIM(nombre))) > 0)
);
GO

/* ---------------------------------------------------------------------------
   Establecimiento: sucursal o local de un comercio.
   presupuesto_mensual = presupuesto por defecto (se usa si no hay fila en
   Presupuesto para el período). umbral_pct_aumento: ver ADR-002.
   RF-01, RF-08
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Establecimiento (
    id                   INT IDENTITY(1,1) NOT NULL,
    comercio_id          INT               NOT NULL,
    nombre               NVARCHAR(100)     NOT NULL,
    sucursal             NVARCHAR(100)     NULL,
    presupuesto_mensual  DECIMAL(14,0)     NULL,
    umbral_pct_aumento   DECIMAL(5,2)      NOT NULL CONSTRAINT DF_Establecimiento_umbral DEFAULT (20),
    activo               BIT               NOT NULL CONSTRAINT DF_Establecimiento_activo DEFAULT (1),

    CONSTRAINT PK_Establecimiento PRIMARY KEY (id),
    CONSTRAINT FK_Establecimiento_Comercio
        FOREIGN KEY (comercio_id) REFERENCES dbo.Comercio (id),
    CONSTRAINT CK_Establecimiento_nombre CHECK (LEN(LTRIM(RTRIM(nombre))) > 0),
    CONSTRAINT CK_Establecimiento_presupuesto CHECK (presupuesto_mensual IS NULL OR presupuesto_mensual > 0),
    CONSTRAINT CK_Establecimiento_umbral CHECK (umbral_pct_aumento > 0)
);
GO

/* ---------------------------------------------------------------------------
   Medidor: medidor eléctrico de un establecimiento. Código único global.
   UQ_Medidor_id_establecimiento existe para que Factura pueda exigir que el
   medidor indicado pertenezca al mismo establecimiento (FK compuesta).
   RF-02
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Medidor (
    id                  INT IDENTITY(1,1) NOT NULL,
    establecimiento_id  INT               NOT NULL,
    codigo              VARCHAR(30)       NOT NULL,
    descripcion         NVARCHAR(200)     NULL,
    activo              BIT               NOT NULL CONSTRAINT DF_Medidor_activo DEFAULT (1),

    CONSTRAINT PK_Medidor PRIMARY KEY (id),
    CONSTRAINT FK_Medidor_Establecimiento
        FOREIGN KEY (establecimiento_id) REFERENCES dbo.Establecimiento (id),
    CONSTRAINT UQ_Medidor_codigo UNIQUE (codigo),
    CONSTRAINT UQ_Medidor_id_establecimiento UNIQUE (id, establecimiento_id),
    CONSTRAINT CK_Medidor_codigo CHECK (LEN(LTRIM(RTRIM(codigo))) > 0)
);
GO

/* ---------------------------------------------------------------------------
   Lectura: valor acumulado del medidor en una fecha.
   El consumo NO se guarda: se calcula entre lecturas consecutivas (vista).
   es_reinicio = 1: el consumo de esa lectura es su propio valor acumulado.
   RF-03, RF-05
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Lectura (
    id           INT IDENTITY(1,1) NOT NULL,
    medidor_id   INT               NOT NULL,
    fecha        DATE              NOT NULL,
    valor_kwh    DECIMAL(12,2)     NOT NULL,
    es_reinicio  BIT               NOT NULL CONSTRAINT DF_Lectura_es_reinicio DEFAULT (0),
    observacion  NVARCHAR(300)     NULL,

    CONSTRAINT PK_Lectura PRIMARY KEY (id),
    CONSTRAINT FK_Lectura_Medidor
        FOREIGN KEY (medidor_id) REFERENCES dbo.Medidor (id),
    CONSTRAINT UQ_Lectura_medidor_fecha UNIQUE (medidor_id, fecha),
    CONSTRAINT CK_Lectura_valor CHECK (valor_kwh >= 0)
);
GO

/* ---------------------------------------------------------------------------
   Factura: factura eléctrica de un establecimiento, opcionalmente asociada a
   un medidor de ese mismo establecimiento.
   FK_Factura_Medidor es compuesta (medidor_id, establecimiento_id): si
   medidor_id es NULL la FK no se evalúa; si no es NULL, el medidor debe
   pertenecer al establecimiento de la factura.
   RF-04, RF-06
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Factura (
    id                  INT IDENTITY(1,1) NOT NULL,
    establecimiento_id  INT               NOT NULL,
    medidor_id          INT               NULL,
    numero              VARCHAR(30)       NOT NULL,
    periodo             CHAR(7)           NOT NULL,   -- 'AAAA-MM'
    fecha_emision       DATE              NOT NULL,
    importe             DECIMAL(14,0)     NOT NULL,   -- PYG
    kwh_facturados      DECIMAL(12,2)     NULL,

    CONSTRAINT PK_Factura PRIMARY KEY (id),
    CONSTRAINT FK_Factura_Establecimiento
        FOREIGN KEY (establecimiento_id) REFERENCES dbo.Establecimiento (id),
    CONSTRAINT FK_Factura_Medidor
        FOREIGN KEY (medidor_id, establecimiento_id)
        REFERENCES dbo.Medidor (id, establecimiento_id),
    CONSTRAINT UQ_Factura_establecimiento_numero UNIQUE (establecimiento_id, numero),
    CONSTRAINT CK_Factura_numero CHECK (LEN(LTRIM(RTRIM(numero))) > 0),
    CONSTRAINT CK_Factura_periodo CHECK (
        periodo LIKE '[12][0-9][0-9][0-9]-[01][0-9]'
        AND RIGHT(periodo, 2) BETWEEN '01' AND '12'
    ),
    CONSTRAINT CK_Factura_importe CHECK (importe > 0),
    CONSTRAINT CK_Factura_kwh CHECK (kwh_facturados IS NULL OR kwh_facturados >= 0)
);
GO

/* ---------------------------------------------------------------------------
   Presupuesto: presupuesto específico de un establecimiento para un período.
   Prevalece sobre Establecimiento.presupuesto_mensual (modelo de datos).
   RF-08
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Presupuesto (
    id                  INT IDENTITY(1,1) NOT NULL,
    establecimiento_id  INT               NOT NULL,
    periodo             CHAR(7)           NOT NULL,   -- 'AAAA-MM'
    monto               DECIMAL(14,0)     NOT NULL,   -- PYG

    CONSTRAINT PK_Presupuesto PRIMARY KEY (id),
    CONSTRAINT FK_Presupuesto_Establecimiento
        FOREIGN KEY (establecimiento_id) REFERENCES dbo.Establecimiento (id),
    CONSTRAINT UQ_Presupuesto_establecimiento_periodo UNIQUE (establecimiento_id, periodo),
    CONSTRAINT CK_Presupuesto_periodo CHECK (
        periodo LIKE '[12][0-9][0-9][0-9]-[01][0-9]'
        AND RIGHT(periodo, 2) BETWEEN '01' AND '12'
    ),
    CONSTRAINT CK_Presupuesto_monto CHECK (monto > 0)
);
GO

/* ---------------------------------------------------------------------------
   Alerta: generada por sp_calcular_alertas (idempotente).
   UQ_Alerta_... impide duplicar una alerta del mismo tipo en el mismo período.
   RF-09
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Alerta (
    id                  INT IDENTITY(1,1) NOT NULL,
    establecimiento_id  INT               NOT NULL,
    periodo             CHAR(7)           NOT NULL,   -- 'AAAA-MM'
    tipo                VARCHAR(20)       NOT NULL,
    mensaje             NVARCHAR(300)     NULL,
    generada_en         DATETIME2(0)      NOT NULL CONSTRAINT DF_Alerta_generada_en DEFAULT (SYSDATETIME()),

    CONSTRAINT PK_Alerta PRIMARY KEY (id),
    CONSTRAINT FK_Alerta_Establecimiento
        FOREIGN KEY (establecimiento_id) REFERENCES dbo.Establecimiento (id),
    CONSTRAINT UQ_Alerta_establecimiento_periodo_tipo UNIQUE (establecimiento_id, periodo, tipo),
    CONSTRAINT CK_Alerta_periodo CHECK (
        periodo LIKE '[12][0-9][0-9][0-9]-[01][0-9]'
        AND RIGHT(periodo, 2) BETWEEN '01' AND '12'
    ),
    CONSTRAINT CK_Alerta_tipo CHECK (tipo IN ('PRESUPUESTO', 'UMBRAL'))
);
GO

/* ---------------------------------------------------------------------------
   Usuario: cuentas de acceso a la aplicación (ADR-006).
   rol ADMIN: ve y administra todos los comercios (comercio_id NULL).
   rol DUENO: dueño o encargado de un comercio; solo ve ese comercio y sus
   establecimientos (comercio_id obligatorio).
   clave_hash: hash de werkzeug (nunca la contraseña en texto).
   --------------------------------------------------------------------------- */
CREATE TABLE dbo.Usuario (
    id              INT IDENTITY(1,1) NOT NULL,
    nombre_usuario  NVARCHAR(50)      NOT NULL,
    clave_hash      NVARCHAR(255)     NOT NULL,
    rol             VARCHAR(10)       NOT NULL,
    comercio_id     INT               NULL,
    activo          BIT               NOT NULL CONSTRAINT DF_Usuario_activo DEFAULT (1),
    creado_en       DATETIME2(0)      NOT NULL CONSTRAINT DF_Usuario_creado_en DEFAULT (SYSDATETIME()),

    CONSTRAINT PK_Usuario PRIMARY KEY (id),
    CONSTRAINT UQ_Usuario_nombre_usuario UNIQUE (nombre_usuario),
    CONSTRAINT FK_Usuario_Comercio
        FOREIGN KEY (comercio_id) REFERENCES dbo.Comercio (id),
    CONSTRAINT CK_Usuario_nombre CHECK (LEN(LTRIM(RTRIM(nombre_usuario))) >= 3),
    CONSTRAINT CK_Usuario_rol CHECK (rol IN ('ADMIN', 'DUENO')),
    CONSTRAINT CK_Usuario_rol_comercio CHECK (
        (rol = 'ADMIN' AND comercio_id IS NULL)
        OR (rol = 'DUENO' AND comercio_id IS NOT NULL)
    )
);
GO

PRINT '02_tables.sql: 8 tablas creadas (Comercio, Establecimiento, Medidor, Lectura, Factura, Presupuesto, Alerta, Usuario).';
GO
