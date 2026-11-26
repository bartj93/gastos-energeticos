/* =============================================================================
   10_restaurar_datos_demo.sql  -  Vuelve la base LOCAL al estado inicial de la demo

   BORRA todos los datos de las tablas y recarga los datos FICTICIOS de
   db/06_seed_demo.sql (incluye el vaciado de la auditoría). No duplica el seed:
   lo incluye con el comando :r de sqlcmd.

   Uso: desde la RAÍZ del repositorio, con sqlcmd (la ruta es relativa a la carpeta
   desde la que se ejecuta sqlcmd):
     sqlcmd -S localhost -E -b -f 65001 -i db/demostracion/10_restaurar_datos_demo.sql
   Alternativa equivalente:
     sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql
   En SSMS no usar este archivo (":r" requiere modo SQLCMD y rutas absolutas):
   abrir y ejecutar directamente db/06_seed_demo.sql.
   ============================================================================= */
:r db/06_seed_demo.sql
