# ADR-004: Contrato detallado de la API REST

- **Estado:** Aceptada
- **Fecha:** 2026-11-17
- **Decide:** Orquestador (Opus)
- **Amplía:** CLAUDE.md §9. Usa los objetos de base de datos de ADR-003.

Este documento es **contrato** entre `backend-agent` y `ui-agent`. Ningún agente lo cambia sin aprobación del orquestador.

---

## 1. Convenciones generales

- Base: `/api`. Cuerpos y respuestas en JSON UTF-8 (salvo el CSV).
- Fechas `"AAAA-MM-DD"`; períodos `"AAAA-MM"`.
- Importes en guaraníes como **enteros** JSON (`1250000`). kWh y porcentajes como números con hasta 2 decimales (`850.5`). `null` cuando no hay valor.
- Booleanos (`activo`, `es_reinicio`) como `true`/`false`.
- Listados: devuelven un **arreglo JSON** (sin envoltorio). Los listados de comercios, establecimientos y medidores muestran solo activos, salvo `?incluir_inactivos=1`.
- Creación: `201 Created` con el objeto creado. Edición y baja lógica: `200 OK` con el objeto actualizado.
- Toda inserción de lecturas pasa por `sp_registrar_lectura` (CLAUDE.md §6). Los cálculos usan las vistas y procedimientos de ADR-003; el backend no reimplementa reglas que ya están en la base.
- El backend no envuelve `sp_registrar_lectura` ni `sp_calcular_alertas` en transacciones propias (ADR-003 §5).
- Todo SQL con parámetros (`?`); nunca concatenando valores.

## 2. Errores

Formato único: `{ "error": "<codigo>", "mensaje": "<texto en español apto para el usuario>" }`.

| Origen | HTTP | `error` |
|---|---|---|
| Validación de entrada en el backend (campo faltante, tipo o formato inválido) | 400 | `validacion` |
| Recurso del path o id referenciado inexistente | 404 | `no_encontrado` |
| THROW 50001 (medidor inexistente o inactivo) | 404 | `medidor_no_disponible` |
| THROW 50002 | 409 | `lectura_duplicada` |
| THROW 50003 | 409 | `lectura_decreciente` |
| THROW 50004 | 409 | `lectura_inconsistente` |
| THROW 50010 | 400 | `periodo_invalido` |
| THROW 50011 | 404 | `no_encontrado` |
| THROW 50012 | 400 | `rango_invalido` |
| Acción que el rol del usuario no tiene (ADR-006) | 403 | `prohibido` |
| Violación de UNIQUE (SQL 2627 / 2601) | 409 | `duplicado` |
| Violación de CHECK o FK (SQL 547) | 400 | `restriccion` |
| Cualquier otro error | 500 | `error_interno` (sin detalles técnicos en `mensaje`; el detalle va al log) |

Para los THROW 500xx, `mensaje` es el texto del procedimiento. Para 2627/2601/547 el backend redacta un mensaje comprensible (por ejemplo "Ya existe una factura con ese número en este establecimiento.").

## 3. Recursos

### Salud
| Método y ruta | Respuesta |
|---|---|
| `GET /api/salud` | `{ "estado": "ok", "bd": "ok" }`; si la base no responde, 503 con `{ "estado": "error", "bd": "error" }` |

### Comercios
Objeto: `{ id, nombre, activo }`
| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/comercios` | `?incluir_inactivos=1` | |
| `POST /api/comercios` | `{ nombre }` | |
| `GET /api/comercios/{id}` | | |
| `PUT /api/comercios/{id}` | `{ nombre?, activo? }` | Permite reactivar |
| `DELETE /api/comercios/{id}` | | Baja lógica: `activo = false`. No desactiva sus establecimientos en cascada. |

### Establecimientos
Objeto: `{ id, comercio_id, comercio_nombre, nombre, sucursal, presupuesto_mensual, umbral_pct_aumento, activo }`
| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/establecimientos` | `?comercio_id=&incluir_inactivos=1` | |
| `POST /api/establecimientos` | `{ comercio_id, nombre, sucursal?, presupuesto_mensual?, umbral_pct_aumento? }` | `comercio_id` debe existir y estar activo (si no: 404 / 400 `validacion`). Sin `umbral_pct_aumento` se aplica el DEFAULT 20. |
| `GET /api/establecimientos/{id}` | | |
| `PUT /api/establecimientos/{id}` | Cualquier campo de POST salvo `comercio_id`, más `activo?` | |
| `DELETE /api/establecimientos/{id}` | | Baja lógica |

### Medidores
Objeto: `{ id, establecimiento_id, codigo, descripcion, activo }`
| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/medidores` | `?establecimiento_id=&incluir_inactivos=1` | |
| `POST /api/medidores` | `{ establecimiento_id, codigo, descripcion? }` | Establecimiento existente y activo. Código duplicado → 409 `duplicado`. |

### Lecturas
Objeto: `{ id, medidor_id, fecha, valor_kwh, es_reinicio, observacion, periodo, consumo_kwh }` (`periodo` y `consumo_kwh` salen de `vw_consumo_lectura`)
| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/lecturas` | `?medidor_id=&desde=&hasta=` (fechas) | Orden por `medidor_id`, `fecha` |
| `POST /api/lecturas` | `{ medidor_id, fecha, valor_kwh, es_reinicio?, observacion? }` | Llama `sp_registrar_lectura`; responde 201 con el objeto completo |

### Facturas
Objeto: `{ id, establecimiento_id, medidor_id, numero, periodo, fecha_emision, importe, kwh_facturados }`
| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/facturas` | `?establecimiento_id=&periodo=` | Orden por `periodo`, `fecha_emision` |
| `POST /api/facturas` | `{ establecimiento_id, medidor_id?, numero, periodo, fecha_emision, importe, kwh_facturados? }` | `importe` entero > 0. Medidor de otro establecimiento → 400 `restriccion` |
| `PUT /api/facturas/{id}` | `{ medidor_id?, numero, periodo, fecha_emision, importe, kwh_facturados? }` | Reemplaza los datos; el establecimiento no cambia. Mismas validaciones que el alta (409 `duplicado`, 400 `validacion`/`restriccion`); 404 si no existe; 400 `validacion` si el establecimiento está inactivo. 200 con el objeto más `alertas_recalculadas` |
| `DELETE /api/facturas/{id}` | | Eliminación física (la factura no tiene baja lógica). 404 si no existe; 400 `validacion` si el establecimiento está inactivo. 200 con el objeto eliminado más `alertas_recalculadas` |

Alertas tras editar o eliminar una factura (decisión del orquestador, 2026-11-18): las alertas ya generadas del período de la factura y del siguiente (que la usa como mes anterior para el umbral), antes y después del cambio, pueden quedar desactualizadas. En esos períodos, solo si ya tenían alertas, el backend borra las alertas del establecimiento y vuelve a ejecutar `sp_calcular_alertas`. `alertas_recalculadas` es la lista de períodos recalculados (puede estar vacía).

### Presupuestos
| Método y ruta | Entrada | Respuesta |
|---|---|---|
| `GET /api/presupuestos?establecimiento_id=` | | Arreglo de filas `{ id, establecimiento_id, periodo, monto }` |
| `GET /api/presupuestos?establecimiento_id=&periodo=` | | Objeto `{ establecimiento_id, periodo, monto, presupuesto_vigente, origen }`: `monto` es la fila del período o `null`; `presupuesto_vigente` sale de `fn_presupuesto_vigente`; `origen` es `"periodo"`, `"defecto"` o `null` |
| `PUT /api/presupuestos` | `{ establecimiento_id, periodo, monto }` | Crea o actualiza la fila del período; 200 con `{ id, establecimiento_id, periodo, monto }` |

### Análisis
| Método y ruta | Entrada | Respuesta |
|---|---|---|
| `GET /api/analisis/consumo` | `?establecimiento_id=` (obligatorio) `&desde=&hasta=` (períodos) | Arreglo por período, ordenado: `{ periodo, gasto_total, cantidad_facturas, kwh_facturados_total, consumo_kwh, precio_kwh_referencia, costo_estimado }`. Une `vw_gasto_mensual` y `vw_costo_estimado_mensual` por período (un período aparece si tiene facturas o consumo; lo que falta va como `0` en `gasto_total`/`cantidad_facturas` y `null` en el resto). |
| `GET /api/analisis/comparar?tipo=periodos` | `&establecimiento_id=&periodo_a=&periodo_b=` | Objeto con las columnas de `sp_comparar_periodos` |
| `GET /api/analisis/comparar?tipo=sucursales` | `&comercio_id=&periodo=` | Arreglo con las columnas de `sp_comparar_sucursales` |
| `POST /api/analisis/alertas/calcular` | `{ periodo, establecimiento_id? }` | `{ "insertadas": [ ...filas de sp_calcular_alertas ] }` |

### Alertas
Objeto: `{ id, establecimiento_id, establecimiento_nombre, comercio_id, periodo, tipo, mensaje, generada_en }` (`generada_en` en ISO 8601 `"AAAA-MM-DDTHH:MM:SS"`)
| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/alertas` | `?establecimiento_id=&comercio_id=&periodo=` | Orden por `generada_en` descendente |

### Reportes
| Método y ruta | Entrada | Respuesta |
|---|---|---|
| `GET /api/reportes/consolidado` | `?desde=&hasta=&comercio_id=` | Arreglo JSON con las columnas de `sp_reporte_consolidado` (alimenta la vista imprimible) |
| `GET /api/reportes/csv` | mismos parámetros | `text/csv; charset=utf-8` con BOM UTF-8 (para que Excel muestre bien las tildes), separador `;`, encabezados = columnas de `sp_reporte_consolidado`, importes sin separador de miles, decimales con punto. `Content-Disposition: attachment; filename="reporte_<desde>_<hasta>.csv"` |

### Sesión y verificación antibot (adenda 2026-11-23)
Las rutas de sesión son públicas. El desafío antibot solo se exige cuando el inicio de sesión está activo (versión publicada o `APP_USUARIO` definido).
| Método y ruta | Entrada | Respuesta |
|---|---|---|
| `GET /api/sesion/desafio` | | 200 `{ "imagen": "data:image/svg+xml;base64,...", "vence_en_seg": 300 }`. Genera un código de 5 dígitos dibujado como trazos SVG y guarda en la cookie de sesión solo un HMAC-SHA256 del código (clave `SECRET_KEY`), un nonce y el vencimiento; nunca el código. Un desafío nuevo reemplaza al anterior. Con el inicio de sesión desactivado responde `{ "imagen": null, "vence_en_seg": 0 }`. |
| `POST /api/sesion` | `{ usuario, clave, captcha, sitio_web }` | Los campos `captcha` (código de la imagen) y `sitio_web` (campo trampa, oculto a las personas, que debe llegar vacío o ausente) son nuevos. Respuesta correcta sin cambios: 200 `{ usuario, login_requerido }`. |

Orden de evaluación de `POST /api/sesion` y errores nuevos (los demás contratos no cambian):

1. 429 `demasiados_intentos`: ya existente (5 intentos fallidos por minuto por IP).
2. 400 `verificacion_fallida`: el campo trampa `sitio_web` trae valor.
3. 400 `captcha_invalido`: el código falta, es incorrecto o venció (5 minutos). El mensaje indica escribir el código de la nueva imagen.
4. 401 `credenciales_invalidas`: ya existente.

El desafío sirve una sola vez: se descarta al evaluarlo, sea correcto o no, por lo que tras cualquier fallo hay que pedir `GET /api/sesion/desafio` de nuevo. Los fallos de trampa y de captcha cuentan para el límite de intentos fallidos. Con el inicio de sesión desactivado, `POST /api/sesion` no exige captcha. Pruebas: `tests/api/test_sesion.py`.

### Usuarios, roles y control por comercio (adenda 2026-11-23)
Diseño y reglas de acceso por rol: `docs/decisiones/ADR-006-usuarios-por-comercio.md`. Resumen del contrato:

- `GET /api/sesion` agrega a su respuesta `rol` (`ADMIN` o `DUENO`), `comercio_id` y `comercio_nombre` (NULL para ADMIN).
- Recurso nuevo `/api/usuarios` (solo ADMIN; un DUENO recibe 403 `prohibido`). Objeto: `{ id, nombre_usuario, rol, comercio_id, comercio_nombre, activo, creado_en }`; nunca incluye `clave_hash`.

| Método y ruta | Entrada | Notas |
|---|---|---|
| `GET /api/usuarios` | | Incluye usuarios desactivados. |
| `POST /api/usuarios` | `{ nombre_usuario, clave, rol, comercio_id }` | `clave` de al menos 8 caracteres. 201 con el usuario. Nombre repetido: 409 `duplicado`. `comercio_id` obligatorio para DUENO; con ADMIN: 400. |
| `PUT /api/usuarios/{id}` | `{ clave?, rol?, comercio_id?, activo? }` | Un ADMIN no puede desactivarse ni quitarse el rol a sí mismo (400). |
| `DELETE /api/usuarios/{id}` | | Baja lógica (`activo = false`). |

Error nuevo en la tabla de §2: 403 `prohibido` (`"No tiene permiso para realizar esta acción."`), para acciones que el rol no tiene. Los ids de otro comercio responden 404 `no_encontrado` para un DUENO. Pruebas: `tests/api/test_usuarios.py`.

## 4. Interfaz web

Flask sirve los archivos estáticos de `app/frontend/` en `/` (`index.html` en la raíz). Las rutas `/api/*` tienen prioridad. `ui-agent` es dueño de `app/frontend/`; `backend-agent` solo configura la ruta de archivos estáticos.

---

## 5. Precisiones de implementación (Fase 2, aprobadas por el orquestador)

Huecos del contrato que `backend-agent` resolvió y el orquestador aprueba; pasan a formar parte del contrato:

- `GET /api/reportes/consolidado` y `/csv` exigen `desde` y `hasta` (400 `validacion` si faltan). `GET /api/presupuestos` exige `establecimiento_id`.
- `rango_invalido` (400) se usa también cuando `desde > hasta` en `GET /api/analisis/consumo` y `GET /api/lecturas`.
- Factura con `establecimiento_id` o `medidor_id` inexistente: 404 `no_encontrado`. Medidor de otro establecimiento: 400 `restriccion`.
- Crear establecimiento o medidor sobre un padre inactivo: 400 `validacion` (si no existe: 404).
- **RF-01, decisión del orquestador:** un establecimiento inactivo no admite facturas, presupuestos ni lecturas nuevas (400 `validacion`); su historial sigue consultable.
- `PUT /api/establecimientos/{id}` ignora `comercio_id`; `umbral_pct_aumento: null` da 400.
- `precio_kwh_referencia` se devuelve redondeado a 2 decimales, como el resto de los valores no enteros.
- Rutas inexistentes: 404 `no_encontrado`; método no permitido: 405 `metodo_no_permitido`.
