# ADR-005: Despliegue público de prueba (Render + Azure SQL) con inicio de sesión simple

- **Estado:** Aceptada (plataforma y control de acceso elegidos por el usuario el 2026-11-17)
- **Fecha:** 2026-11-17
- **Decide:** Orquestador (Opus), con decisión del usuario sobre plataforma y acceso
- **Cambio de alcance:** sí. Hasta ADR-004 la aplicación corría solo en local. Se agrega una versión publicada en internet para pruebas en la universidad.

## Contexto

El equipo quiere que la aplicación sea accesible desde cualquier navegador mediante un enlace, no solo en la computadora de un integrante. La base debe seguir siendo SQL Server (CLAUDE.md §4.2). La aplicación actual no tiene inicio de sesión y se conecta con autenticación de Windows, que no existe en la nube.

Entorno verificado (2026-11-17): Docker no está instalado en la máquina de desarrollo; la imagen no puede construirse ni probarse localmente y se construye en Render.

## Decisión

| Tema | Decisión |
|---|---|
| Base de datos | **Azure SQL Database** (SQL Server administrado, oferta gratuita). Nombre de la base: `GastosEnergeticos`. Los scripts `db/02` a `db/06` se ejecutan conectándose directamente a esa base (`sqlcmd -d GastosEnergeticos`); `db/01` no se usa en Azure (la base se crea desde el portal). |
| Backend | **Render**, servicio web desde un **Dockerfile** (imagen Linux con Python, Flask, `gunicorn` y *ODBC Driver 18 for SQL Server*). Plan gratuito: el servicio se suspende tras inactividad y tarda alrededor de un minuto en responder la primera vez. |
| Ejecución local | Sin cambios: `python app/backend/app.py` con autenticación de Windows y sin necesidad de Docker. |
| Conexión a la base en la nube | Login SQL (`DB_USER`/`DB_PASSWORD`) con `Encrypt=yes` y `TrustServerCertificate=no`. Credenciales solo como variables de entorno secretas de Render; nunca en el repositorio. |
| Control de acceso | **Inicio de sesión simple**: un usuario de prueba compartido. Usuario y hash de contraseña en variables de entorno (`APP_USUARIO`, `APP_CLAVE_HASH`); sesión con cookie firmada (`SECRET_KEY`), `HttpOnly`, `SameSite=Lax` y `Secure` en producción. Todas las rutas `/api/*` exigen sesión, salvo `GET /api/salud` y las de sesión. En local, el inicio de sesión se puede desactivar con `LOGIN_REQUERIDO=0` (por defecto activo si hay `APP_USUARIO` configurado). |
| Gráficos | Copia local de Chart.js 4.4.1 en `app/frontend/vendor/` (deja de depender del CDN). |
| Código fuente | Render despliega desde un repositorio Git (por ejemplo, GitHub). **Inicializar Git y publicar el repositorio requiere la aprobación explícita del usuario (CLAUDE.md §5 y §12).** |

## Ampliación del contrato de API (ADR-004)

| Método y ruta | Entrada | Respuesta |
|---|---|---|
| `POST /api/sesion` | `{ usuario, clave }` | 200 `{ usuario }` y cookie de sesión; 401 `{ error: "credenciales_invalidas", mensaje }` |
| `GET /api/sesion` | | 200 `{ usuario }` si hay sesión; 401 `{ error: "no_autenticado", mensaje }` si no |
| `DELETE /api/sesion` | | 200 `{}`; cierra la sesión |

Cualquier otra ruta `/api/*` sin sesión responde 401 `no_autenticado`. Los intentos fallidos de inicio de sesión se limitan (por ejemplo, 5 por minuto por dirección IP) con respuesta 429 `demasiados_intentos`.

## Alternativas descartadas

- **Azure App Service:** también válido; el usuario eligió Render.
- **Cambiar a otra base (PostgreSQL, SQLite) para simplificar el hosting:** incumple el requisito de SQL Server.
- **Versión descargable con Docker Compose (SQL Server en contenedor):** exige que cada persona instale Docker y reserve unos 2 GB de memoria para SQL Server; poco práctico para "cualquiera".
- **Usuarios por comercio:** más completo, pero no alcanza antes del 20/11/2026; queda como trabajo futuro (resuelto después en ADR-006, 2026-11-23).

## Consecuencias y riesgos

- **Firewall de Azure SQL:** Render (plan gratuito) no tiene IP fija; habrá que permitir conexiones desde cualquier IP en el firewall de Azure SQL. Se mitiga con contraseña fuerte del login SQL y cifrado obligatorio. Se documenta como riesgo aceptado para una versión de prueba.
- **Dockerfile no probado localmente** (sin Docker): el primer despliegue en Render es la prueba real; la guía incluye cómo leer los registros de compilación.
- **Datos compartidos:** todos los que usen el usuario de prueba ven y modifican los mismos datos. La guía explica cómo recargar los datos de demostración.
- **No es un sistema de producción:** no hay usuarios por comercio, recuperación de contraseña ni copias de seguridad configuradas por el equipo.
- Las cuentas de Azure y Render las crea un integrante del equipo; el orquestador no crea cuentas ni maneja contraseñas.

---

## Precisiones de implementación (aprobadas por el orquestador, 2026-11-17)

- `GET` y `POST /api/sesion` devuelven además `login_requerido` (`true`/`false`). Con el inicio de sesión desactivado (uso local) responden 200 `{ "usuario": null, "login_requerido": false }`.
- `GET /api/salud`: con `SALUD_VERIFICA_BD=0` (valor en `render.yaml`) responde `{ "estado": "ok", "bd": "no_verificada" }` sin consultar la base, para que el sondeo de Render no mantenga activa la base gratuita de Azure; `?bd=1` fuerza la consulta. Por defecto (local) sigue consultando la base.
- En producción (`RENDER` o `PRODUCCION=1`) la aplicación no arranca sin `APP_USUARIO`, `APP_CLAVE_HASH` y `SECRET_KEY`. ProxyFix, cookie `Secure` y HSTS solo se activan en producción.
- Todas las respuestas llevan `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` y una CSP `default-src 'self'` (posible porque Chart.js se sirve desde `app/frontend/vendor/`); las de `/api/*` llevan `Cache-Control: no-store`. Sesiones de 8 horas.
- Imagen base: `python:3.12-slim-bookworm` (Debian 12 soportado por el repositorio de Microsoft para `msodbcsql18`). El entorno local sigue en Python 3.14.
- Chart.js 4.4.1 local: 205.399 bytes, SHA-256 `d2af8974e95271638772e9e9524db5b9a6f58d6ec2d5d781400447b4a31c681e` (verificado por el orquestador).
- `USE GastosEnergeticos` en `db/02` a `db/06`: en Azure SQL Database `USE` solo admite la base actual; como `scripts/desplegar_bd.sh` se conecta con `-d GastosEnergeticos`, debería funcionar. Si Azure devuelve el error 40508, se quitarán esas líneas (pendiente de verificar en el primer despliegue).

## Verificación del despliegue (2026-11-18)

- Publicado en `https://gastos-energeticos.onrender.com/` por el equipo. Comprobado por el orquestador sin iniciar sesión: `GET /api/salud` 200; rutas `/api/*` sin sesión 401 `no_autenticado`; inicio de sesión con credenciales erróneas 401 `credenciales_invalidas`; encabezados CSP, HSTS, `X-Frame-Options`, `X-Content-Type-Options` y `Referrer-Policy` presentes; Chart.js servido con el SHA-256 esperado. La imagen Docker compiló en Render y los scripts `db/02` a `db/06` cargaron en Azure (no hubo error 40508).
- Hallazgo: con la base gratuita de Azure en pausa, la primera consulta falló (`?bd=1` 503 a los 17 s) y respondió 200 en el intento siguiente. Antes del cambio, una pantalla mostraba "Ocurrió un error interno".
- Corrección (cambio menor de contrato, aprobado por el orquestador): con `DB_USER` definido, la conexión se reintenta hasta 4 veces (timeout de 20 s y pausa de 5 s; peor caso 95 s, menor que el timeout de 120 s de gunicorn). Si sigue sin responder: **503 `{ "error": "bd_no_disponible", "mensaje": "La base de datos se está iniciando. Espere un minuto e intente nuevamente." }`**. En local no hay reintentos. Pruebas: `tests/api/test_reconexion.py`.

---

## Adenda 2026-11-23: verificación antibot

**Decisión.** El inicio de sesión de la versión publicada exige un código de verificación de 5 dígitos, dibujado por el servidor como una imagen SVG (`app/backend/captcha.py`). El SVG no contiene texto legible: cada dígito se compone de trazos con giro, escala, desplazamiento y deformación aleatorios, más líneas y puntos de ruido. Se agrega además un campo trampa (`sitio_web`) oculto a las personas: un programa que lo complete es rechazado. En la sesión solo se guarda un HMAC-SHA256 del código (clave `SECRET_KEY`) con un nonce y el vencimiento; el código vence a los 5 minutos y sirve una sola vez. Los fallos cuentan para el límite existente de 5 intentos fallidos por minuto por IP. Contrato en ADR-004 (`GET /api/sesion/desafio` y campos nuevos de `POST /api/sesion`).

**Alternativas descartadas.**

- reCAPTCHA y Cloudflare Turnstile: requieren conexión a internet, claves registradas con una cuenta y ampliar la política CSP (`default-src 'self'`), lo que contradice el criterio de ADR-005 de servir todo desde el propio origen y la demostración sin conexión.
- Librerías de imágenes para generar el desafío: agregan una dependencia que no hace falta para una imagen SVG sencilla.

**Consecuencias.** No requiere configuración adicional ni claves nuevas: usa `SECRET_KEY`, que ya es obligatoria en producción. En local sin inicio de sesión no aparece. Si `SECRET_KEY` cambia, los desafíos pendientes dejan de ser válidos y se pide un código nuevo. Verificación: 13 pruebas nuevas en `tests/api/test_sesion.py` (84 pruebas aprobadas en total el 2026-11-23) y revisión en el navegador, también a 375 px de ancho.

**Límites.**

- Es una barrera contra automatizaciones simples, no contra programas de reconocimiento de imágenes dedicados.
- No tiene alternativa para personas con baja visión (audio o pregunta de texto).
- El pedido de desafíos (`GET /api/sesion/desafio`) no tiene límite por IP.
- El ingreso completo con código correcto en la versión publicada lo debe probar el equipo (cubierto por pruebas automáticas; pendiente de verificación manual).

