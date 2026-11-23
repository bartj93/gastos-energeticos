/* =============================================================================
   restaurar_bd.sql  -  Restaura GastosEnergeticos desde un archivo .bak

   ADVERTENCIA: REEMPLAZA la base GastosEnergeticos actual por el contenido del
   respaldo (RESTORE ... WITH REPLACE). Todo lo registrado después del respaldo
   se pierde. Se cierran las conexiones abiertas a la base (SINGLE_USER con
   ROLLBACK IMMEDIATE) y al terminar, haya o no error, se vuelve a MULTI_USER.

   Uso (desde la raíz del repositorio): indicar el archivo con la variable de
   entorno ARCHIVO (ruta completa) y ejecutar el script. En Git Bash:
     ARCHIVO='C:\Program Files\Microsoft SQL Server\MSSQL16.MSSQLSERVER\MSSQL\Backup\GastosEnergeticos_AAAAMMDD_HHMMSS.bak' \
       sqlcmd -S localhost -E -b -f 65001 -i scripts/restaurar_bd.sql
   En PowerShell:
     $env:ARCHIVO = 'C:\...\GastosEnergeticos_AAAAMMDD_HHMMSS.bak'
     sqlcmd -S localhost -E -b -f 65001 -i scripts/restaurar_bd.sql
   Si no se define ARCHIVO, sqlcmd termina con "'ARCHIVO' scripting variable not
   defined". No se usa la opción -v de sqlcmd porque, en la versión 16, rechaza
   valores con ":" (las rutas de Windows). Tampoco se declara :setvar, que
   reemplazaría el valor de la variable de entorno.

   El archivo debe estar en una ruta que el servicio de SQL Server pueda leer.
   Para generar un respaldo, usar scripts/backup_bd.sql.
   No aplica a Azure SQL Database (allí la restauración se hace desde el portal).
   ============================================================================= */
SET NOCOUNT ON;
GO

USE master;
GO

DECLARE @archivo NVARCHAR(400) = N'$(ARCHIVO)';

IF @archivo IS NULL OR LTRIM(RTRIM(@archivo)) = N''
    THROW 50021, N'Debe indicar el archivo .bak en la variable ARCHIVO (ruta completa).', 1;

BEGIN TRY
    IF DB_ID(N'GastosEnergeticos') IS NOT NULL
        ALTER DATABASE GastosEnergeticos SET SINGLE_USER WITH ROLLBACK IMMEDIATE;

    RESTORE DATABASE GastosEnergeticos
        FROM DISK = @archivo
        WITH REPLACE, RECOVERY, STATS = 25;

    ALTER DATABASE GastosEnergeticos SET MULTI_USER;
    PRINT N'Base GastosEnergeticos restaurada desde: ' + @archivo;
END TRY
BEGIN CATCH
    -- Siempre se deja la base accesible para todos los usuarios, aunque la restauración falle.
    IF DB_ID(N'GastosEnergeticos') IS NOT NULL
        ALTER DATABASE GastosEnergeticos SET MULTI_USER;
    THROW;
END CATCH;
GO
