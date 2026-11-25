# Evidencias de validación con comercios

Este directorio contiene los instrumentos y las plantillas para consultar a **5 a 10 pequeños comercios** sobre su práctica actual de control del gasto eléctrico y sobre el prototipo (plan de pruebas y validación). **No contiene resultados**: la consulta **no se realizó**. El equipo decidió no realizarla por tiempo insuficiente dentro del plazo de 6 semanas (0 comercios consultados); el motivo y las consecuencias están en `2026-11-18_motivo_validacion_no_realizada.md`. Los instrumentos quedan listos para una etapa posterior.

**Los resultados son percepciones de una muestra pequeña y no representativa.** No se presentan como estudio estadístico ni como prueba de ahorros o de que el sistema sea el primero de su tipo.

## Contenido

| Archivo | Para qué sirve |
|---|---|
| `2026-11-18_motivo_validacion_no_realizada.md` | Motivo por el que no se realizó la validación, qué se presenta en su lugar y consecuencias (plan de pruebas y validación). |

Instrumentos y plantillas (disponibles, sin aplicar):

| Archivo | Para qué sirve |
|---|---|
| `instrumento/guion_entrevista.md` | Entrevista de 20 a 30 minutos (26 preguntas) con demostración. |
| `instrumento/guia_demostracion.md` | Recorrido de 5 a 8 minutos con 4 tareas y criterio de éxito. |
| `instrumento/encuesta.md` | Alternativa breve de 13 preguntas (unos 5 minutos; la 10b solo para comercios con 2 o más locales). |
| `instrumento/consentimiento_informado.md` | Texto para leer o entregar y hoja de registro del consentimiento. |
| `plantillas/registro_participante.md` | Una copia por comercio (P01, P02, ...). |
| `plantillas/resumen_resultados.md` | Consolidación de todos los comercios. |
| `registros/` | Registros completados (se crea al aplicar el instrumento). |

## Cómo aplicar el instrumento (en una etapa posterior)

El procedimiento siguiente se conserva para una eventual aplicación futura; no se aplicó en esta etapa.

### 1. Preparación

1. El equipo decide qué comercios invitar (ver pendientes del equipo más abajo) y asigna los códigos P01, P02, ... en orden de visita. El listado que une el código con el comercio **no se guarda en el repositorio**; se conserva fuera, en poder del equipo.
2. Cargar los datos de demostración ficticios y revisar los puntos de `guia_demostracion.md` (sección "Preparación").
3. Imprimir o preparar: consentimiento, tarjeta con rangos de gasto (pregunta 3), tarjeta con la factura de ejemplo de la tarea T1 y el guion.
4. Ensayar la entrevista entre integrantes del equipo y cronometrarla. Ese ensayo no cuenta como participante.

### 2. Aplicación

1. Se lee o entrega el consentimiento y se registra la respuesta.
2. Se sigue el orden del guion: perfil, práctica actual, demostración y opinión. No se adelanta la demostración.
3. Si el comercio no puede dedicar el tiempo de la entrevista, se aplica la encuesta.
4. Se anotan citas textuales. No se graba sin autorización expresa.

### 3. Registro (el mismo día)

1. Completar `plantillas/registro_participante.md`.
2. Guardarlo en `docs/evidencias/registros/` con el nombre indicado más abajo.
3. Verificar que no haya nombres de personas, cédulas, teléfonos, RUC ni números de factura.
4. Las hojas de consentimiento firmadas se guardan **fuera del repositorio**. En el registro solo se anota "consentimiento obtenido: sí/no" y la fecha.

### 4. Consolidación

1. Cuando se complete la consulta (o venza el plazo), completar `plantillas/resumen_resultados.md` y guardarlo como `AAAA-MM-DD_resumen_resultados.md` en `docs/evidencias/`.
2. Indicar cuántos comercios se consultaron respecto de la meta y, si no se alcanzó, el motivo (plan de pruebas y validación).
3. Las sugerencias fuera de alcance se agregan a `docs/pendientes.md`; no se implementan.
4. Los hallazgos de usabilidad se entregan al equipo, que decide los cambios. Nadie modifica el prototipo por su cuenta.

## Convención de nombres y fechas (plan de pruebas y validación)

Fecha en formato `AAAA-MM-DD`, código del participante de dos dígitos, tipo de documento:

| Tipo | Nombre de archivo |
|---|---|
| Registro de participante | `registros/2026-11-25_P03_registro.md` |
| Encuesta en papel digitalizada o exportada (sin datos identificables) | `registros/2026-11-25_P03_encuesta.md` |
| Capturas de pantalla de la sesión (solo de la pantalla del prototipo con datos ficticios) | `capturas/2026-11-25_P03_t1_factura.png` |
| Resumen de resultados | `2026-12-02_resumen_resultados.md` |

El nombre del archivo nunca incluye el nombre del comercio ni de la persona. El ejemplo de fecha es solo de formato.

## Quién hace qué (datos generales del proyecto)

| Integrante | Participación sugerida |
|---|---|
| Isaías Rojas | Análisis y documentación: consolida los registros y elabora el resumen de resultados. |
| Gabriel López | Coordinación: contacta comercios, reparte las visitas, guarda los consentimientos firmados fuera del repositorio. |
| Facundo Mármol | Prepara y repone los datos de demostración; anota problemas técnicos del prototipo. |
| Víctor Rodas | Revisa los problemas de usabilidad observados en las pantallas. |
| William Ortola | Verifica que los datos de demostración coincidan con lo que se muestra. |

Cualquier integrante puede entrevistar. Se recomienda entrevistar en pareja (un entrevistador y un anotador) y que no sea el autor de la pantalla que se muestra, para reducir la tentación de defender el diseño.

## Reglas que se mantienen

- No se afirman ahorros, estadísticas ni reducciones de consumo (reglas de redacción del proyecto).
- No se afirma que sea la primera herramienta de su tipo. Las herramientas que mencionen los participantes se registran para la revisión de soluciones existentes.
- No se piden facturas reales ni datos personales.
- Si algo del instrumento no funciona en campo, se anota en `docs/pendientes.md` y se informa al equipo antes de cambiar el guion a mitad de la consulta, para que todos los participantes respondan lo mismo.
