# Pendientes

Registro de temas abiertos. Cualquier integrante puede agregar entradas; solo el coordinador las cierra.

## Cierre de Fase 0 y Fase 1 (2026-11-17)

- [x] Formulario recibido (2026-11-17): tiene secciones I a XVII; transcripción sin cédulas ni matrículas en `docs/formulario_proyecto/formulario_original_texto.md`. El Word original queda fuera del repositorio.
- [x] Casos CP-11 a CP-14 confirmados como obligatorios (2026-11-17).
- [x] Rechazo de lectura en medidor inactivo (50001) cubierto por CP-12 (Fase 4).
- [x] Comandos del backend y pruebas documentados en la sección de comandos del proyecto (Fase 2).
- [x] `pyodbc` 5.5.0 funciona con Python 3.14 (riesgo de ADR-001 descartado).
- [ ] `scripts/verificar_bd.sql` muestra avisos "Null value is eliminated by an aggregate"; no afectan el resultado.

## Cierre de Fase 2 (2026-11-17)

- [ ] No hay prueba automática del error 500 `error_interno` (el manejador existe).
- [x] Interfaz creada en `app/frontend/` (Fase 3).
- [ ] Las pruebas de `tests/api` recargan el seed al inicio y al final: no correrlas sobre una base con datos reales de comercios.

## Cierre de Fase 3 (2026-11-17)

- [x] (Resuelto con ADR-005: copia local en `app/frontend/vendor/`.) **Chart.js se cargaba desde CDN:** sin internet los gráficos muestran un aviso (no se probó sin conexión). Si la defensa puede ser sin internet, guardar una copia local en `app/frontend/vendor/` (decisión del equipo; requiere actualizar ADR-001).
- [ ] La vista de impresión no se revisó visualmente impresa (las reglas `@media print` existen y ocultan menú y botones).
- [ ] Modo oscuro no implementado (opcional).
- [ ] La pantalla Alertas usa el mismo campo de período para filtrar y para calcular.

- [ ] **Validación con comercios (análisis):** el equipo debe decidir antes de salir a campo: a qué 5 a 10 comercios invitar y cómo contactarlos; si se aplica la encuesta en papel o en un formulario en línea; quién entrevista; si se graba audio (solo con permiso); y cómo se reponen los datos de demostración entre entrevistas. Verificar con el responsable técnico los valores de la factura de ejemplo de la tarea T1 en `docs/evidencias/instrumento/guia_demostracion.md`. Los instrumentos no contienen resultados.
- [ ] **CP-09 (CSV):** abrir `reporte_*.csv` en Excel o LibreOffice en un equipo que lo tenga; en la prueba solo se verificó con el módulo `csv` de Python (BOM, separador `;`, 9 columnas).
- [ ] **CP-14:** guardar una captura de pantalla del tablero (gráfico de gasto de Casa Central) en `docs/evidencias/` con fecha; la verificación de los datos del gráfico se hizo leyendo el objeto Chart.js.

## Fase 4: estado (2026-11-17)

- [x] 14 casos de prueba documentados, ejecutados y aprobados (`docs/pruebas/casos_de_prueba.md`).
- [x] Instrumento de validación revisado por el equipo (`docs/evidencias/`).
- [ ] **Validación en campo con 5 a 10 comercios:** la realiza el equipo con el instrumento; los resultados se registran en `docs/evidencias/registros/` y se consolidan en `plantillas/resumen_resultados.md`.
- [ ] **Desactivar medidores:** el contrato (ADR-004) no tiene ruta para dar de baja un medidor; hoy solo se puede desde la base. RF-02 no lo exige explícitamente. Decidir si se agrega `PUT /api/medidores/{id}` o se deja documentado como limitación.

## Formulario actualizado (documentación, 2026-11-17)

- [ ] **Decisiones del equipo sobre el formulario:** entregable final (Aplicación / Software o también Prototipo), líder, tutor, beneficiarios indirectos ("No estimada" propuesta) y casilla de continuidad de XV. Lista completa en `docs/formulario_proyecto/cambios_respecto_original.md`.
- [ ] **Validación con comercios vencida:** la meta del 13/11/2026 pasó sin realizarse; el equipo define nueva fecha o documenta el motivo (plan de pruebas y validación).
- [ ] Completar C.I. y matrículas directamente en el Word oficial; incorporar el logo de UNIDA en la portada de la presentación.
- [ ] Guardar capturas de pantalla con fecha en `docs/evidencias/` para los anexos y la presentación.
- [ ] Confirmar que `docs/documento_tecnico.md` y `docs/manual_usuario.md` existen antes de entregar el formulario (XVII los lista como "en elaboración").

## Documentación técnica y manual (documentación, 2026-11-17)

- [ ] Agregar capturas de pantalla al manual (`docs/manual_usuario.md`) en los marcadores `[Captura sugerida: ...]`; guardarlas con fecha en `docs/evidencias/`.
- [ ] Revisar con el equipo el manual de usuario con una persona no técnica antes de entregarlo; el texto no fue probado con usuarios reales.
- [ ] `docs/documento_tecnico.md` cita resultados de pruebas solo según `docs/trazabilidad.md` §3 y `docs/pruebas/casos_de_prueba.md`; actualizar ambos documentos si se vuelven a ejecutar las pruebas o cambia el contrato.

## Cierre de Fase 5 (2026-11-17): lo que queda en manos del equipo

- [ ] **Validación con 5 a 10 comercios** (bloquea el último punto de definición de terminado). La fecha prevista (13/11/2026) venció; definir nueva fecha o documentar el motivo.
- [ ] **Decisiones del formulario** (detalle en `docs/formulario_proyecto/cambios_respecto_original.md`): marcar o no "Prototipo"; confirmar líder y tutor; beneficiarios indirectos; casilla de continuidad de la sección XV.
- [ ] **Pasar al Word** el contenido de `formulario_actualizado.md` y completar ahí C.I. y matrículas (nunca en el repositorio).
- [ ] **Capturas de pantalla**: 10 marcadores en `docs/manual_usuario.md`; guardar las imágenes con fecha en `docs/evidencias/`.
- [ ] **Diapositivas**: armar la presentación a partir de `docs/formulario_proyecto/guion_presentacion.md`.

## Despliegue (2026-11-17)

- [ ] **Dockerfile sin construir:** no hay Docker en la máquina de desarrollo; la primera construcción real es la de Render. Revisar los registros de compilación (docs/despliegue.md, sección 6).
- [ ] **Azure SQL no verificado:** los scripts `db/02` a `db/06` no se ejecutaron contra Azure SQL Database. `USE GastosEnergeticos` debería aceptarse porque la conexión ya está en esa base; si falla con el error 40508, hay que quitar los `USE` (decisión del equipo, `db/` no se modificó).
- [x] **Chart.js local:** `app/frontend/vendor/chart.umd.min.js` (v4.4.1); ADR-001 actualizado.
- [ ] **Limitador de intentos en memoria:** se reinicia con el proceso y cuenta por worker de gunicorn (docs/despliegue.md, sección 4.4).
- [ ] **Sondeo de salud:** en Render `SALUD_VERIFICA_BD=0` para no mantener despierta la base gratuita de Azure; `/api/salud?bd=1` verifica la base.
- [x] (Registrada en ADR-005, precisiones.) Precisión de contrato (ADR-005): `GET/POST /api/sesion` agrega el campo `login_requerido`; con login desactivado responde 200 `{usuario: null, login_requerido: false}`. `/api/salud` puede responder `bd: "no_verificada"`.

## Cierre (documentación, 2026-11-18)

Actualizado (cifras al 2026-11-18; las vigentes al 2026-11-23 son 121 pruebas y 82 comprobaciones, ver las notas finales) a los hechos verificados por el equipo el 2026-11-18 (70 pruebas aprobadas, 46 comprobaciones de base, scripts dos veces seguidas sin error, Chart.js local, inicio de sesión simple, validación no realizada):

- Actualizados: `docs/formulario_proyecto/formulario_actualizado.md` (secciones I, III, 4.2, V, VII, IX, X, XI, XII, XIII, XIV, XV, XVI, XVII), `cambios_respecto_original.md` (decisiones 6 y 8 resueltas), `guion_presentacion.md`, `docs/documento_tecnico.md` (arquitectura, pruebas, seguridad, limitaciones), `docs/manual_usuario.md` (internet y sesión), `docs/evidencias/README.md`, `docs/trazabilidad.md` (fila de verificación del 2026-11-18), `docs/pruebas/casos_de_prueba.md` (notas sobre CDN) y `db/diagrama_er.md` (se agregaron índices y clave única compuesta de Medidor; tablas, columnas y relaciones ya coincidían con `db/02` y `db/03`).
- Sin hallazgos §10 de fondo (ahorros, "primera herramienta", estadísticas, datos personales, emojis). No existe `README.md` en la raíz aunque estructura del repositorio lo prevé.
- Sigue abierto para el equipo:
  - [ ] Pasar el formulario al Word y completar C.I. y matrículas allí.
  - [ ] Decisiones del formulario: entregable (Prototipo), líder, tutor, beneficiarios indirectos, casilla de continuidad de XV.
  - [ ] Capturas de pantalla con fecha en `docs/evidencias/` (manual, CP-14, diapositivas) y apertura del CSV en una hoja de cálculo (CP-09).
  - [ ] Revisar el manual con una persona no técnica; armar las diapositivas.
  - [ ] Mantener la validación declarada como no realizada; el último punto de definición de terminado queda satisfecho solo por el motivo documentado.
  - [ ] Verificación real de Docker y Azure SQL, y flujo con sesión iniciada en la versión publicada.

## Objetos de base de datos adicionales (documentación, 2026-11-23)

- Agregados: función con valor de tabla `fn_resumen_mensual`, procedimiento `sp_calcular_alertas_todos` (cursor), esquema `auditoria` con la tabla `FacturaCambio`, trigger `tr_Factura_auditoria`, y scripts `backup_bd.sql` y `restaurar_bd.sql`. Conteos verificados: `db/01` a `db/07` sin error dos veces seguidas, 74 comprobaciones de base (0 fallas) y 71 pruebas aprobadas en ese momento (84 tras agregar el antibot, ver la nota siguiente).
- Queda abierto: el trigger registra también un `UPDATE` aunque no cambien los valores y no cubre `INSERT` (por el `OUTPUT` sin `INTO` del backend); `fn_resumen_mensual` y `sp_calcular_alertas_todos` no los usa la API (se ejecutan desde la base); backup y restauración no aplican a Azure SQL Database.

## Verificación antibot del inicio de sesión (documentación, 2026-11-23)

- Agregado: código de 5 dígitos dibujado como imagen SVG, campo trampa y límite compartido de intentos (ADR-004 y adenda de ADR-005). Verificado: 84 pruebas aprobadas (13 nuevas) y revisión en el navegador, también a 375 px.
- Queda abierto (límites, no ocultos):
  - [ ] Es una barrera contra automatizaciones simples, no contra programas de reconocimiento de imágenes dedicados.
  - [ ] Sin alternativa para personas con baja visión (audio o pregunta de texto).
  - [ ] El pedido de desafíos (`GET /api/sesion/desafio`) no tiene límite por IP.
  - [ ] Probar un ingreso completo con código correcto en la versión publicada (CP-15 queda parcial hasta entonces).

## Usuarios por comercio y presupuesto base (documentación, 2026-11-23)

- Resuelto: "usuarios por comercio", que figuraba como trabajo futuro (ADR-005 y registros anteriores), quedó implementado según `docs/decisiones/ADR-006-usuarios-por-comercio.md`: tabla `Usuario`, roles `ADMIN` y `DUENO`, control por comercio en el backend, pantalla Usuarios. También se agregó la edición del presupuesto base del establecimiento desde Presupuestos. Verificado: `db/01` a `db/07` dos veces seguidas sin error, 82 comprobaciones de base (0 fallas) y 121 pruebas aprobadas; revisión en el navegador con un dueño del Comercio Demo A (CP-16 y CP-17 aprobados).
- Queda abierto:
  - [ ] Recuperación de contraseña y cambio de contraseña por el propio usuario (hoy solo el administrador cambia las contraseñas).
  - [ ] Si el cuerpo de la petición es inválido, un dueño recibe 400 antes que el 404 por un id ajeno.
  - [ ] El texto "Cómo empezar" de Inicio es genérico para el dueño.
  - [ ] Los datos de demostración no traen usuarios: para la demostración, el administrador crea un dueño desde Usuarios.
  - [ ] En Azure hay que recargar `db/02` a `db/07` (borra los datos y recarga los de demostración) y crear los dueños desde Usuarios.
  - [ ] El administrador definido por variables de entorno (`APP_USUARIO`) no aparece en la lista de usuarios.
