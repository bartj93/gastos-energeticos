#!/usr/bin/env bash
# Carga el esquema y los datos de demostracion en Azure SQL Database (ADR-005).
#
# Uso (desde la raiz del repositorio, en Git Bash):
#   export SQLCMDPASSWORD='...'                 # la contrasena SOLO por variable de entorno
#   bash scripts/desplegar_bd.sh <servidor> <usuario> [archivo.sql ...]
#   o con variables: AZURE_SQL_SERVER=miservidor AZURE_SQL_USER=admin bash scripts/desplegar_bd.sh
#
# <servidor> puede ser "miservidor" o "miservidor.database.windows.net".
# Sin archivos, ejecuta db/02 a db/07 en orden. Para recargar solo los datos de
# demostracion:  bash scripts/desplegar_bd.sh <servidor> <usuario> db/06_seed_demo.sql
#
# - db/01_create_database.sql NO se usa en Azure: la base GastosEnergeticos se crea
#   desde el portal de Azure (la oferta gratuita se configura alli).
# - Los scripts empiezan con "USE GastosEnergeticos". En Azure SQL Database no se puede
#   cambiar de base con USE, pero se acepta nombrar la base a la que la conexion ya
#   esta conectada (-d GastosEnergeticos), asi que no hace falta modificarlos.
# - Los scripts 02 y 06 BORRAN los datos existentes (tablas / filas): es intencional.
# - Rutas relativas a proposito: en Git Bash las rutas absolutas C:/... fallan con sqlcmd.
set -euo pipefail

servidor="${1:-${AZURE_SQL_SERVER:-}}"
usuario="${2:-${AZURE_SQL_USER:-}}"
shift 2 2>/dev/null || shift $# 2>/dev/null || true

if [ -z "$servidor" ] || [ -z "$usuario" ]; then
  echo "Uso: bash scripts/desplegar_bd.sh <servidor> <usuario> [archivo.sql ...]" >&2
  exit 2
fi
if [ -z "${SQLCMDPASSWORD:-}" ]; then
  echo "Defina la contrasena en la variable de entorno SQLCMDPASSWORD (no como argumento)." >&2
  exit 2
fi
case "$servidor" in
  *.database.windows.net) ;;
  *) servidor="${servidor}.database.windows.net" ;;
esac

if [ "$#" -gt 0 ]; then
  archivos=("$@")
else
  archivos=(db/02_tables.sql db/03_constraints_indexes.sql db/04_views.sql db/05_procedures.sql db/06_seed_demo.sql db/07_auditoria.sql)
fi

for f in "${archivos[@]}"; do
  [ -f "$f" ] || { echo "No existe $f (ejecute el script desde la raiz del repositorio)." >&2; exit 2; }
  echo "==> $f"
  # Azure exige conexion cifrada y sqlcmd 18 la usa por defecto; no se agrega -C
  # (confiar en el certificado) para que se valide.
  # -l 90: la base gratuita de Azure puede estar pausada y tardar en despertar.
  sqlcmd -S "$servidor" -d GastosEnergeticos -U "$usuario" -l 90 -b -f 65001 -i "$f"
done
echo "Listo: $(date +%F)"
