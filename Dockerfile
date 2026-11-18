# Imagen para Render (ADR-005). No se pudo construir localmente (sin Docker): la
# primera construccion real ocurre en Render; ver docs/despliegue.md.
#
# Python 3.12: Debian 12 (bookworm) esta soportado por el repositorio de Microsoft
# para msodbcsql18 y pyodbc 5.5.0 publica ruedas binarias para 3.12. Se evita 3.14
# por ser muy reciente. Etiqueta fijada a la serie 3.12 sobre bookworm.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# ODBC Driver 18 for SQL Server (instrucciones oficiales de Microsoft para Debian 12).
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl gnupg ca-certificates unixodbc \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
      | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
 && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list \
      -o /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
 && apt-get purge -y --auto-remove curl gnupg \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv

COPY app/backend/requirements.txt app/backend/requirements.txt
RUN pip install -r app/backend/requirements.txt

# Solo el codigo de la aplicacion (ver .dockerignore).
COPY app/ app/

RUN useradd --system --no-create-home --uid 10001 appuser
USER appuser

# Render define PORT; 10000 es su valor por defecto.
ENV PORT=10000
EXPOSE 10000

# Un solo proceso gunicorn con 2 workers. timeout 120 s: la primera consulta a Azure SQL
# puede tardar si la base esta pausada.
CMD ["sh", "-c", "exec gunicorn --chdir app/backend --workers 2 --timeout 120 --bind 0.0.0.0:${PORT} --access-logfile - 'app:create_app()'"]
