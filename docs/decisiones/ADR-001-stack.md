# ADR-001: Stack tecnológico de la aplicación web

- **Estado:** Aceptada (confirmada por el usuario el 2026-11-17).
- **Fecha:** 2026-11-17
- **Decide:** Equipo del proyecto

## Contexto

La decisión de stack fija SQL Server como base de datos y deja abierta la tecnología de la aplicación web. Los criterios son: que el equipo la conozca, que corra en local, que conecte con SQL Server, que tenga gráficos disponibles y que sea gratuita.

Entorno verificado en la máquina de desarrollo (2026-11-17):

| Herramienta | Estado |
|---|---|
| SQL Server 2022 Developer Edition (instancia por defecto `MSSQLSERVER`) | Instalado y en ejecución |
| `sqlcmd` (ODBC 17 tools) | Instalado |
| ODBC Driver 17 y 18 for SQL Server | Instalados |
| Python 3.14 con `pip` | Instalado |
| Java | Instalado |
| Node.js / npm, .NET SDK | No instalados |

## Decisión

| Capa | Tecnología | Motivo |
|---|---|---|
| Base de datos | SQL Server 2022, scripts `.sql` ejecutados con `sqlcmd` | Fijado por la propuesta. |
| Backend | **Python 3 + Flask** | Micro-framework mínimo; expone la API JSON de §9 con muy poco código. Python ya está instalado. |
| Acceso a datos | **pyodbc** con *ODBC Driver 18 for SQL Server* | Driver oficial de Microsoft, ya instalado. Permite llamar procedimientos almacenados con parámetros (`{CALL sp_x (?, ?)}`), evitando concatenar SQL. |
| Autenticación a la BD | **Autenticación de Windows** (`Trusted_Connection=yes`) en desarrollo | No requiere contraseñas: la cadena de conexión en `.env` no contiene secretos. Si en la defensa se usa otro equipo con login SQL, el usuario y la clave van solo en `.env`. |
| Frontend | **HTML + CSS + JavaScript sin framework**, servido por Flask como archivos estáticos desde `app/frontend/` | Sin paso de compilación ni Node.js. Diseño responsivo con CSS propio (flexbox/grid). |
| Gráficos | **Chart.js** 4.4.1, copia local en `app/frontend/vendor/` (antes desde CDN; cambio por ADR-005) | Barras y líneas listas para RF-10; gratuito; funciona sin acceso al CDN. |
| Exportación | CSV generado en el backend con el módulo estándar `csv`; vista imprimible con CSS `@media print` | Cubre RF-11 sin dependencias extra. |
| Pruebas automatizadas | **pytest** | Estándar en Python; permite correr una prueba individual (`pytest tests/test_x.py::test_y`). |
| Configuración | `python-dotenv` para leer `.env` | Mantiene la cadena de conexión fuera del código (decisión de stack). |

Dependencias de Python (a fijar con versión exacta en `app/backend/requirements.txt` durante la Fase 2): `flask`, `pyodbc`, `python-dotenv`, `pytest`.

## Alternativas consideradas

- **Node.js + Express + `mssql`:** igual de simple, pero Node.js no está instalado y agrega un runtime más para el equipo.
- **Java (Spring Boot) + JDBC:** Java está instalado, pero Spring Boot tiene mucha configuración para un MVP de 6 semanas.
- **ASP.NET Core:** integración natural con SQL Server, pero el SDK de .NET no está instalado y la curva es mayor.
- **Frontend con React/Vue:** requiere Node.js y un paso de compilación; no aporta nada indispensable para las 11 pantallas/funciones del MVP.

## Consecuencias

- La lógica de negocio crítica (consumo, agregaciones, alertas, regla de lectura decreciente) vive en **vistas y procedimientos almacenados**; Flask actúa como capa delgada que valida entradas, llama a los procedimientos y devuelve JSON.
- Riesgo: Python 3.14 es reciente. Si `pyodbc` no ofrece instalador binario para 3.14 al momento de la Fase 2, se usa un entorno virtual con Python 3.12 o 3.13. El backend lo verifica al instalar dependencias y lo registra aquí.
- Si el equipo prefiere otro stack, este ADR se reemplaza por uno nuevo antes de iniciar la Fase 2. La Fase 1 (base de datos) no depende de esta decisión.
