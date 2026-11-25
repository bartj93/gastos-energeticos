# Guía de demostración del prototipo

**Duración objetivo:** 5 a 8 minutos. **Pantallas:** Tablero, Facturas, Alertas, Comparar, Reportes.
**Cuándo se usa:** sección D del guion de entrevista, o antes de la parte B de la encuesta.

## Preparación (antes de la visita)

1. La base de datos con los **datos de demostración ficticios** (`db/06_seed_demo.sql`) debe estar cargada y la aplicación abierta en el navegador, en la pantalla Tablero. En esos datos, el importe de cada factura se calcula como kWh x tarifa residencial de la ANDE del rango de consumo (tarifa informada por el equipo; supuesto de la demostración, no la tarifa oficial vigente).
2. Comprobar en la pantalla Facturas que el período de la tarea T1 (propuesto: **2026-11**) no tenga facturas del establecimiento "Demo A - Casa Central". Si ya tiene, usar otro período libre y adaptar los valores.
3. Tener lista la factura de ejemplo de T1 (escrita en una tarjeta, no una factura real):

| Dato | Valor de ejemplo (ficticio) |
|---|---|
| Establecimiento | Demo A - Casa Central |
| Número | DEMO-9001 |
| Período | 2026-11 |
| Fecha de emisión | 2026-11-05 |
| Importe | 1.500.000 Gs. |
| kWh facturados | 1.100 |

   Verificado por el equipo contra `db/06_seed_demo.sql` (2026-11-17; cifras de octubre y de las alertas recalculadas el 2026-11-24 con el seed de importes por tarifa): "Demo A - Casa Central" no tiene facturas ni fila de presupuesto en 2026-11, así que rige el presupuesto por defecto de 1.200.000 Gs. Con esta factura, al calcular las alertas de 2026-11 aparecen **dos** alertas: PRESUPUESTO (1.500.000 > 1.200.000) y UMBRAL (respecto de octubre, 1.179.797 Gs.: 320.203 / 1.179.797 × 100 = 27,14 % > 20 %). En T2 cualquiera de las dos cuenta como encontrada.
4. Terminada cada entrevista, el responsable técnico repone los datos de demostración para el siguiente participante, de modo que todos vean el mismo punto de partida. Desde la raíz del proyecto: `sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql` (borra lo cargado en la entrevista y recarga los datos ficticios). No ejecutar las pruebas automáticas (`pytest`) durante las entrevistas: también recargan los datos.
5. Con cronómetro o reloj a la vista, sin avisar al participante.

## Mensaje inicial (leer)

> "Los datos que va a ver son inventados: comercios y facturas de prueba. No estamos evaluando a usted, estamos probando el programa. Si algo no se entiende, nos sirve saberlo. Puede pensar en voz alta."

## Reglas durante la demostración

- Mostrar solo lo necesario para ubicarse. **No explicar** el significado de cada elemento antes de que el participante lo intente.
- Si el participante pregunta "¿qué hago?", responder: "¿Qué cree que habría que hacer?". Solo dar ayuda tras unos 30 segundos de bloqueo, y anotar que hubo ayuda.
- No defender ni justificar el diseño. No corregir.
- Anotar: dónde duda, qué pregunta, qué comentarios hace, qué mira primero.

## Recorrido

### Paso 1. Tablero (aprox. 1 minuto, el entrevistador conduce)

- Mostrar el Tablero y preguntar: **"¿Qué ve en esta pantalla?"**
- No señalar nada. Dejar que el participante describa lo que interpreta (gráficos de gasto por mes, consumo, resumen).
- **Observar:** qué elemento mira primero; si interpreta bien los gráficos de barras (gasto) y de líneas (consumo); si pregunta por unidades (Gs., kWh).

### Paso 2. Tarea T1: registrar una factura (aprox. 2 minutos, el participante la hace solo)

- Entregar la tarjeta con los datos y decir: **"Registre esta factura de ejemplo."**
- Pantalla esperada: Facturas, sección "Nueva factura", botón "Registrar factura".
- **Observar:** si encuentra la pantalla sin ayuda; si entiende los campos (período, número, importe); errores de tipeo; si lee el mensaje de confirmación o de error; si duda con el formato de período o de importe.
- **Criterio de éxito:**
  - Completó: la factura quedó registrada sin intervención del entrevistador.
  - Completó con ayuda: se necesitó una indicación (anotar cuál).
  - No completó: abandonó o no logró registrar la factura.

### Paso 3. Tarea T2: encontrar una alerta (aprox. 1,5 minutos)

- Decir: **"Indique si el programa le avisa de algo sobre el gasto de ese mes."**
- Pantalla esperada: Alertas; elegir el período y usar "Calcular alertas del período"; leer la lista "Alertas registradas".
- **Observar:** si descubre que debe calcular las alertas; si entiende el texto de la alerta ("Presupuesto superado" o "Aumento sobre el umbral"); si pregunta de dónde sale el monto de referencia.
- **Criterio de éxito:**
  - Completó: llegó a la alerta del período y explicó con sus palabras de qué trata.
  - Completó con ayuda: necesitó indicación para calcular o ubicar la alerta.
  - No completó: no encontró la alerta o no pudo explicarla.

### Paso 4. Tarea T3: comparar sucursales (aprox. 1,5 minutos)

- Decir: **"El Comercio Demo A tiene dos sucursales. Indique cuál gastó más en el último mes y cuánto más."**
- Pantalla esperada: Comparar, modo de sucursales del mismo comercio, con la columna de variación.
- **Observar:** si encuentra la opción de comparar sucursales; si lee la variación absoluta y el porcentaje; si confunde una con la otra; qué comenta del gráfico.
- **Criterio de éxito:**
  - Completó: identificó la sucursal y la diferencia correctamente (el entrevistador verifica contra la pantalla).
  - Completó con ayuda: necesitó indicación para llegar a la comparación o interpretarla.
  - No completó: no llegó a una respuesta o fue incorrecta.

### Paso 5. Tarea T4: obtener el reporte (aprox. 1 minuto)

- Decir: **"Obtenga un reporte para llevarse los datos fuera del programa."**
- Pantalla esperada: Reportes; "Descargar CSV" o "Imprimir".
- **Observar:** si elige CSV, impresión o ambos; si sabe qué hacer con el archivo; si el archivo se abre (si hay una planilla de cálculo disponible, abrirlo y observar si los acentos y números se ven bien).
- **Criterio de éxito:**
  - Completó: obtuvo el archivo CSV o la vista de impresión.
  - Completó con ayuda: necesitó indicación.
  - No completó: no logró obtenerlo.

## Resumen de tareas y tiempos

| Tarea | Qué hace el participante | Tiempo aprox. | Resultado a registrar |
|---|---|---|---|
| T1 | Registrar una factura de ejemplo | 2 min | Completó / con ayuda / no completó; tiempo real; errores |
| T2 | Encontrar y explicar la alerta del mes | 1,5 min | ídem |
| T3 | Indicar qué sucursal gastó más y cuánto más | 1,5 min | ídem |
| T4 | Obtener un reporte | 1 min | ídem |

El tiempo real se mide desde que se da la consigna hasta que el participante termina o se detiene. Si una tarea supera los 3 minutos, se la da por interrumpida ("no completó") y se continúa.

## Cierre de la demostración

Decir: "Eso es todo lo que queríamos mostrarle. Ahora le haré algunas preguntas sobre lo que vio." Pasar a la sección E del guion (pregunta 14).

## Qué no hacer

- No mostrar funciones que el participante no pidió ni que estén fuera del recorrido.
- No usar facturas ni datos reales del comercio. Si el participante quiere mostrar una factura propia, ver reglas en `consentimiento_informado.md`.
- No afirmar que el programa ahorra, reduce consumo o detecta todos los problemas.
