# Guion de la presentación del Workshop

Coherente con `formulario_actualizado.md` (versión al 2026-11-17). Formato exigido por el Workshop: diapositivas 1 a 5 y demostración. Cada diapositiva tiene título, viñetas cortas, nota para el orador y sugerencia de visual. Datos de demostración: ficticios.

Reglas para el orador: no afirmar ahorros ni reducciones de consumo; no decir que es la primera herramienta de su tipo; la consulta a comercios todavía no se hizo.

---

## Diapositiva 1. Portada

**Título:** Sistema de gestión y análisis de gastos energéticos para pequeños comercios

- Asignatura: Base de Datos II. Carrera: Ingeniería en Informática.
- Integrantes: Gabriel López, William Ortola, Víctor Rodas, Facundo Mármol, Isaías Rojas.
- Docente responsable: Erwin Roger Gualambo Poclín.
- ODS vinculado: ODS 7 (principal); ODS 9 (complementario).
- Workshop "Ingeniería Sostenible: Tecnología con Impacto".

**Nota para el orador:** presentar al equipo y el nombre del proyecto en 20 segundos; mencionar los roles solo si se pregunta.

**Visual sugerido:** logo de UNIDA / Facultad de Ingeniería (a incorporar por el equipo), nombre del proyecto y los iconos de ODS 7 y ODS 9.

---

## Diapositiva 2. Problema o necesidad del entorno

**Título:** Organizar la factura de luz no siempre es simple

- Qué: dificultad para organizar facturas y lecturas, comparar meses y detectar aumentos a tiempo.
- Dónde: pequeños comercios de Paraguay.
- A quién afecta: propietarios y administradores; también empleados que apoyan la gestión.
- Por qué importa: sin información ordenada, las decisiones se toman sin comparación.
- Estado de la evidencia: **hipótesis en validación**.

**Nota para el orador:** decir con claridad que el problema es una hipótesis. El instrumento de consulta (entrevista, encuesta, demostración guiada) está preparado y la consulta a 5 a 10 comercios todavía no se realizó. Si el equipo la realiza antes de la defensa, completar el recuadro de resultados con datos reales y presentarlos como percepciones de una muestra pequeña, no como estadística.

**Visual sugerido:** esquema de causas (registro manual disperso, planillas no estandarizadas, sin comparaciones, sin alertas). Recuadro "Resultados de la consulta a comercios: [completar con datos reales; si no se hizo, dejar 'pendiente']".

---

## Diapositiva 3. Población beneficiaria

**Título:** A quién está dirigido

- Directos: propietarios y administradores de pequeños comercios.
- Indirectos: empleados y responsables de apoyar la gestión administrativa.
- Cantidad estimada: directos, 5 a 10 comercios para una primera validación (sin confirmar); indirectos, no estimada.
- Grupo de interés: empresas.

**Nota para el orador:** no hay cifra confirmada de beneficiarios. La cantidad real se determinará luego del relevamiento y de las pruebas piloto.

**Visual sugerido:** dos círculos concéntricos (directos al centro, indirectos alrededor) con las cantidades.

---

## Diapositiva 4. Solución propuesta (qué es y cómo funciona)

**Título:** Una aplicación web con base de datos relacional

- Qué propone el equipo: registrar comercios, sucursales, medidores, lecturas, facturas y presupuestos.
- Cómo funciona: consumo como diferencia entre lecturas consecutivas; totales por mes; alertas por presupuesto o aumento sobre el umbral (20 % por defecto).
- Necesidad que resuelve: orden, comparación y aviso a tiempo del gasto eléctrico.
- Entregable: Aplicación / Software (decisión pendiente sobre marcar también "Prototipo").
- Tecnología: SQL Server 2022, Python, Flask, Chart.js.

**Nota para el orador:** el consumo no se guarda, se calcula. Las reglas críticas (lectura decreciente, reinicio de medidor, alertas sin duplicar) están en la base de datos. Mencionar que la aplicación está construida y probada con datos ficticios.

**Visual sugerido:** diagrama de flujo "registrar -> calcular -> comparar -> alertar -> exportar" y captura de pantalla del tablero (pendiente de guardar en `docs/evidencias/`).

---

## Diapositiva 5. Solución propuesta (diferencia, ODS e impacto)

**Título:** Qué la diferencia y qué esperamos

- Diferencia: enfoque en pequeños comercios, comparación entre sucursales y presupuestos; **a validar** con usuarios y con una revisión de soluciones existentes.
- ODS 7: seguimiento del consumo y uso eficiente de la energía. ODS 9: solución digital basada en datos.
- Impacto esperado: facilitar el registro, mejorar la comparación y ayudar a detectar aumentos de gasto.
- Sin garantías: no promete reducir consumo ni facturas.
- Resultados técnicos: 14 de 14 casos de prueba aprobados; 47 pruebas automatizadas aprobadas.

**Nota para el orador:** no decir que es la primera herramienta. El ahorro depende de las decisiones de cada comercio. La validación con comercios está pendiente y es el próximo paso.

**Visual sugerido:** iconos de ODS 7 y ODS 9; tabla breve "Verificado / Pendiente" (verificado: base, aplicación, 14 casos; pendiente: validación con comercios, apertura del CSV en hoja de cálculo).

---

## Demostración (3 a 5 minutos, datos ficticios)

Preparación: cargar `db/06_seed_demo.sql` y abrir el Tablero. Detalle completo en `docs/evidencias/instrumento/guia_demostracion.md`. Tener internet para los gráficos (Chart.js por CDN). Aclarar a la audiencia que los datos son inventados.

| Paso | Tiempo | Acción | Qué mostrar |
|---|---|---|---|
| 1 | 0:45 | Tablero | Gasto por mes (barras) y consumo (líneas) de Casa Central. |
| 2 | 1:15 | Registrar una factura | En Facturas: establecimiento "Demo A - Casa Central", número DEMO-9001, período 2026-11, emisión 2026-11-05, importe 1.500.000 Gs., 1.100 kWh. |
| 3 | 1:00 | Ver alertas | En Alertas, período 2026-11, "Calcular alertas del período": aparecen PRESUPUESTO (1.500.000 > 1.200.000) y UMBRAL (+27,12 % sobre octubre, 1.180.000 Gs.). |
| 4 | 0:45 | Comparar sucursales | En Comparar, sucursales del Comercio Demo A, período 2026-08: variaciones de +18,18 % (Casa Central) y +25,00 % (Sucursal Norte). |
| 5 | 0:30 | Exportar reporte | En Reportes, "Descargar CSV" o "Imprimir". |

**Nota para el orador:** los valores de la factura de ejemplo fueron verificados contra el seed según `guia_demostracion.md`; el responsable técnico debe confirmarlos antes de la defensa. Tras la demostración, reponer los datos con `sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql`. Si falla internet, los gráficos mostrarán un aviso: continuar con las tablas.

**Visual sugerido:** capturas de pantalla de respaldo de cada paso, por si falla la conexión o la base.

---

## Respuestas breves a las 10 preguntas de la sección XVI

1. **Problema:** dificultad para organizar facturas y lecturas, comparar meses y detectar aumentos a tiempo.
2. **A quién afecta:** propietarios y administradores de pequeños comercios; indirectamente, sus empleados.
3. **Evidencia:** hipótesis en validación; instrumento preparado, consulta a 5 a 10 comercios pendiente. [Completar con resultados reales si se realiza.]
4. **Solución:** software web con base de datos relacional para registrar, comparar y alertar sobre el gasto eléctrico; construido y probado.
5. **Cómo funciona:** registro de comercio, medidor, lecturas y facturas; cálculo por mes; gráficos; alertas por presupuesto o umbral.
6. **ODS:** ODS 7 (principal) y ODS 9 (complementaria).
7. **A cuántas personas:** sin cifra confirmada; primera validación con 5 a 10 comercios (pendiente).
8. **Impacto:** facilitar registro y comparación; no se garantiza reducción de consumo ni de facturas.
9. **Medición:** 14 casos aprobados, 46 comprobaciones de base de datos, 47 pruebas automatizadas; opiniones de usuarios por medir.
10. **Viabilidad y continuidad:** viable con herramientas gratuitas; futuro: usuarios e inicio de sesión, desactivar medidores, uso sin conexión, control de tarifas, según lo que muestre la validación.

---

## Cierre sugerido

- Verificado: base de datos, aplicación y 14 casos de prueba.
- Pendiente: consulta a comercios y revisión de soluciones existentes.
- Próximo paso: realizar la validación con el instrumento preparado.
