# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Proyecto:** Sistema de gestión y análisis de gastos energéticos para pequeños comercios.

Proyecto académico de la UNIDA Paraguay, asignatura **Base de Datos II**, carrera Ingeniería en Informática. Duración disponible: **6 semanas**. Equipo de 5 estudiantes con orientación docente.

Este archivo es la fuente de verdad para el orquestador (Opus) y para todos los subagentes. Si un subagente encuentra una contradicción con este archivo, se detiene y la reporta al orquestador.

`REQUISITOS.md` (raíz) es el enunciado original y no se edita. La versión detallada y vigente de los requisitos es §4 de este archivo; ante diferencias, prevalece §4. No se crea un `docs/requisitos.md` aparte.

---

## 1. Roles de modelo

| Rol | Modelo | Responsabilidad |
|---|---|---|
| **Orquestador** | Opus (esta sesión) | Crea la estructura del repositorio, toma decisiones de arquitectura, diseña el modelo relacional, define contratos entre módulos, descompone el trabajo, revisa cada entrega y hace la integración final. |
| **Subagentes** | Sonnet (siempre) | Ejecutan el trabajo de implementación, pruebas, documentación y datos de ejemplo. |

Reglas:

- Todo subagente se lanza con la herramienta `Agent` usando `model: "sonnet"`. Opus no hace trabajo mecánico que pueda delegarse.
- Opus escribe directamente solo: estructura inicial, `docs/decisiones/*`, `db/02_tables.sql` (modelo base), contratos y correcciones puntuales de integración.
- Se lanzan en paralelo solo los subagentes con tareas independientes y sin estado compartido (por ejemplo, `bd-agent` y `ui-agent` una vez que el contrato de API existe).
- Ningún subagente modifica un contrato (esquema, endpoints, nombres de procedimientos) sin aprobación del orquestador.

### Prompt mínimo para cada subagente

Cada lanzamiento debe incluir:

1. **Objetivo** en una frase.
2. **Sección de este CLAUDE.md** que debe leer (por ejemplo, "lee §4 y §6").
3. **Archivos permitidos** (solo dentro de su carpeta de trabajo) y archivos prohibidos.
4. **Contrato de entrada y salida** (tablas, endpoints, nombres de procedimientos).
5. **Criterio de aceptación** verificable (comando que debe pasar o archivo que debe existir).
6. **Prohibiciones**: no inventar datos estadísticos, no afirmar ahorros, no modificar `CLAUDE.md`.

Entrega esperada del subagente: lista de archivos creados o modificados, comandos ejecutados con su resultado, pruebas corridas, y un resumen de no más de 10 líneas con pendientes.

---

## 2. Datos generales del proyecto

Entregable final: Prototipo y Aplicación / Software. Los datos del formulario (líneas de investigación, ODS 7 y 9 con sus justificaciones) están en `docs/formulario_proyecto/datos_generales.md`; `doc-agent` los toma de ahí.

### Equipo y responsabilidades

| Integrante | Rol en el proyecto | Workstream (subagente responsable) |
|---|---|---|
| Gabriel López | Coordinación y documentación | `doc-agent` (con revisión del orquestador) |
| William Ortola | Base de datos y consultas SQL | `bd-agent` |
| Víctor Rodas | Diseño de interfaz y reportes | `ui-agent` |
| Facundo Mármol | Desarrollo y pruebas | `backend-agent`, `test-agent` |
| Isaías Rojas | Análisis y documentación | `evidencia-agent`, `doc-agent` |

Los datos personales de los estudiantes (cédula, matrícula) no se copian en el repositorio. Solo nombre y rol.

---

## 3. Problema y solución

**Situación identificada:** los pequeños comercios pueden tener dificultades para organizar sus facturas y lecturas eléctricas, comparar el gasto entre meses y detectar aumentos a tiempo.

**Causas que el sistema ataca:** registro manual disperso de facturas, falta de comparaciones periódicas, planillas no estandarizadas, ausencia de alertas y reportes consolidados.

**Solución propuesta:** aplicación web con base de datos relacional que permite:

1. Registrar establecimientos, medidores, lecturas y facturas.
2. Calcular consumos como diferencia entre lecturas consecutivas.
3. Organizar importes por período (mes).
4. Comparar gastos por período y por establecimiento o sucursal.
5. Controlar presupuestos mensuales y generar alertas cuando se supera un presupuesto o un umbral.
6. Mostrar gráficos comparativos y reportes.

**Flujo de uso:** el usuario registra un establecimiento, su medidor y las lecturas o facturas correspondientes. El sistema calcula las diferencias, agrupa por período, presenta gráficos y genera alertas.

**Elemento diferenciador (validar, no afirmar):** enfoque en control de gasto energético de pequeños comercios, con comparación entre sucursales y presupuestos. La diferenciación debe validarse con usuarios y con una revisión de soluciones existentes. **No se afirma que sea la primera herramienta de este tipo.**

**Viabilidad académica:** utiliza tecnologías accesibles y datos ingresados manualmente. No se compran sensores ni se integran sistemas externos.

---

## 4. Requisitos

### 4.1 Requisitos funcionales

| ID | Requisito | Criterio de aceptación |
|---|---|---|
| RF-01 | Registrar, editar y desactivar comercios y sus establecimientos o sucursales (nombre, sucursal, presupuesto mensual por defecto opcional). | CRUD funcional; todo establecimiento pertenece a un comercio; un comercio o establecimiento inactivo no aparece en nuevos registros pero conserva su historial. |
| RF-02 | Registrar medidores asociados a un establecimiento (código único, descripción, activo). | No se permite un medidor sin establecimiento; código único global. |
| RF-03 | Registrar lecturas de medidor (fecha, valor acumulado en kWh, observación). | No hay dos lecturas con la misma fecha para el mismo medidor. Una lectura menor a la anterior se rechaza salvo que se marque como reinicio de medidor. |
| RF-04 | Registrar facturas (establecimiento, medidor opcional, número, período, fecha de emisión, importe, kWh facturados opcional). | Número de factura único por establecimiento; importe mayor que cero. |
| RF-05 | Calcular consumo entre lecturas consecutivas y costo estimado por período. | Resultado verificable con un caso de prueba manual (ver §8). |
| RF-06 | Agrupar importes y consumos por período (mes). | Totales por mes coinciden con la suma de facturas y lecturas del período. |
| RF-07 | Comparar gasto entre períodos y entre las sucursales (establecimientos) de un mismo comercio. | Vista comparativa con variación absoluta y porcentual. |
| RF-08 | Definir presupuesto mensual por establecimiento y umbral de aumento porcentual respecto del mes anterior. | Valores guardados y editables; umbral por defecto 20 % (`DEFAULT` en el esquema, justificado en ADR-002). |
| RF-09 | Generar alertas cuando el gasto supera el presupuesto o el umbral. | Cada alerta se guarda con establecimiento, período, tipo y fecha de generación; no se duplica para el mismo período y tipo. |
| RF-10 | Mostrar gráficos comparativos (barras para gasto por mes, líneas para consumo). | Gráficos renderizados con datos reales de la base. |
| RF-11 | Generar reportes consolidados exportables (vista imprimible y CSV). | El CSV abre correctamente en una hoja de cálculo. |

### 4.2 Requisitos no funcionales

- **Base de datos:** SQL Server, modelo relacional con integridad referencial (claves primarias, foráneas, `UNIQUE` y `CHECK`).
- **Scripts versionados:** toda la base se crea con scripts SQL numerados en `db/`, ejecutables de forma repetible.
- **Procedimientos almacenados** para cálculos de consumo, agregaciones por período y generación de alertas (la propuesta de impacto tecnológico los menciona).
- **Validaciones** tanto en la base (restricciones) como en la aplicación (mensajes claros al usuario).
- **Tecnologías gratuitas** o disponibles para el equipo. Priorizar herramientas ya conocidas por el equipo.
- **Plazo:** 6 semanas. Si el tiempo aprieta, se priorizan las funciones esenciales (ver §7.2).

### 4.3 Fuera de alcance (no implementar)

- Sensores, medidores inteligentes o integración automática con la distribuidora eléctrica.
- Lectura automática de facturas (OCR) o facturación electrónica.
- Predicciones o modelos de aprendizaje automático.
- Aplicación móvil nativa (la interfaz web debe ser usable en el celular, pero no es una app nativa).
- Multiempresa con facturación, planes o pagos.

Si una función fuera de alcance aparece como sugerencia durante el desarrollo, se registra en `docs/pendientes.md` y no se implementa.

---

## 5. Stack tecnológico

- **Base de datos:** SQL Server (confirmado por la propuesta).
- **Aplicación web:** **pendiente de confirmar con el equipo.** Si no hay confirmación antes de la Fase 0, Opus elige la opción más simple que cumpla RF-01 a RF-11 con tecnologías gratuitas, la registra en `docs/decisiones/ADR-001-stack.md` y sigue. Criterios: que el equipo la conozca, que corra en local, que conecte con SQL Server, que tenga gráficos disponibles.
- **Control de versiones:** no hay repositorio git inicializado. No inicializar ni hacer commits sin pedido explícito del usuario.
- **Secretos:** cadenas de conexión en `.env` (ignorado por git). Nunca en scripts versionados ni en documentación.

---

## 6. Modelo de datos (versión inicial, Opus define)

Entidades mínimas. Los nombres de tablas y columnas son contrato: no se cambian sin aprobación del orquestador.

```
-- PYG no tiene decimales: los importes en guaraníes usan DECIMAL(14,0).
-- Todo campo periodo CHAR(7) lleva CHECK (periodo LIKE '[12][0-9][0-9][0-9]-[01][0-9]')
--   y CHECK (RIGHT(periodo,2) BETWEEN '01' AND '12').

Comercio (id PK, nombre NOT NULL, activo BIT DEFAULT 1)

Establecimiento (id PK, comercio_id FK -> Comercio NOT NULL, nombre, sucursal NULL,
                 presupuesto_mensual DECIMAL(14,0) NULL CHECK > 0,
                 umbral_pct_aumento DECIMAL(5,2) DEFAULT 20 CHECK > 0, activo BIT DEFAULT 1)

Medidor (id PK, establecimiento_id FK -> Establecimiento NOT NULL,
         codigo UNIQUE NOT NULL, descripcion NULL, activo BIT DEFAULT 1)

Lectura (id PK, medidor_id FK -> Medidor NOT NULL, fecha DATE NOT NULL,
         valor_kwh DECIMAL(12,2) NOT NULL CHECK >= 0, es_reinicio BIT DEFAULT 0,
         observacion NULL, UNIQUE(medidor_id, fecha))

Factura (id PK, establecimiento_id FK NOT NULL, medidor_id FK NULL,
         numero NOT NULL, periodo CHAR(7) NOT NULL  -- 'AAAA-MM',
         fecha_emision DATE NOT NULL, importe DECIMAL(14,0) NOT NULL CHECK > 0,
         kwh_facturados DECIMAL(12,2) NULL, UNIQUE(establecimiento_id, numero))

Presupuesto (id PK, establecimiento_id FK NOT NULL, periodo CHAR(7) NOT NULL,
             monto DECIMAL(14,0) NOT NULL CHECK > 0, UNIQUE(establecimiento_id, periodo))

Alerta (id PK, establecimiento_id FK NOT NULL, periodo CHAR(7) NOT NULL,
        tipo VARCHAR(20) CHECK IN ('PRESUPUESTO','UMBRAL'), mensaje NVARCHAR(300),
        generada_en DATETIME2 DEFAULT SYSDATETIME(),
        UNIQUE(establecimiento_id, periodo, tipo))

Usuario (id PK, nombre_usuario UNIQUE, clave_hash, rol CHECK IN ('ADMIN','DUENO'),
         comercio_id FK -> Comercio NULL (obligatorio para DUENO, NULL para ADMIN),
         activo BIT DEFAULT 1, creado_en)   -- ADR-006
```

Acceso por usuario (ADR-006): un ADMIN ve todo y administra usuarios; un DUENO solo ve su comercio y lo que cuelga de él. Toda ruta nueva que reciba ids debe usar los helpers de `app/backend/acceso.py` (404 ante ids de otro comercio, 403 `prohibido` ante acciones del rol).

Notas de diseño:

- El consumo no se guarda: se calcula como diferencia entre lecturas consecutivas de un mismo medidor (procedimiento o vista).
- Un reinicio de medidor (`es_reinicio = 1`) hace que el consumo de esa lectura se calcule como el valor acumulado de la lectura, no como diferencia negativa.
- **Regla de lectura decreciente (RF-03):** un `CHECK` no puede comparar filas, así que se aplica en `sp_registrar_lectura`, que rechaza una lectura menor a la anterior del mismo medidor salvo `es_reinicio = 1`. El backend inserta lecturas **solo** mediante ese procedimiento, nunca con `INSERT` directo.
- El período es texto `AAAA-MM` para simplificar comparaciones y ordenamiento.
- **Presupuesto vigente de un mes:** la fila de `Presupuesto` para ese establecimiento y período; si no existe, `Establecimiento.presupuesto_mensual` (valor por defecto); si ambos son NULL, no se evalúa la alerta de tipo `PRESUPUESTO`.
- Las comparaciones entre sucursales agrupan por `Establecimiento.comercio_id`.
- Los cálculos de alertas se ejecutan por procedimiento almacenado, idempotente, que no duplica alertas.

Artefactos de base de datos en `db/`:

```
db/01_create_database.sql
db/02_tables.sql            (Opus: modelo base; bd-agent: refinamiento)
db/03_constraints_indexes.sql
db/04_views.sql             (vistas de consumo y gasto mensual)
db/05_procedures.sql        (cálculo de consumo, comparación, alertas)
db/06_seed_demo.sql         (datos de demostración ficticios, marcados como tales)
db/07_auditoria.sql         (esquema auditoria, tabla FacturaCambio y trigger tr_Factura_auditoria)
db/diagrama_er.md           (diagrama Mermaid o imagen exportada)
```

---

## Comandos

Crear la base desde cero ejecutando los scripts en orden (requiere `sqlcmd`; `-E` usa autenticación de Windows, `-b` corta ante el primer error, `-f 65001` lee los scripts como UTF-8 para conservar tildes y eñes). Es también el criterio de salida de la Fase 1: debe correr sin error dos veces seguidas. La base se llama `GastosEnergeticos` (instancia por defecto `localhost`).

```bash
for f in db/0*.sql; do sqlcmd -S localhost -E -b -f 65001 -i "$f" || break; done
```

En Git Bash, pasar a `sqlcmd` rutas relativas (`db/...`): con rutas absolutas del tipo `C:/...` falla con un error engañoso sobre `-E` y `-U/-P`.

Backend (Python 3.14 + Flask, entorno virtual en `app/backend/.venv`; configuración en `app/backend/.env`, copiado de `.env.example`, sin contraseñas porque usa autenticación de Windows):

```bash
python -m venv app/backend/.venv && app/backend/.venv/Scripts/python -m pip install -r app/backend/requirements.txt
```

```bash
app/backend/.venv/Scripts/python app/backend/app.py
```

Levanta la API y la interfaz en http://localhost:5000 (`GET /api/salud` comprueba la conexión a la base).

Pruebas de la API (de integración, contra la base real; al empezar recargan `db/06_seed_demo.sql`, así que borran cualquier dato cargado a mano):

```bash
app/backend/.venv/Scripts/python -m pytest tests/api -q
```

Una sola prueba:

```bash
app/backend/.venv/Scripts/python -m pytest "tests/api/test_api.py::test_reporte_csv" -q
```

Verificación de la base (después de los scripts `db/0*.sql`): `sqlcmd -S localhost -E -b -f 65001 -i scripts/verificar_bd.sql`.

Respaldo y restauración (solo SQL Server local; los `.bak` quedan en la carpeta de respaldos de la instancia, fuera del repositorio): `sqlcmd -S localhost -E -b -f 65001 -i scripts/backup_bd.sql`. Para restaurar, la ruta del `.bak` va en la variable de entorno `ARCHIVO` y se ejecuta `scripts/restaurar_bd.sql` (reemplaza la base; detalle en la cabecera del script).

Objetos exigidos por la cátedra en la base: estructuras de control, procedimientos, transacciones, funciones escalares y de tabla (`fn_resumen_mensual`), vistas, esquemas (`dbo`, `auditoria`), trigger (`tr_Factura_auditoria`), cursor (`sp_calcular_alertas_todos`) y backup. No quitar ninguno.

Publicación en internet (Render + Azure SQL, inicio de sesión simple): ver `docs/decisiones/ADR-005-despliegue.md` y la guía `docs/despliegue.md`. En local, el inicio de sesión está desactivado si `app/backend/.env` no define `APP_USUARIO`; las pruebas lo desactivan con `create_app({"LOGIN_REQUERIDO": "0"})`, salvo `tests/api/test_sesion.py`. Todas las pruebas: `app/backend/.venv/Scripts/python -m pytest tests -q`.

---

## 7. Plan de trabajo (6 semanas)

### 7.1 Fases

| Fase | Semana | Responsable | Entregables | Criterio de salida |
|---|---|---|---|---|
| **0. Arquitectura** | 1 | Opus | Estructura de carpetas, `docs/decisiones/ADR-001-stack.md`, `docs/decisiones/ADR-002-umbral.md`, modelo base en `db/02_tables.sql`, contratos de API, matriz de trazabilidad | Opus revisa y el modelo cubre RF-01 a RF-11. |
| **1. Base de datos** | 2 | `bd-agent` | Scripts `db/01` a `db/06` ejecutables en orden | Los scripts corren desde cero sin error en SQL Server, dos veces seguidas. |
| **2. Backend** | 2–3 | `backend-agent` | CRUD de comercios, establecimientos, medidores, lecturas, facturas y presupuestos; endpoints de cálculo y alertas | Endpoints responden según el contrato; pruebas de unidad pasan. |
| **3. Interfaz, reportes y gráficos** | 3–4 | `ui-agent` | Pantallas de registro, tablero de comparación, gráficos, alertas, exportación CSV | Flujo completo registrar → calcular → ver alerta → exportar funciona. |
| **4. Pruebas y validación** | 4–5 | `test-agent`, `evidencia-agent` | Mínimo 10 casos de prueba documentados; instrumento de entrevista o encuesta; resultados de 5 a 10 comercios | Casos ejecutados con resultado registrado; evidencias en `docs/evidencias/`. |
| **5. Cierre** | 5–6 | `doc-agent`, Opus | Documento técnico, manual básico, formulario actualizado (secciones I a XVII del formato UNIDA Workshop 2026.2), diagrama ER, guion de la presentación (diapositivas 1 a 5 del mismo formato) | Opus revisa contra §4 y §10. |

### 7.2 Prioridad si falta tiempo

Se implementa en este orden. Lo que no alcance se documenta como pendiente, no se deja a medio hacer.

1. Registro de establecimientos, medidores, lecturas y facturas (RF-01 a RF-04).
2. Consumo y gasto por período (RF-05, RF-06).
3. Alertas por presupuesto y umbral (RF-08, RF-09).
4. Comparación y gráficos (RF-07, RF-10).
5. Reportes y exportación CSV (RF-11).

El documento de pruebas y la validación con comercios (§8) no se recortan.

### 7.3 Paralelización

- Fase 1 (`bd-agent`) corre primero. La Fase 2 empieza cuando los scripts de tablas y procedimientos existen.
- Fase 3 (`ui-agent`) puede empezar con maquetas y mocks de API mientras la Fase 2 avanza, siempre contra el contrato de §9.
- `doc-agent` puede redactar secciones del formulario desde la Fase 0 (sección I a V) sin esperar la implementación.

---

## 8. Pruebas, validación y evidencias

### 8.1 Pruebas del software

- Mínimo **10 casos de prueba documentados** en `docs/pruebas/casos_de_prueba.md` con: ID, precondición, pasos, resultado esperado, resultado obtenido, estado.
- Cubrir al menos: lectura duplicada rechazada, lectura decreciente rechazada, reinicio de medidor, cálculo de consumo entre dos lecturas, total mensual de facturas, presupuesto superado genera alerta, alerta no duplicada, umbral de aumento, exportación CSV, factura con número repetido rechazada.
- Los valores esperados se calculan a mano en el documento de pruebas, no copiando la salida del sistema.

### 8.2 Validación con usuarios

- Meta: **5 a 10 comercios** entrevistados o encuestados. Si no se logra el acceso, se documenta cuántos se consultaron y el motivo.
- El instrumento (guion de entrevista o encuesta) lo redacta `evidencia-agent` y lo revisa Opus. Las preguntas no deben sugerir la respuesta.
- Los resultados se documentan como percepciones de los participantes. **No son datos estadísticos representativos.**

### 8.3 Medios de verificación

Pueden incluirse: capturas de pantalla, script SQL, diagrama ER, reportes de prueba, documento técnico, manual básico, formularios, listas de asistencia, encuestas, mediciones o demostraciones. Cada artefacto se guarda en `docs/evidencias/` con fecha.

---

## 9. Contratos de API (Opus define en Fase 0)

Base: `/api`. Respuestas JSON. Errores con `{ "error": "codigo", "mensaje": "texto" }`. El contrato detallado (campos, parámetros, códigos HTTP y correspondencia de errores SQL) está en `docs/decisiones/ADR-004-contrato-api.md` y prevalece sobre esta tabla resumen.

| Método | Ruta | Descripción |
|---|---|---|
| GET/POST | `/establecimientos` | Listar y crear |
| GET/PUT/DELETE | `/establecimientos/{id}` | Ver, editar, desactivar (DELETE es baja lógica) |
| GET/POST | `/comercios` | Listar y crear |
| GET/PUT/DELETE | `/comercios/{id}` | Ver, editar, desactivar (DELETE es baja lógica) |
| GET/POST | `/medidores` | Listar (filtro `establecimiento_id`) y crear |
| GET/POST | `/lecturas` | Listar (filtros `medidor_id`, `desde`, `hasta`) y registrar |
| GET/POST | `/facturas` | Listar (filtros `establecimiento_id`, `periodo`) y registrar |
| PUT/DELETE | `/facturas/{id}` | Editar y eliminar (eliminación física; recalcula alertas afectadas) |
| GET/PUT | `/presupuestos` | Definir y consultar presupuesto por período |
| GET | `/analisis/consumo` | Consumo por período y medidor |
| GET | `/analisis/comparar` | Comparación entre períodos o establecimientos |
| POST | `/analisis/alertas/calcular` | Ejecuta el procedimiento de alertas |
| GET | `/alertas` | Listar alertas |
| GET | `/reportes/consolidado` | Reporte consolidado en JSON (vista imprimible) |
| GET | `/reportes/csv` | Exportación CSV |
| GET | `/salud` | Estado de la aplicación y de la conexión a la base |
| GET/POST/DELETE | `/sesion`, GET `/sesion/desafio` | Inicio de sesión con captcha (ADR-005) |
| GET/POST, PUT/DELETE | `/usuarios`, `/usuarios/{id}` | Solo ADMIN (ADR-006) |

Si `ui-agent` o `backend-agent` necesitan un cambio de contrato, lo proponen al orquestador. No lo implementan por su cuenta.

---

## 10. Reglas de redacción y de contenido

- **No inventar datos.** Los datos de demostración en `db/06_seed_demo.sql` son ficticios y así se rotulan.
- **No afirmar estadísticas, ahorros ni reducciones de consumo.** El sistema "facilita" el análisis y "permite observar" patrones. Cualquier impacto ambiental o económico se evalúa con datos de uso y no se presume.
- **No afirmar que es la primera herramienta de su tipo.**
- **Describir la encuesta o entrevista como consulta a una muestra pequeña**, no como estudio representativo.
- **Lenguaje:** español neutro, formal, en tercera persona o forma impersonal. Sin emojis en documentos.
- **Formato de documentos:** Markdown en el repositorio. El formulario final se entrega en el formato que pida la cátedra (si pide Word, se genera a partir de `docs/formulario_proyecto/`).

---

## 11. Estructura del repositorio

Opus crea esta estructura en la Fase 0. Los subagentes solo escriben dentro de su carpeta.

```
/
├─ CLAUDE.md
├─ README.md                       (Opus)
├─ REQUISITOS.md                   (enunciado original; no se edita)
├─ .gitignore                      (Opus; incluye .env; queda listo para cuando se inicialice git)
├─ db/                             (bd-agent)
│  ├─ 01_create_database.sql
│  ├─ 02_tables.sql
│  ├─ 03_constraints_indexes.sql
│  ├─ 04_views.sql
│  ├─ 05_procedures.sql
│  ├─ 06_seed_demo.sql
│  └─ diagrama_er.md
├─ app/
│  ├─ backend/                     (backend-agent)
│  └─ frontend/                    (ui-agent)
├─ tests/                          (test-agent)
├─ docs/
│  ├─ trazabilidad.md              (Opus: RF -> archivo -> prueba)
│  ├─ pendientes.md                (cualquier agente, solo agrega)
│  ├─ decisiones/                  (Opus: ADR-001-stack.md, ADR-00N...)
│  ├─ formulario_proyecto/         (doc-agent: secciones I a XVII; formulario_original_texto.md es la transcripción sin datos personales)
│  ├─ pruebas/casos_de_prueba.md   (test-agent)
│  ├─ evidencias/                  (evidencia-agent)
│  ├─ manual_usuario.md            (doc-agent)
│  └─ documento_tecnico.md         (doc-agent)
└─ scripts/                        (ejecución de db y pruebas)
```

---

## 12. Protocolo del orquestador

Al iniciar una sesión, Opus:

1. Lee este archivo completo y `docs/pendientes.md` si existe.
2. Identifica la fase actual revisando los entregables de §7.1.
3. Actualiza la lista de tareas con una tarea por workstream de la fase.
4. Lanza los subagentes con `model: "sonnet"` según §1.
5. Al recibir cada entrega:
   - Verifica que el criterio de aceptación se cumple (ejecuta el script o revisa el archivo; no confía en el resumen del subagente).
   - Actualiza `docs/trazabilidad.md`.
   - Si falla, lanza un nuevo subagente con el error concreto. No corrige en masa.
6. Al cerrar una fase, deja una nota corta en `docs/pendientes.md` con lo que queda abierto.

Decisiones que Opus toma sin preguntar: nombres de carpetas, convenciones de código, detalles de implementación, orden de scripts, valores por defecto documentados en ADR.

Decisiones que se consultan con el usuario (no se resuelven en silencio): elección final de stack si el equipo tiene una preferencia distinta a la propuesta, cualquier cambio de alcance, cualquier acción que cree o modifique el repositorio git, y cualquier dato personal que deba incluirse en el formulario.

---

## 13. Definición de terminado

El proyecto está terminado cuando:

- [x] Los scripts `db/01` a `db/06` crean la base desde cero y los datos de demostración cargan.
- [x] Los requisitos RF-01 a RF-11 están implementados o marcados como pendientes con motivo en `docs/pendientes.md`.
- [x] `docs/trazabilidad.md` relaciona cada requisito con su archivo y su prueba.
- [x] Hay al menos 10 casos de prueba documentados, con resultado registrado.
- [x] Hay evidencia de validación con 5 a 10 comercios, o motivo documentado de por qué no se alcanzó (`docs/evidencias/2026-11-18_motivo_validacion_no_realizada.md`).
- [x] Están completos (el pase del formulario al Word oficial lo hace el equipo, ver `docs/entrega_y_defensa.md`): documento técnico, manual básico, diagrama ER, script SQL y formulario de proyecto (secciones I a XVII).
- [x] Opus revisó que ninguna afirmación del documento supere lo que el sistema y las evidencias respaldan (§10).
- [x] No hay credenciales ni datos personales de los estudiantes en el repositorio.
