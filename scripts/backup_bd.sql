/* =============================================================================
   backup_bd.sql  -  Copia de seguridad completa de GastosEnergeticos

   Genera GastosEnergeticos_AAAAMMDD_HHMMSS.bak con BACKUP DATABASE ... COPY_ONLY,
   INIT y CHECKSUM, y luego lo valida con RESTORE VERIFYONLY ... WITH CHECKSUM.
   COPY_ONLY: no altera la cadena normal de respaldos de la instancia.

   Uso (desde la raíz del repositorio; SQL Server local con autenticación de Windows):
     sqlcmd -S localhost -E -b -f 65001 -i scripts/backup_bd.sql

   Carpeta de destino:
   - Por defecto (CARPETA vacío) se usa la carpeta de respaldos de la instancia,
     SERVERPROPERTY('InstanceDefaultBackupPath'). El servicio de SQL Server debe
     tener permiso de escritura en la carpeta (la de la instancia ya lo tiene).
   - Para otra carpeta, edite el valor de la línea :setvar de más abajo, por ejemplo
     :setvar CARPETA "D:\Respaldos". No se usa la opción -v de sqlcmd porque, en la
     versión 16 de sqlcmd, un :setvar del script reemplaza lo pasado con -v y -v
     rechaza valores con ":".
   - Los .bak quedan fuera del repositorio. No agregarlos a git.

   No aplica a Azure SQL Database: allí el respaldo es automático del servicio
   (restauración a un punto en el tiempo desde el portal de Azure) y BACKUP
   DATABASE ... TO DISK no está disponible.
   ============================================================================= */
:setvar CARPETA ""
SET NOCOUNT ON;
GO

DECLARE @carpeta NVARCHAR(260) = N'$(CARPETA)';
DECLARE @archivo NVARCHAR(400);

IF @carpeta = N''
    SET @carpeta = CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS NVARCHAR(260));

IF @carpeta IS NULL OR @carpeta = N''
    THROW 50020, N'No se pudo determinar la carpeta de respaldos. Indique una en :setvar CARPETA.', 1;

IF RIGHT(@carpeta, 1) NOT IN (N'\', N'/')
    SET @carpeta = @carpeta + N'\';

SET @archivo = @carpeta + N'GastosEnergeticos_'
             + FORMAT(SYSDATETIME(), 'yyyyMMdd') + N'_' + FORMAT(SYSDATETIME(), 'HHmmss') + N'.bak';

BACKUP DATABASE GastosEnergeticos
    TO DISK = @archivo
    WITH COPY_ONLY, INIT, CHECKSUM, STATS = 25,
         NAME = N'GastosEnergeticos - copia completa';

RESTORE VERIFYONLY FROM DISK = @archivo WITH CHECKSUM;

PRINT N'Respaldo creado y verificado: ' + @archivo;
GO
