# Entrega y defensa: lista de control

Versión del 2026-11-23 (el estado verificado se actualizó ese día; el recorrido de la demostración se verificó el 2026-11-18). Complementa `docs/formulario_proyecto/guion_presentacion.md` (contenido de las diapositivas) con lo práctico: qué verificar antes de entregar, cómo hacer la demostración y qué hacer si algo falla.

## 1. Estado verificado el 2026-11-23

| Verificación | Resultado |
|---|---|
| Scripts `db/01` a `db/07` desde cero, dos veces seguidas | Sin errores |
| `scripts/verificar_bd.sql` | 82 comprobaciones, 0 fallas (eran 74 antes de usuarios por comercio) |
| `pytest tests -q` | 121 pruebas aprobadas (eran 84; 37 nuevas, sobre todo `tests/api/test_usuarios.py`) |
| Usuarios por comercio (ADR-006), con inicio de sesión activo | Verificado en el navegador: un dueño del Comercio Demo A ve "usuario · Comercio Demo A" en la barra, no ve el menú Usuarios (`#usuarios` lo devuelve a Inicio) y no aparece ningún dato del Comercio Demo B en las 10 pantallas; sin errores de consola; la lista de usuarios no expone `clave_hash` (CP-16) |
| Presupuesto base desde Presupuestos | Guardar 1.500.000 da presupuesto vigente 1.500.000 con origen "defecto"; quitar lo deja sin presupuesto (CP-17) |
| Verificación antibot del inicio de sesión (código de 5 dígitos) | Código incorrecto: mensaje, campo vacío e imagen nueva, verificado en el navegador, también a 375 px; ingreso con código correcto cubierto por pruebas automáticas, sin verificar a mano |
| Backup (`scripts/backup_bd.sql`), restauración (`scripts/restaurar_bd.sql`) y verificación posterior | Probados sin fallas |
| Las mismas pruebas en un entorno Python nuevo (instalado desde `requirements.txt`) | 70 aprobadas (verificación del 2026-11-18, antes de agregar `test_auditoria_factura` y las pruebas del antibot) |
| Recorrido completo: registrar → calcular → alerta → CSV | Correcto (lectura decreciente y factura repetida rechazadas; alerta no duplicada al recalcular) |
| Credenciales o datos personales en el repositorio | No se encontraron |

## 2. Antes de entregar (lo hace el equipo)

- [ ] Pasar `docs/formulario_proyecto/formulario_actualizado.md` al Word oficial y completar ahí C.I. y matrículas (nunca en el repositorio).
- [ ] Resolver las decisiones del formulario listadas en `docs/formulario_proyecto/cambios_respecto_original.md` (entregable, líder, tutor, beneficiarios indirectos, casilla de continuidad).
- [ ] Tomar las capturas de pantalla del manual (`docs/manual_usuario.md`, marcadores `[Captura sugerida: ...]`) y guardarlas con fecha en `docs/evidencias/`.
- [ ] Probar un ingreso completo con código de verificación correcto en la versión publicada (CP-15 queda parcial hasta entonces).
- [ ] Abrir un CSV exportado en Excel o LibreOffice (pendiente de CP-09) y guardar la captura.
- [ ] Armar las diapositivas a partir de `docs/formulario_proyecto/guion_presentacion.md` e incorporar el logo de UNIDA.
- [ ] Decidir si la carpeta `docs/design_handoff_identidad_visual/` (referencia del diseño visual) forma parte de la entrega.
- [ ] Leer el manual de usuario con una persona no técnica y corregir lo que no se entienda.

## 3. Preparar la máquina de la demostración (el día anterior)

1. Recrear la base con los datos de demostración:
   ```bash
   for f in db/0*.sql; do sqlcmd -S localhost -E -b -f 65001 -i "$f" || break; done
   ```
2. Levantar la aplicación y abrir http://localhost:5000:
   ```bash
   app/backend/.venv/Scripts/python app/backend/app.py
   ```
3. Comprobar http://localhost:5000/api/salud.
4. Los gráficos no necesitan internet (Chart.js está copiado en `app/frontend/vendor/`). Aun así, probar la demostración con el wifi apagado.
5. **No correr las pruebas automatizadas después de preparar la demo**: recargan los datos de demostración y borran lo que se haya cargado a mano.

## 4. Recorrido sugerido para la demostración (5 a 8 minutos)

Todos los datos son **ficticios** (`db/06_seed_demo.sql`); decirlo al empezar. Los importes de las facturas de demostración se calculan como kWh x tarifa residencial de la ANDE del rango de consumo (tarifa informada por el equipo; supuesto de la demostración, no la tarifa oficial vigente).

1. **Inicio:** resumen general y alertas recientes.
2. **Comercios y establecimientos:** Comercio Demo A con Casa Central y Sucursal Norte (comparación entre sucursales).
3. **Registrar una lectura** menor que la anterior → el sistema la rechaza y explica cómo marcar un reinicio (RF-03).
4. **Registrar una factura** con un número ya usado → rechazo con mensaje claro (RF-04).
5. **Tablero:** gráfico de barras de gasto por mes y de líneas de consumo (RF-10).
6. **Comparar:** variación entre períodos y entre sucursales (RF-07). Ejemplo de los datos: Sucursal Norte pasa de 640.200 a 800.032 Gs., un 24,97 %, por encima del umbral de 20 %.
7. **Alertas:** mostrar la alerta de presupuesto de Casa Central 2026-08 (1.299.997 > 1.200.000, ya cargada en los datos de demostración) y la de umbral de Sucursal Norte 2026-08; calcular de nuevo el período 2026-08 para mostrar que no se duplican (RF-09). Para mostrar una alerta nueva, registrar antes una factura que supere el presupuesto en un período sin alerta.
8. **Reportes:** vista imprimible y exportación CSV (RF-11).

9. **Opcional, entrar como dueño** (solo con inicio de sesión activo, por ejemplo en la versión publicada): antes de la demostración, el administrador crea un usuario dueño del Comercio Demo A desde **Usuarios** (los datos de demostración no traen usuarios; recargar `db/06_seed_demo.sql` los borra). Cerrar sesión, ingresar con ese usuario y mostrar que la barra indica el comercio, que no existe el menú Usuarios y que no aparecen datos del Comercio Demo B. No registrar la contraseña en el repositorio.

Al final, recargar los datos de demostración (`db/06_seed_demo.sql`) si se va a repetir.

## 5. Plan de respaldo

- Capturas de cada paso del recorrido en las diapositivas, por si la demostración falla.
- Si la base no responde: volver a ejecutar los scripts del paso 3.1 (tardan menos de un minuto).
- Llevar el proyecto también en una memoria USB o en otra computadora del equipo ya preparada.

## 6. Preguntas probables y quién responde

| Tema | Preguntas probables | Responde |
|---|---|---|
| Modelo de datos | ¿Por qué el consumo no se guarda? ¿Cómo se evita una lectura decreciente si un `CHECK` no compara filas? ¿Por qué `DECIMAL(14,0)` para importes? | William Ortola |
| Procedimientos y vistas | ¿Cómo se calcula el consumo con reinicio? ¿Cómo se evita duplicar alertas? ¿Qué presupuesto se usa si no hay uno para el mes? | William Ortola |
| Objetos avanzados de base de datos | ¿Para qué sirve el trigger? ¿Por qué no incluye `INSERT`? ¿Dónde hay un cursor? ¿Qué devuelve la función de tabla? ¿Para qué el esquema `auditoria`? ¿Cómo se hace backup y restauración? | William Ortola |
| Usuarios y roles | ¿Qué diferencia hay entre `ADMIN` y `DUENO`? ¿Por qué `comercio_id` es NULL para el administrador (restricción `CHECK` de la tabla `Usuario`)? ¿Dónde se guarda la contraseña (solo el hash)? ¿Por qué se descartó la seguridad a nivel de fila de SQL Server? ¿Por qué un id de otro comercio responde 404 y no 403? | Facundo Mármol (backend) y William Ortola (tabla y restricciones) |
| Interfaz y reportes | ¿Cómo se generan los gráficos? ¿Funciona en el celular? ¿Cómo se exporta el CSV? | Víctor Rodas |
| Backend y pruebas | ¿Cómo se conecta la aplicación con SQL Server? ¿Qué cubren las 121 pruebas? ¿Dónde se aplica el control por comercio y cómo se prueba el acceso cruzado entre dos dueños? ¿Cómo funciona el antibot? ¿Cómo se manejan los errores de la base? | Facundo Mármol |
| Validación | ¿Hablaron con comercios? | Isaías Rojas |
| Alcance y gestión | ¿Qué quedó fuera y por qué? ¿Cómo se organizó el trabajo? | Gabriel López |

Respuesta sobre la validación (no esquivarla): la consulta a 5 a 10 comercios no se realizó por falta de tiempo dentro del plazo; el instrumento está preparado y el motivo está documentado en `docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`. Por eso el problema se presenta como hipótesis y no se afirma que los comercios lo tengan ni que la herramienta les sea útil.

Respuesta corta sobre usuarios y roles (Facundo Mármol y William Ortola): hay dos roles. El administrador ve todos los comercios y crea usuarios; el dueño está asociado a un comercio y solo ve ese comercio y lo que cuelga de él. La tabla `Usuario` guarda el hash de la contraseña y una restricción `CHECK` exige `comercio_id` NULL para `ADMIN` y obligatorio para `DUENO`. El control se aplica en el backend (`app/backend/acceso.py`) y no en la base. Se responde 404 y no 403 ante un id de otro comercio para no revelar que ese id existe; 403 se usa solo cuando el rol no tiene la acción (por ejemplo, un dueño que pide `/usuarios` o crea un comercio). Se descartó la seguridad a nivel de fila de SQL Server porque exige pasar el usuario a la conexión en cada petición y complica las pruebas y el despliegue en Azure (ADR-006). Límites que se declaran: no hay recuperación de contraseña ni cambio de contraseña por el propio usuario, y las pruebas cubren la API, no son una auditoría de seguridad independiente.

Respuesta corta sobre el antibot (Facundo Mármol): al iniciar sesión en la versión publicada se pide un código de 5 dígitos que el servidor dibuja como imagen SVG con trazos deformados y ruido, sin servicios externos. El servidor guarda solo un HMAC del código, que vence a los 5 minutos y sirve una sola vez; además hay un campo trampa oculto y un límite de 5 intentos fallidos por minuto por IP. Límites que se declaran: frena automatizaciones simples, no programas de reconocimiento de imágenes dedicados; no tiene alternativa para personas con baja visión; el pedido de imágenes no tiene límite por IP. Detalle en ADR-004 y en la adenda de ADR-005.

Respuestas cortas sobre los objetos avanzados de base de datos (William Ortola):

- **Trigger:** `tr_Factura_auditoria` se dispara `AFTER UPDATE, DELETE` sobre `Factura` y guarda en `auditoria.FacturaCambio` los valores anteriores y nuevos, el usuario y la fecha. Registra también un `UPDATE` que no cambie valores.
- **Por qué no `INSERT`:** el backend inserta facturas con `OUTPUT inserted.id` sin `INTO`, y SQL Server no lo admite si existe un trigger de `INSERT` en la tabla.
- **Cursor:** `sp_calcular_alertas_todos(@periodo)` recorre con un cursor `LOCAL FAST_FORWARD` los establecimientos activos y ejecuta `sp_calcular_alertas` para cada uno; la API no lo usa. También hay un cursor en `db/06_seed_demo.sql`.
- **Función de tabla:** `fn_resumen_mensual(@establecimiento_id, @desde, @hasta)` devuelve por período el gasto, la cantidad de facturas, el consumo, el presupuesto vigente y si lo supera. Ejemplo con datos ficticios: Casa Central 2026-08, gasto 1.299.997 contra presupuesto 1.200.000.
- **Esquemas:** `dbo` contiene los datos del sistema y `auditoria` el historial de cambios, separado de los datos de negocio.
- **Backup:** `scripts/backup_bd.sql` genera un `.bak` con `COPY_ONLY` y `CHECKSUM` y lo verifica; `scripts/restaurar_bd.sql` reemplaza la base desde un `.bak` indicado en la variable `ARCHIVO`. No aplica a Azure SQL Database, que tiene respaldo automático.

## 7. Lo que no se debe decir en la defensa

- Que el sistema ahorra dinero o reduce el consumo.
- Que es la primera herramienta de su tipo.
- Que fue validado con comercios o usuarios reales.
- Cifras sobre comercios o sobre el mercado que no estén en los documentos.
