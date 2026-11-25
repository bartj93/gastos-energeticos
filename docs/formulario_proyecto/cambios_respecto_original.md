# Cambios del formulario actualizado respecto del original

Versión actualizada al 2026-11-18. Compara `formulario_actualizado.md` con `formulario_original_texto.md` (transcripción de la versión presentada antes del desarrollo). Las secciones no mencionadas se conservan sin cambios de fondo (VI, 7.1, 8.1, 8.2, 8.4, XIII salvo notas).

| Sección | Texto original (resumido) | Texto actualizado (resumido) | Motivo / respaldo | ¿Requiere decisión del equipo? |
|---|---|---|---|---|
| Nota inicial | No existía. | Nota de versión actualizada al 2026-11-18 y referencia a este archivo. | Trazabilidad entre versiones. | No |
| I. Entregable final | Marcado solo "Aplicación / Software". | Se mantiene igual; se anota que datos generales del proyecto dice "Prototipo y Aplicación / Software". | datos generales del proyecto; `docs/formulario_proyecto/datos_generales.md`. | **Sí** |
| I. Líder del equipo | Gabriel López (confirmar con el equipo). | Se mantiene, marcado como decisión pendiente. | Original. | **Sí** |
| II.2 Estudiantes | C.I. y matrícula completas en el Word. | Nombres, carrera, semestre y rol iguales; C.I. y matrícula como `[completar en el Word]`. | datos generales del proyecto: datos personales fuera del repositorio. | **Sí** (completar en el Word) |
| II.2 Tutor | Docente responsable (confirmar si también será tutor). | Se mantiene, marcado como decisión pendiente. | Original. | **Sí** |
| III.1 / III.2 / XVI.3 Evidencias | Se recopilará evidencia mediante entrevistas a 5 a 10 comercios. | Se indica que el instrumento está preparado y que la consulta no se realizó (0 comercios; el equipo decidió no hacerla por tiempo insuficiente); la necesidad es una hipótesis no validada. Motivo en `docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`. | `docs/evidencias/README.md`, `docs/evidencias/instrumento/`, `docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`. | No |
| 4.2 Beneficiarios indirectos, cantidad | Vacío. | "No estimada" (propuesta). | No existe respaldo para una cifra. | **Sí** |
| 5.1 / 5.2 Solución | Describe lo que se desarrollaría ("permita..."). | Describe lo construido (consumo con reinicio, gráficos, alertas sin duplicados, CSV e impresión). | `docs/trazabilidad.md`; `db/04_views.sql`, `db/05_procedures.sql`; ADR-003. | No |
| 5.3 Elemento innovador | Diferenciación por validar. | Igual; se aclara que la revisión de soluciones existentes aún no se realizó. | planteamiento del problema. | No |
| 5.4 Viabilidad | "SQL Server y una interfaz web con tecnologías conocidas por el equipo". | Stack real: SQL Server 2022, Python, Flask, pyodbc, HTML/CSS/JavaScript, Chart.js (copia local), pytest; versión publicada de prueba con inicio de sesión simple; limitaciones del despliegue. | `docs/decisiones/ADR-001-stack.md`; `docs/decisiones/ADR-005-despliegue.md`; `docs/pendientes.md`. | No |
| 7.2 Objetivos específicos | Lista de tres objetivos. | Texto igual; se agrega el estado de cada uno (el 1 no cumplido por depender de la consulta). | `docs/trazabilidad.md`; `docs/pendientes.md`. | No |
| 7.3 Metas | Cuatro metas con plazos. | Se agrega columna de situación: aplicación y base de datos cumplidas; 14 casos aprobados (supera 10); validación con comercios no realizada (decisión del equipo, motivo en `docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`). | `docs/trazabilidad.md` §3; `docs/pruebas/casos_de_prueba.md`. | No (resuelta: la validación no se realizó) |
| 8.3 Impacto tecnológico | "Aplicar diseño de bases de datos..." (futuro). | Se redacta en términos de lo aplicado (vistas, procedimientos, pruebas automatizadas). | `db/`, `app/`, `tests/`. | No |
| IX Métricas | Situación inicial y meta. | Nueva columna "Situación al 2026-11-18": 11 de 11 RF probados; 14 de 14 casos aprobados; 46 comprobaciones de BD; 70 pruebas automatizadas. Usuarios y satisfacción: "no medido" (validación no realizada). | `docs/trazabilidad.md` §3; `docs/pruebas/casos_de_prueba.md`. | No |
| X Resultados | Resultados esperados y medios. | Nueva columna de situación; documentación disponible (documento técnico y manual); validación no realizada. | Repositorio; `docs/pendientes.md`. | No |
| XI.1 Metodología | Enfoque incremental en 7 etapas; "herramientas previstas: SQL Server, editor, navegador, diagramación". | Etapas ajustadas al enfoque efectivamente seguido (ADR, scripts versionados, pruebas automatizadas, trazabilidad); herramientas utilizadas. | `docs/decisiones/`, `docs/trazabilidad.md`, ADR-001. | No |
| XI.2 Actividades | Seis actividades con fechas. | Se agrega columna de situación; la actividad 1 (relevamiento con comercios) y la validación de la 5 no se realizaron. Fechas no modificadas. | Repositorio. | **Sí** (fechas efectivas, si desean ajustarlas) |
| XII Recursos | Herramientas previstas, conexión a internet. | Herramientas efectivamente usadas; se aclara que los gráficos ya no requieren internet (copia local de Chart.js). | ADR-001; ADR-005. | No |
| XIII Presupuesto | Cuadro con costos a estimar. | Mantenido; se aclara que no hubo compras. | ADR-001 (herramientas gratuitas). | No |
| XIV Riesgos | Cuatro riesgos. | Columna de situación; "poco acceso a comercios" se materializó (validación no realizada); tres riesgos nuevos observados (Chart.js por CDN, ya resuelto; pruebas que recargan datos; acceso con un único usuario de prueba compartido). | `docs/pendientes.md` (Fases 2 y 3). | No |
| XV Sostenibilidad: casilla | Sin marcar. | Sin marcar. | Original. | **Sí** |
| XV Segunda etapa | Exportación de reportes, múltiples sucursales, tarifas, seguridad. | Exportación, sucursales y usuarios por comercio (ADR-006) ya implementados; trabajo futuro real: recuperación de contraseña, desactivar medidores, control de tarifas, modo oscuro. Se citan los puntos fuera de alcance. | `docs/trazabilidad.md` (RF-07, RF-11); `docs/pendientes.md`; alcance del proyecto. | No |
| XV Suscripción | Posible evolución a servicio de suscripción. | Se mantiene como posibilidad sujeta a evaluación, sin compromiso. | Original; alcance del proyecto (fuera de alcance: multiempresa con planes o pagos). | No |
| XVI Preguntas 1 a 10 | Redactadas en futuro. | Actualizadas: preguntas 3 y 7 con la validación no realizada; 4, 5, 9 y 10 con lo construido y las pruebas. | Formulario actualizado; trazabilidad. | No |
| XVII Anexos | Lista genérica. | Lista de anexos disponibles con ruta y de los que faltan (capturas, CSV en hoja de cálculo); documento técnico, manual, guía de despliegue y motivo de la validación no realizada figuran como disponibles. | Repositorio. | No |

## Los 10 cambios más importantes

1. Evidencias del problema: de "se recopilará" a "instrumento preparado, consulta no realizada" (III.2, XVI.3).
2. Stack real en lugar de "tecnologías conocidas por el equipo" (5.4).
3. Metas con situación real; validación no realizada por decisión del equipo (7.3).
4. Métricas con valores verificables: 14 casos, 46 comprobaciones, 70 pruebas (IX).
5. Metodología según el enfoque efectivamente seguido (11.1).
6. Segunda etapa reemplazada: lo ya implementado se quita y se agrega trabajo futuro real (XV).
7. Riesgos nuevos observados con su medida (XIV).
8. Solución descrita como construida (5.1, 5.2).
9. Anexos con rutas y faltantes (XVII).
10. Actividades con situación al 2026-11-18 (11.2).

## Decisiones del equipo (las resueltas figuran tachadas)

1. **Entregable final (I):** el Word marca solo "Aplicación / Software"; datos generales del proyecto indica "Prototipo y Aplicación / Software". Decidir qué se marca.
2. **Líder del equipo (I):** confirmar a Gabriel López u otra persona.
3. **Tutor (II.2):** confirmar si el docente responsable también es tutor.
4. **Beneficiarios indirectos, cantidad (4.2):** aceptar "No estimada" o definir otra redacción.
5. **Casilla de continuidad (XV):** Sí / No / Requiere una segunda etapa.
6. ~~Validación con comercios~~ **Resuelta (2026-11-18):** el equipo decidió no realizarla por tiempo insuficiente; motivo en `docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`.
7. **Fechas efectivas de las actividades (11.2):** si se ajustan o se mantienen las originales.
8. ~~Chart.js sin conexión~~ **Resuelta:** copia local en `app/frontend/vendor/` (ADR-001 y ADR-005).
9. **Desactivar medidores:** agregar la función o documentarla como limitación (`docs/pendientes.md`).
10. **Verificación del CSV (CP-09)** en una hoja de cálculo y capturas de pantalla para `docs/evidencias/`.

## Datos que el equipo completa directamente en el Word

- Cédula de identidad (C.I.) de los cinco estudiantes.
- Número de matrícula de los cinco estudiantes.
- Logo de UNIDA / Facultad de Ingeniería para la portada de la presentación.

Nota del 2026-11-23: las cifras de este registro (46 comprobaciones, 70 pruebas) corresponden al 2026-11-18. Al 2026-11-23 son 74 comprobaciones de base de datos y 84 pruebas automatizadas (71 antes de agregar la verificación antibot del inicio de sesión), con scripts `db/01` a `db/07`; los casos documentados son 15 (14 aprobados y CP-15 parcial) (ver `docs/trazabilidad.md` §3). Actualización posterior del 2026-11-23: con usuarios por comercio son 82 comprobaciones y 121 pruebas, y los casos documentados son 17 (16 aprobados y CP-15 parcial).
