/* =============================================================================
   09_backup.sql  -  Demostración: copia de seguridad de GastosEnergeticos

   SOLO para SQL Server LOCAL. Usa la misma lógica de scripts/backup_bd.sql:
   BACKUP DATABASE ... WITH COPY_ONLY, INIT, CHECKSUM y luego
   RESTORE VERIFYONLY ... WITH CHECKSUM.
   COPY_ONLY no altera la cadena normal de respaldos de la instancia.

   El archivo .bak se crea en la carpeta de respaldos por defecto de la instancia
   (SERVERPROPERTY('InstanceDefaultBackupPath')), fuera del repositorio. El nombre
   incluye "demo" y la fecha y hora. No agregar los .bak a git.

   Decir: "El respaldo se verifica con RESTORE VERIFYONLY sin restaurarlo."

   La RESTAURACIÓN no se ejecuta en vivo: reemplaza la base completa. Está en
   scripts/restaurar_bd.sql (indicar la ruta del .bak en la variable de entorno
   ARCHIVO; ver la cabecera de ese script).
   ============================================================================= */
USE master;
GO
SET NOCOUNT ON;

DECLARE @carpeta NVARCHAR(260) = CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS NVARCHAR(260));
DECLARE @archivo NVARCHAR(400);

IF @carpeta IS NULL OR @carpeta = N''
    THROW 50151, N'No se pudo determinar la carpeta de respaldos de la instancia.', 1;

IF RIGHT(@carpeta, 1) NOT IN (N'\', N'/')
    SET @carpeta = @carpeta + N'\';

SET @archivo = @carpeta + N'GastosEnergeticos_demo_'
             + FORMAT(SYSDATETIME(), 'yyyyMMdd') + N'_' + FORMAT(SYSDATETIME(), 'HHmmss') + N'.bak';

BACKUP DATABASE GastosEnergeticos
    TO DISK = @archivo
    WITH COPY_ONLY, INIT, CHECKSUM, STATS = 50,
         NAME = N'GastosEnergeticos - copia de demostración';

RESTORE VERIFYONLY FROM DISK = @archivo WITH CHECKSUM;

PRINT N'Respaldo creado y verificado: ' + @archivo;
PRINT N'Para restaurar (no se hace en vivo): scripts/restaurar_bd.sql con la variable de entorno ARCHIVO.';
GO
