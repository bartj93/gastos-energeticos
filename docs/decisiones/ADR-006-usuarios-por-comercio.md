# ADR-006: Usuarios por comercio

Fecha: 2026-11-23. Estado: aceptada. Complementa ADR-004 (contrato de API) y ADR-005 (inicio de sesión).

## Contexto

Hasta esta decisión había un único usuario de prueba compartido (`APP_USUARIO`) que veía todos los comercios. Un dueño de comercio que registre sus consumos no debe ver los datos de otros comercios. El equipo decidió implementarlo antes de la entrega (pedido del usuario, 2026-11-23).

## Decisión

### Modelo

Tabla `dbo.Usuario` en `db/02_tables.sql`: `id`, `nombre_usuario` (único, mínimo 3 caracteres), `clave_hash` (hash de werkzeug), `rol` (`ADMIN` o `DUENO`), `comercio_id` (NULL para ADMIN, obligatorio para DUENO; `CHECK`), `activo`, `creado_en`.

- **ADMIN:** ve y administra todos los comercios y crea usuarios.
- **DUENO:** dueño o encargado de un comercio. Solo ve su comercio, sus establecimientos y todo lo que cuelga de ellos (medidores, lecturas, facturas, presupuestos, alertas, análisis, reportes).

### Administrador inicial

El usuario definido por `APP_USUARIO` y `APP_CLAVE_HASH` (variables de entorno, ADR-005) sigue funcionando y tiene rol ADMIN. Así no cambia la configuración del despliegue y siempre hay un administrador aunque la tabla esté vacía. Los demás usuarios los crea un ADMIN desde la aplicación. No se cargan usuarios ni contraseñas en el repositorio ni en los datos de demostración.

### Inicio de sesión

`POST /api/sesion` mantiene el captcha y el campo trampa (ADR-005). Luego compara primero con el administrador de las variables de entorno y, si no coincide, busca en `dbo.Usuario` (activo, y para DUENO con su comercio activo). Mensaje único ante cualquier fallo: `credenciales_invalidas`. La sesión guarda `usuario`, `rol`, `comercio_id` y `usuario_id` (NULL para el administrador de entorno). Un usuario desactivado o con el comercio desactivado pierde el acceso en su siguiente petición.

Sin inicio de sesión (ejecución local, `LOGIN_REQUERIDO` desactivado) la aplicación se comporta como ADMIN, igual que antes.

### Reglas de acceso para DUENO

| Recurso | Regla |
|---|---|
| `GET /comercios` | Solo su comercio. |
| `POST /comercios`, `DELETE /comercios/{id}` | 403 `prohibido`. |
| `GET/PUT /comercios/{id}` | Solo el suyo; otro id: 404. |
| `/establecimientos` | Lista solo los de su comercio. Al crear, `comercio_id` debe ser el suyo (si se omite, se usa el suyo; otro: 403). Ver, editar y desactivar: solo los suyos (otro: 404). |
| `/medidores`, `/lecturas`, `/facturas`, `/presupuestos` | Listas filtradas a sus establecimientos. Crear, editar o eliminar sobre un establecimiento, medidor o factura ajenos: 404. |
| `/analisis/consumo`, `/analisis/comparar` | Establecimiento o comercio ajeno: 404. |
| `POST /analisis/alertas/calcular` | Sin `establecimiento_id`, calcula solo para sus establecimientos activos; ajeno: 404. |
| `GET /alertas` | Solo de sus establecimientos. |
| `/reportes/consolidado`, `/reportes/csv` | Siempre limitado a su comercio (si pide otro: 404). |
| `/usuarios` | 403 `prohibido`. |

Se responde 404 (no 403) ante ids de otro comercio para no revelar que existen. 403 se usa solo para acciones que el rol no tiene.

### Endpoints nuevos

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/usuarios` | Solo ADMIN. Lista `id, nombre_usuario, rol, comercio_id, comercio_nombre, activo, creado_en`. Nunca devuelve `clave_hash`. |
| POST | `/usuarios` | Solo ADMIN. Cuerpo: `nombre_usuario`, `clave` (mínimo 8 caracteres), `rol`, `comercio_id`. 201 con el usuario. Nombre repetido: 409 `duplicado`. |
| PUT | `/usuarios/{id}` | Solo ADMIN. Campos opcionales: `clave`, `rol`, `comercio_id`, `activo`. |
| DELETE | `/usuarios/{id}` | Solo ADMIN. Baja lógica (`activo = 0`). |

`GET /api/sesion` agrega `rol`, `comercio_id` y `comercio_nombre`.

Error nuevo: 403 `{ "error": "prohibido", "mensaje": "No tiene permiso para realizar esta acción." }`.

## Alternativas descartadas

- **Seguridad a nivel de fila en SQL Server (Row-Level Security):** exige que la aplicación pase el usuario a la conexión en cada petición y complica las pruebas y el despliegue en Azure. El filtro en el backend es más simple de revisar para el equipo.
- **Un usuario por establecimiento:** el pedido es que el dueño vea todas sus sucursales.

## Consecuencias

- Todas las rutas que reciben ids deben comprobar el comercio del usuario. Las pruebas cubren el acceso cruzado entre dos dueños de comercios distintos.
- Los datos de demostración no incluyen usuarios; para la demostración, el administrador crea un usuario DUENO desde la pantalla Usuarios.
- En Azure hay que volver a cargar los scripts `db/02` a `db/07` (borra los datos y recarga los de demostración).
- No incluye recuperación de contraseña ni cambio de contraseña por el propio usuario (pendiente).

## Decisiones de implementación (2026-11-23)

1. Un usuario DUENO que envía `PUT /comercios/{id}` con `activo: false` recibe 403 `prohibido`: puede editar el nombre de su comercio, pero no desactivarlo.
2. Un filtro explícito con el id de otro comercio en una lista (por ejemplo `?comercio_id=` o `?establecimiento_id=` ajenos) responde 404, igual que el acceso directo por id.
3. `GET /usuarios` incluye también los usuarios desactivados, para poder reactivarlos. Enviar `comercio_id` con rol ADMIN da 400.
4. Un ADMIN de la tabla no puede desactivarse ni quitarse el rol a sí mismo (400). Crear un usuario con un nombre igual a `APP_USUARIO` da 409 `duplicado`.
5. Al cambiar un usuario a ADMIN, su `comercio_id` queda en NULL.
