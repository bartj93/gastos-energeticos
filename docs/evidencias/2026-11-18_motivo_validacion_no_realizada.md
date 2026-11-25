# Validación con comercios: motivo por el que no se realizó

Fecha: 2026-11-18

## Meta prevista

El plan de pruebas y validación y la meta 7.3 del formulario preveían consultar a **5 a 10 pequeños comercios** mediante entrevista o encuesta, con fecha límite 13/11/2026.

## Situación

- Comercios consultados: **0 de 5 a 10**.
- Instrumento preparado y revisado: guion de entrevista, encuesta, guía de demostración y consentimiento informado (`docs/evidencias/instrumento/`).
- No existen registros de participantes ni resultados.

## Motivo

El equipo decidió no realizar la consulta porque el tiempo disponible dentro del plazo de 6 semanas del proyecto no alcanza para contactar a los comercios, aplicar el instrumento y consolidar los resultados antes de la entrega. El tiempo restante se destina a cerrar la documentación y preparar la defensa.

## Qué se presenta en su lugar

- El prototipo se demuestra con los **datos de demostración ficticios** de `db/06_seed_demo.sql` (Comercio Demo A y Comercio Demo B), rotulados como tales.
- La verificación del software se respalda con los casos de prueba (`docs/pruebas/casos_de_prueba.md`), las pruebas automatizadas (`tests/`) y las comprobaciones de la base (`scripts/verificar_bd.sql`).

## Consecuencias para el proyecto

- La necesidad de los comercios sigue siendo una **hipótesis no validada**. No se afirma que los comercios tengan el problema descrito ni que la herramienta les resulte útil.
- El elemento diferenciador (§3) tampoco está validado con usuarios.
- Los datos de demostración no son datos de comercios reales y no se presentan como evidencia de uso.

## Continuidad

Los instrumentos de `docs/evidencias/instrumento/` quedan listos para aplicarse en una etapa posterior, siguiendo el procedimiento de `docs/evidencias/README.md`.
