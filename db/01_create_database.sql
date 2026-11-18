/* =============================================================================
   01_create_database.sql
   Crea la base GastosEnergeticos solo si no existe. No la borra.
   Repetible: sí.
   Ejecución: sqlcmd -S localhost -E -b -f 65001 -i db/01_create_database.sql
   ============================================================================= */
SET NOCOUNT ON;
GO

IF DB_ID(N'GastosEnergeticos') IS NULL
BEGIN
    CREATE DATABASE GastosEnergeticos;
    PRINT '01_create_database.sql: base GastosEnergeticos creada.';
END
ELSE
    PRINT '01_create_database.sql: la base GastosEnergeticos ya existe; no se modifica.';
GO
