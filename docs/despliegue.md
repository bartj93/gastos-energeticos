# Guía de despliegue (Render + Azure SQL Database)

Esta guía explica cómo publicar una versión de prueba de la aplicación en internet. Está pensada para un integrante del equipo que nunca desplegó una aplicación. Las decisiones de fondo están en `docs/decisiones/ADR-005-despliegue.md`.

Los nombres de menús y botones de Azure y Render cambian con el tiempo. Si algo no coincide con esta guía, buscar la opción equivalente y, ante la duda, consultar la documentación oficial de cada proveedor.

## 1. Qué se va a obtener y limitaciones

Se obtiene un enlace del tipo `https://<servicio>.onrender.com` donde cualquier persona con un usuario y contraseña válidos puede usar la aplicación con los datos de demostración (ficticios).

Limitaciones que el equipo debe conocer:

- **El servicio se suspende por inactividad.** En el plan gratuito de Render, la primera visita después de un rato sin uso puede tardar cerca de un minuto en responder. Conviene abrir el enlace unos minutos antes de una demostración.
- **La base de Azure también puede estar pausada.** Con la oferta gratuita, la base puede pausarse por inactividad y la primera consulta tarda más o falla una vez (ver sección 6).
- **Datos compartidos.** El administrador (`APP_USUARIO`) ve y modifica todos los datos; cada dueño ve solo los de su comercio (ADR-006), pero todos trabajan sobre la misma base.
- **No es un sistema de producción.** No hay recuperación de contraseña ni copias de seguridad configuradas por el equipo.
- **Los planes gratuitos, sus límites y su duración pueden cambiar.** Consultar los límites vigentes en el sitio de cada proveedor antes de comprometerse a una fecha de entrega.

## 2. Requisitos

1. **Cuenta de Azure.** Una opción es Azure for Students, que se solicita con el correo de la universidad. No se asume que todos los estudiantes de la UNIDA tengan acceso; verificarlo en el sitio de Azure. Puede pedirse tarjeta o no según la oferta: consultar al crear la cuenta.
2. **Cuenta de Render** (https://render.com). Se puede registrar con una cuenta de GitHub.
3. **Un repositorio Git en GitHub.** Render toma el código desde allí. Crear el repositorio y subir el código lo hace el equipo (este proyecto no lo hace automáticamente). Antes de subir:
   - El archivo `app/backend/.env` **no debe subirse**. El `.gitignore` de la raíz ya lo excluye; verificar con `git status` que no aparezca.
   - Nunca escribir contraseñas, hashes ni cadenas de conexión reales en archivos del repositorio.
4. En la computadora de quien despliega: `sqlcmd` (ya usado en el proyecto) y el entorno virtual de `app/backend/.venv`.

## 3. Azure SQL Database

### 3.1 Crear el servidor y la base

1. En el portal de Azure (https://portal.azure.com) buscar **Azure SQL** y elegir **Crear** una **base de datos única (Single database)**.
2. Si el portal ofrece la oferta gratuita (suele aparecer como "Apply free offer"), aplicarla. Consultar en el sitio de Azure las condiciones vigentes.
3. **Nombre de la base de datos: `GastosEnergeticos`** (exactamente así).
4. Crear un **servidor nuevo**. Anotar el nombre (por ejemplo `miservidor`); la dirección completa será `miservidor.database.windows.net`.
5. **Método de autenticación:** elegir autenticación SQL (usuario y contraseña). Definir un usuario administrador (por ejemplo `adminsql`) y una **contraseña fuerte y única** (largo mínimo de 16 caracteres, mezcla de letras, números y símbolos). Guardarla en un gestor de contraseñas; no en el repositorio.
6. Terminar la creación y esperar a que el recurso esté listo.

### 3.2 Reglas de firewall

En el recurso del servidor, abrir **Redes (Networking)**:

1. **Su IP, para cargar los scripts:** usar la opción "Agregar la dirección IP de cliente actual". Si cambia de red o de computadora, repetir.
2. **Acceso desde Render:** el plan gratuito de Render no tiene IP fija, por lo que hay que permitir un rango amplio: agregar una regla con IP inicial `0.0.0.0` e IP final `255.255.255.255`. (La opción "Permitir que los servicios y recursos de Azure accedan a este servidor" **no** sirve para Render, porque Render no está en Azure.)

   **Riesgo (aceptado en ADR-005 para una versión de prueba):** con esa regla, cualquier equipo de internet puede intentar conectarse al servidor. Lo que lo protege es la contraseña fuerte del login SQL y el cifrado obligatorio. Mitigaciones recomendadas: contraseña larga; no reutilizarla; eliminar la regla amplia y apagar el servidor cuando no se use; no cargar datos reales.

### 3.3 Cargar el esquema y los datos de demostración

Desde la raíz del repositorio, en Git Bash:

```bash
export SQLCMDPASSWORD='<contraseña del administrador>'
bash scripts/desplegar_bd.sh miservidor adminsql
```

El script ejecuta `db/02` a `db/07` en orden contra la base `GastosEnergeticos`. La contraseña se toma solo de la variable de entorno `SQLCMDPASSWORD` (no se pasa como argumento, para que no quede en el historial de comandos). `db/01` no se usa: la base se creó desde el portal. Al cerrar la terminal, la variable desaparece.

**Advertencia:** los scripts `db/02` y `db/06` borran los datos existentes (tablas y filas) y cargan los datos de demostración. Si la base de Azure ya tenía datos, incluidos los usuarios creados desde la pantalla Usuarios, se pierden. Esto aplica también al actualizar una base ya publicada con la tabla `Usuario` (`db/02` a `db/07`): hay que volver a crear los dueños.

Si algo falla, el script se detiene en el primer error y muestra el mensaje de `sqlcmd`.

### 3.4 Verificar con una consulta simple

```bash
sqlcmd -S miservidor.database.windows.net -d GastosEnergeticos -U adminsql -Q "SELECT COUNT(*) AS facturas FROM dbo.Factura"
```

(con `SQLCMDPASSWORD` aún definida). Con los datos de demostración debe devolver 19.

## 4. Render

### 4.1 Generar el hash de la contraseña del administrador

El usuario definido por `APP_USUARIO` es el administrador de la aplicación (ADR-006): ve todos los comercios y crea los demás usuarios. La aplicación no guarda la contraseña en texto: se configura su *hash*. Desde la raíz del repositorio:

```bash
app/backend/.venv/Scripts/python scripts/generar_hash_clave.py
```

El script pide la contraseña dos veces (sin mostrarla) e imprime una línea larga que empieza con `scrypt:`. Esa línea es el valor de `APP_CLAVE_HASH`. Anotar la contraseña elegida en un gestor de contraseñas; el hash no permite recuperarla.

### 4.2 Crear el servicio

Opción A, con Blueprint (recomendada):

1. En Render: **New > Blueprint**, conectar el repositorio de GitHub y elegir la rama. Render lee `render.yaml` y crea el servicio `gastos-energeticos` (plan gratuito, Docker).
2. Render pedirá los valores de las variables marcadas como secretas (ver 4.3).

Opción B, manual: **New > Web Service**, elegir el repositorio, **Runtime: Docker** (usa el `Dockerfile` de la raíz), plan gratuito, **Health Check Path** `/api/salud`, y cargar las variables a mano.

### 4.3 Variables de entorno

| Variable | Valor | Secreta |
|---|---|---|
| `DB_SERVER` | `miservidor.database.windows.net` | sí |
| `DB_USER` | usuario administrador de Azure SQL | sí |
| `DB_PASSWORD` | contraseña del administrador | sí |
| `APP_USUARIO` | usuario administrador de la aplicación (por ejemplo `admin`) | sí |
| `APP_CLAVE_HASH` | la línea generada en 4.1 | sí |
| `SECRET_KEY` | la genera Render (`generateValue`); con carga manual, usar un valor aleatorio largo. También firma el código de verificación del inicio de sesión (antibot): no requiere configuración adicional | sí |
| `DB_NAME` | `GastosEnergeticos` | no |
| `DB_DRIVER` | `ODBC Driver 18 for SQL Server` | no |
| `SALUD_VERIFICA_BD` | `0` (el sondeo de salud de Render no consulta la base; así no la mantiene despierta) | no |

Si `DB_USER` está definido, la aplicación se conecta con login SQL, `Encrypt=yes` y `TrustServerCertificate=no`. Render define `RENDER=true` por sí mismo; con esa variable la aplicación activa la cookie `Secure`, HSTS y **se niega a arrancar sin inicio de sesión configurado** (para no publicar sin protección).

### 4.4 Desplegar y revisar

1. Iniciar el despliegue. La primera construcción puede tardar varios minutos (instala el controlador ODBC).
2. Pestaña **Logs**: revisar primero los registros de **compilación (build)**; errores del `Dockerfile` aparecen ahí. Luego los de **ejecución**: debe verse a gunicorn escuchando en el puerto indicado.
3. Abrir `https://<servicio>.onrender.com/api/salud`. Debe responder `{"bd":"no_verificada","estado":"ok"}`. Para comprobar también la base: `https://<servicio>.onrender.com/api/salud?bd=1` debe responder `{"bd":"ok","estado":"ok"}` (si la base estaba pausada, la primera vez puede tardar o fallar; repetir).
4. Abrir `https://<servicio>.onrender.com/`. Debe aparecer la pantalla "Iniciar sesión". Ingresar con `APP_USUARIO` y la contraseña elegida en 4.1; debe cargar el tablero con los datos de demostración y los gráficos.
5. Entrar a **Usuarios** y crear un usuario dueño para un comercio de demostración (los datos de demostración no traen usuarios); cerrar sesión e ingresar con ese usuario para comprobar que solo ve su comercio.
6. Probar "Cerrar sesión".

Seguridad del acceso: tras 5 intentos fallidos en un minuto desde una misma IP, el inicio de sesión responde "demasiados intentos". Ese contador está en memoria: se reinicia al reiniciarse el servicio y, como hay 2 procesos, cada uno cuenta por separado.

## 5. Operación

- **Recargar los datos de demostración en Azure** (por ejemplo, después de una prueba o una entrevista):

  ```bash
  export SQLCMDPASSWORD='<contraseña del administrador>'
  bash scripts/desplegar_bd.sh miservidor adminsql db/06_seed_demo.sql
  ```

  Borra todos los datos de las tablas, incluidos los usuarios creados desde la pantalla Usuarios (`db/06_seed_demo.sql` ejecuta `DELETE FROM dbo.Usuario`), y carga el conjunto ficticio. Hay que volver a crear los dueños.
- **Crear dueños:** el administrador los crea desde la pantalla Usuarios (ver `docs/manual_usuario.md`, sección 3.10). Cada dueño queda asociado a un comercio.
- **Cambiar la contraseña del administrador:** generar un hash nuevo (4.1), actualizar `APP_CLAVE_HASH` en Render (Environment) y esperar el reinicio. Las contraseñas de los dueños las cambia el administrador desde Usuarios. Las sesiones abiertas siguen válidas hasta que venzan (8 horas) o se cambie `SECRET_KEY`.
- **Actualizar la aplicación:** subir los cambios al repositorio; Render vuelve a desplegar si el despliegue automático está activo.
- **Al terminar el semestre:** para no consumir crédito ni dejar un servidor expuesto, eliminar o suspender el servicio en Render, eliminar la regla de firewall `0.0.0.0-255.255.255.255` y eliminar el servidor o el grupo de recursos en Azure. Verificar en el panel de costos de Azure que no queden recursos activos.

## 6. Solución de problemas frecuentes

| Síntoma | Causa probable y qué hacer |
|---|---|
| La compilación falla en el paso de `msodbcsql18` | Problema de red o de repositorio de Microsoft durante la construcción. Reintentar el despliegue y copiar el mensaje del registro de compilación al equipo. |
| En ejecución: `Can't open lib 'ODBC Driver 18 for SQL Server'` | El controlador no se instaló o `DB_DRIVER` está mal escrito. Verificar que sea exactamente `ODBC Driver 18 for SQL Server`. |
| `Cannot open server ... requested by the login. Client with IP address ... is not allowed to access the server` | Falta la regla de firewall de Azure para esa IP (sección 3.2). Esperar un par de minutos después de crearla. |
| `Login failed for user` | Usuario o contraseña de `DB_USER`/`DB_PASSWORD` incorrectos, o la contraseña tiene caracteres especiales mal copiados. Volver a pegarla. |
| `Database 'GastosEnergeticos' on server ... is not currently available` (error 40613) | La base gratuita estaba pausada. Esperar un minuto y reintentar; la aplicación espera hasta 45 segundos al conectar. |
| `/api/salud?bd=1` responde 503 | La aplicación no logra consultar la base; ver los registros de ejecución para el mensaje del controlador. |
| El login responde 401 "Usuario o contraseña incorrectos" aunque sean correctos | El `APP_CLAVE_HASH` se pegó incompleto (debe incluir todo, con los signos `$`) o con espacios. Regenerar y pegar de nuevo. |
| Todas las pantallas piden iniciar sesión en bucle | Cookies bloqueadas en el navegador, o `SECRET_KEY` cambió. Permitir cookies del sitio e iniciar sesión otra vez. |
| La aplicación no arranca: "faltan variables de entorno" | Falta `APP_USUARIO`, `APP_CLAVE_HASH` o `SECRET_KEY`. Es intencional: no se publica sin protección. |
| El enlace tarda un minuto o más en abrir | El servicio gratuito estaba suspendido por inactividad. Esperar. |
| Error 429 "demasiados intentos" | Demasiados intentos fallidos de inicio de sesión. Esperar un minuto. |

## 7. Uso local (sin cambios)

La ejecución local sigue igual: `python app/backend/app.py` con autenticación de Windows y sin inicio de sesión (el `.env` local no define `APP_USUARIO`). Para probar el inicio de sesión en local, definir en la terminal (no en `.env`) `APP_USUARIO`, `APP_CLAVE_HASH`, `SECRET_KEY` y `LOGIN_REQUERIDO=1` antes de ejecutar la aplicación.
