# Gastos energéticos

Sistema de gestión y análisis de gastos energéticos para pequeños comercios. Proyecto académico de la asignatura Base de Datos II, Ingeniería en Informática, UNIDA Paraguay.

Permite registrar comercios, establecimientos, medidores, lecturas y facturas; calcula el consumo entre lecturas, agrupa el gasto por mes, compara períodos y sucursales, controla presupuestos, genera alertas y exporta reportes (vista imprimible y CSV).

Los datos incluidos (`db/06_seed_demo.sql`) son **ficticios**.

## Requisitos

- SQL Server (instancia local, autenticación de Windows) y `sqlcmd`.
- ODBC Driver 18 for SQL Server.
- Python 3.14.

## Puesta en marcha

1. Crear la base `GastosEnergeticos` con los datos de demostración, scripts `db/01` a `db/07` (desde Git Bash, en la raíz del proyecto):
   ```bash
   for f in db/0*.sql; do sqlcmd -S localhost -E -b -f 65001 -i "$f" || break; done
   ```
2. Crear el entorno de Python e instalar dependencias:
   ```bash
   python -m venv app/backend/.venv && app/backend/.venv/Scripts/python -m pip install -r app/backend/requirements.txt
   ```
3. Copiar `app/backend/.env.example` a `app/backend/.env` (en local no hace falta cambiar nada).
4. Levantar la aplicación y abrir http://localhost:5000:
   ```bash
   app/backend/.venv/Scripts/python app/backend/app.py
   ```

## Usuarios

El usuario definido por `APP_USUARIO` (solo en la versión publicada o si se define en `.env`) es el administrador. Para crear el primer dueño de un comercio: iniciar sesión como administrador, abrir **Usuarios**, completar nombre de usuario, contraseña (mínimo 8 caracteres), rol Dueño y el comercio, y guardar. Ese usuario solo verá los datos de su comercio. Los datos de demostración no incluyen usuarios. Detalle en `docs/decisiones/ADR-006-usuarios-por-comercio.md`.

## Pruebas

```bash
app/backend/.venv/Scripts/python -m pytest tests -q
```

Las pruebas recargan los datos de demostración: no ejecutarlas sobre una base con datos reales.

Verificación de la base: `sqlcmd -S localhost -E -b -f 65001 -i scripts/verificar_bd.sql`.

## Copia de seguridad y restauración

Backup completo (`COPY_ONLY`, con verificación); genera `GastosEnergeticos_AAAAMMDD_HHMMSS.bak` en la carpeta de respaldos de la instancia (para otra carpeta, editar la línea `:setvar CARPETA` del script):

```bash
sqlcmd -S localhost -E -b -f 65001 -i scripts/backup_bd.sql
```

Restauración (reemplaza la base actual; el archivo se indica con la variable de entorno `ARCHIVO`):

```bash
ARCHIVO='C:\ruta\GastosEnergeticos_AAAAMMDD_HHMMSS.bak' sqlcmd -S localhost -E -b -f 65001 -i scripts/restaurar_bd.sql
```

En PowerShell: `$env:ARCHIVO = 'C:\ruta\GastosEnergeticos_AAAAMMDD_HHMMSS.bak'` y luego el mismo `sqlcmd`. No aplica a Azure SQL Database. Los `.bak` no se agregan al repositorio.

## Documentación

| Documento | Ruta |
|---|---|
| Documento técnico | `docs/documento_tecnico.md` |
| Manual de usuario | `docs/manual_usuario.md` |
| Diagrama entidad-relación | `db/diagrama_er.md` |
| Decisiones de diseño (ADR), incluida la de usuarios por comercio (ADR-006) | `docs/decisiones/` |
| Casos de prueba | `docs/pruebas/casos_de_prueba.md` |
| Trazabilidad requisito → archivo → prueba | `docs/trazabilidad.md` |
| Formulario del proyecto y guion de presentación | `docs/formulario_proyecto/` |
| Entrega y defensa | `docs/entrega_y_defensa.md` |
| Publicación en internet | `docs/despliegue.md` |
| Temas abiertos | `docs/pendientes.md` |

## Equipo

| Integrante | Rol |
|---|---|
| Gabriel López | Coordinación y documentación |
| William Ortola | Base de datos y consultas SQL |
| Víctor Rodas | Diseño de interfaz y reportes |
| Facundo Mármol | Desarrollo y pruebas |
| Isaías Rojas | Análisis y documentación |
