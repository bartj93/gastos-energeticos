# Manual básico de usuario

**Sistema de gestión y análisis de gastos energéticos para pequeños comercios**

Este manual está dirigido a la persona que administra un pequeño comercio y registra sus facturas de electricidad y lecturas de medidor. No se necesitan conocimientos técnicos.

Los ejemplos de este manual usan datos de demostración ficticios; en ellos, el importe de cada factura se calcula como kWh x tarifa residencial de la ANDE del rango de consumo (tarifa informada por el equipo; supuesto de la demostración, no la tarifa oficial vigente).

---

## 1. Qué permite hacer el sistema

El sistema facilita llevar en un solo lugar la información de la electricidad de su comercio. Permite:

- Registrar su comercio, sus locales o sucursales y los medidores de cada uno.
- Anotar las lecturas del medidor y las facturas de electricidad.
- Observar cuánto se gastó y cuánta energía se consumió en cada mes.
- Comparar un mes con otro, o comparar las sucursales de un mismo comercio.
- Definir un presupuesto y recibir una alerta cuando el gasto lo supera o sube mucho respecto del mes anterior.
- Ver gráficos y obtener un reporte para imprimir o descargar en formato CSV (se abre en una hoja de cálculo).

El sistema no mide la electricidad por sí mismo ni se conecta con la empresa distribuidora: todos los datos los ingresa usted. Sus resultados sirven para observar tendencias y no garantizan ningún ahorro.

---

## 2. Cómo abrir la aplicación

1. Pida al responsable técnico que ponga en marcha la aplicación (ver el cuadro al final de esta sección).
2. Abra un navegador de internet (por ejemplo, Chrome, Edge o Firefox).
3. Escriba la dirección `http://localhost:5000` y presione Entrar.

Se muestra el menú superior con las pantallas: Inicio, Tablero, Comercios, Medidores, Lecturas, Facturas, Presupuestos, Comparar, Alertas y Reportes. En un celular o pantalla pequeña el menú se abre con el botón "Menú".

Los gráficos no requieren conexión a internet: la biblioteca Chart.js se incluye en la aplicación. Solo la versión publicada en internet necesita conexión.

> [Captura sugerida: pantalla Tablero recién abierta, con el menú superior visible]

**Para el responsable técnico**

Requisitos: SQL Server, `sqlcmd`, ODBC Driver 18 for SQL Server y Python 3.14. Desde la carpeta del proyecto:

```bash
for f in db/0*.sql; do sqlcmd -S localhost -E -b -f 65001 -i "$f" || break; done
python -m venv app/backend/.venv && app/backend/.venv/Scripts/python -m pip install -r app/backend/requirements.txt
app/backend/.venv/Scripts/python app/backend/app.py
```

La primera línea crea la base de datos (incluye datos de demostración ficticios; los scripts borran los datos existentes de las tablas, por lo que no deben ejecutarse de nuevo sobre datos reales). La segunda instala lo necesario, y la tercera inicia la aplicación en http://localhost:5000. Antes de iniciar, se debe copiar `app/backend/.env.example` como `app/backend/.env`. Más detalles en `docs/documento_tecnico.md`, sección 8.

---

### Inicio de sesión con código de verificación (solo versión publicada)

En la versión publicada en internet, la pantalla de ingreso pide usuario, contraseña y un código de verificación. En la ejecución local no se pide nada de esto.

1. Escriba el usuario y la contraseña.
2. Debajo de la contraseña se muestra una imagen con cinco dígitos. Escriba esos cinco dígitos en el campo "Código de verificación".
3. Presione para ingresar.

Si no logra leer los dígitos, presione el botón "Otro código" y se mostrará una imagen nueva. El código vence a los 5 minutos y sirve para un solo intento: si venció, o si se equivocó en cualquier dato, el sistema muestra un mensaje, vacía el campo del código y carga una imagen nueva; escriba el código de la nueva imagen. Tras varios intentos fallidos seguidos (5 por minuto) el sistema pide esperar un minuto. Esta verificación no tiene alternativa en audio ni en texto; una persona que no pueda leer la imagen debe pedir ayuda al responsable técnico.

## 3. Cómo usar cada pantalla

El orden recomendado de uso es: primero registrar el comercio y sus establecimientos, luego los medidores, y después las lecturas y facturas. Los presupuestos, las comparaciones, las alertas y los reportes se usan una vez cargados los datos.

Cuando un dato no es válido, la aplicación muestra un mensaje en rojo sobre el formulario; la información no se guarda hasta corregirlo.

### 3.0 Inicio

**Para qué sirve:** ofrecer un resumen general y accesos directos a las demás pantallas. Es la primera pantalla que se muestra al entrar a la aplicación.

> [Captura sugerida: pantalla Inicio con el panel de bienvenida, las tarjetas de resumen y los accesos rápidos]

**Qué muestra**

- Un panel de bienvenida con dos botones: "Registrar una factura" y "Ver el tablero".
- Un resumen general: gasto facturado en el último período con facturas (suma de todos los comercios), cantidad de comercios, establecimientos y medidores activos, y alertas del último período con alertas.
- Las cinco alertas más recientes, con un enlace para ver todas.
- Accesos rápidos a las pantallas de registro y de análisis, y una guía breve "Cómo empezar".

Un guion ("—") indica que todavía no hay datos para ese valor. También se puede volver a Inicio con la opción "Inicio" del menú o con el nombre de la aplicación en la barra superior.

### 3.1 Comercios y establecimientos

**Para qué sirve:** registrar el comercio (el negocio) y sus establecimientos (cada local o sucursal). Todo establecimiento pertenece a un comercio.

> [Captura sugerida: pantalla Comercios, formulario de establecimiento completo]

**Crear un comercio**

1. Entre a **Comercios**.
2. En el cuadro "Comercio", escriba el **Nombre del comercio**.
3. Presione **Crear comercio**.

**Crear un establecimiento**

1. En el cuadro "Establecimiento o sucursal", elija el **Comercio**.
2. Escriba el **Nombre del establecimiento**.
3. Si lo desea, complete los demás campos (ver la tabla).
4. Presione **Crear establecimiento**.

| Campo | Qué significa |
|---|---|
| Nombre del establecimiento | Nombre con el que lo reconocerá (obligatorio). |
| Sucursal (opcional) | Nombre de la sucursal o del local. |
| Presupuesto mensual por defecto, en Gs. (opcional) | Monto que se usa como presupuesto en los meses en que no haya definido uno específico. |
| Umbral de aumento (%) | Porcentaje de aumento del gasto, respecto del mes anterior, a partir del cual se genera una alerta. Viene con el valor 20. |

**Editar:** presione **Editar** junto al comercio o establecimiento, cambie los datos y presione **Guardar cambios** (o **Cancelar edición**). Al editar un establecimiento no se puede cambiar el comercio al que pertenece.

**Dar de baja y reactivar:** presione **Dar de baja**; la aplicación pide confirmación ("Conservará su historial pero no aparecerá en nuevos registros"). Un comercio o establecimiento dado de baja no desaparece: conserva todo su historial, pero ya no se puede elegir para registrar facturas, presupuestos o lecturas nuevas. Para verlos marque **Mostrar inactivos**; allí puede presionar **Reactivar**. Dar de baja un comercio no da de baja automáticamente sus establecimientos.

**Mensajes frecuentes**

| Mensaje | Qué hacer |
|---|---|
| El campo "Nombre del comercio" es obligatorio. | Escriba el nombre antes de guardar. |
| El campo "Comercio" es obligatorio. | Cree primero un comercio y elíjalo en la lista. |
| El presupuesto debe ser un número entero mayor que cero (sin decimales). | Escriba solo cifras, por ejemplo 1200000. |
| El umbral debe ser un número mayor que cero. | Escriba un porcentaje mayor que cero, por ejemplo 20. |
| El comercio indicado está inactivo. | Reactive el comercio o elija otro. |

### 3.2 Medidores

**Para qué sirve:** registrar los medidores eléctricos de cada establecimiento. Cada medidor pertenece a un establecimiento y su código no puede repetirse en todo el sistema.

> [Captura sugerida: pantalla Medidores, formulario "Nuevo medidor" y listado]

**Pasos**

1. Entre a **Medidores**.
2. Elija el **Establecimiento**.
3. Escriba el **Código** del medidor (el que figura en el equipo o en la factura).
4. Si lo desea, escriba una **Descripción** (por ejemplo, "medidor del depósito").
5. Presione **Crear medidor**.

El listado inferior puede filtrarse por establecimiento y muestra el estado de cada medidor.

| Mensaje | Qué hacer |
|---|---|
| Ya existe un medidor con ese código. | El código debe ser único; revise si el medidor ya fue cargado o use otro código. |
| El campo "Código del medidor" es obligatorio. | Escriba el código. |
| El establecimiento indicado está inactivo. | Elija un establecimiento activo o reactívelo. |

Desde la aplicación no es posible dar de baja un medidor; si fuera necesario, debe hacerlo el responsable técnico.

### 3.3 Lecturas

**Para qué sirve:** anotar el número que muestra el medidor en una fecha. A partir de dos lecturas consecutivas, el sistema calcula cuánta energía se consumió entre ellas.

> [Captura sugerida: pantalla Lecturas, historial de un medidor con la columna "Consumo calculado"]

**Pasos**

1. Entre a **Lecturas**.
2. Elija el **Medidor**; se muestra su historial.
3. En "Nueva lectura", elija la **Fecha de la lectura**.
4. Escriba el **Valor acumulado (kWh)**: el número que muestra el medidor, no el consumo del mes.
5. Si corresponde, marque **Reinicio de medidor** (ver más abajo).
6. Si lo desea, escriba una **Observación**.
7. Presione **Registrar lectura**.

**Reglas importantes**

- No puede haber dos lecturas del mismo medidor en la misma fecha.
- El valor de una lectura no puede ser menor que el de la lectura anterior del medidor.
- Marque **Reinicio de medidor** solamente si el medidor volvió a cero o fue reemplazado por otro. En ese caso el consumo de esa lectura es su propio valor.
- La primera lectura de un medidor no tiene consumo calculado ("primera lectura"), porque no hay una lectura anterior con la cual compararla.

**Mensajes frecuentes**

| Mensaje | Qué hacer |
|---|---|
| El valor es menor que la lectura anterior del medidor. Si el medidor fue reiniciado o reemplazado, marque la lectura como reinicio. | Revise el número ingresado. Si es correcto porque el medidor se reinició o se cambió, marque "Reinicio de medidor" y registre nuevamente. |
| Ya existe una lectura registrada para ese medidor en esa fecha. | Ya cargó una lectura ese día; revise el historial o elija otra fecha. |
| El valor es mayor que la lectura posterior ya registrada para este medidor. | Está cargando una lectura de una fecha anterior con un valor mayor que otra lectura posterior ya cargada. Revise la fecha y el valor. |
| El medidor indicado no existe o está inactivo. | Elija otro medidor. |
| El medidor pertenece a un establecimiento inactivo y no admite nuevas lecturas. | Reactive el establecimiento en la pantalla Comercios. |
| El valor acumulado debe ser un número mayor o igual a cero. | Escriba solo cifras. |

### 3.4 Facturas

**Para qué sirve:** registrar las facturas de electricidad. Con ellas el sistema calcula el gasto de cada mes.

> [Captura sugerida: pantalla Facturas, formulario "Nueva factura" completo]

**Pasos**

1. Entre a **Facturas**.
2. Elija el **Establecimiento**.
3. Si la factura corresponde a un medidor en particular, elíjalo en **Medidor (opcional)**; solo se ofrecen los medidores de ese establecimiento. Puede dejarlo sin asociar.
4. Escriba el **Número de factura**.
5. Elija el **Período facturado** (mes y año al que corresponde el gasto) y la **Fecha de emisión**.
6. Escriba el **Importe (Gs.)**: un número entero mayor que cero, sin decimales.
7. Si la factura lo informa, escriba los **kWh facturados (opcional)**.
8. Presione **Registrar factura**.

El listado inferior puede filtrarse por establecimiento y por período, y muestra el total del filtro elegido.

**Editar o eliminar una factura:** en el listado, cada factura tiene los botones **Editar** y **Eliminar**. **Editar** carga sus datos en el formulario superior (el establecimiento no se puede cambiar); corrija lo necesario y presione **Guardar cambios**, o **Cancelar edición** para descartar. **Eliminar** pide confirmación y borra la factura de forma definitiva. Las facturas de un establecimiento dado de baja no se pueden editar ni eliminar. Si el mes de la factura (o el mes siguiente) ya tenía alertas calculadas, el sistema las vuelve a calcular con los datos corregidos y lo indica en el aviso.

Una misma factura no puede cargarse dos veces en el mismo establecimiento (el número no puede repetirse). Sí puede haber más de una factura en el mismo mes; el sistema las suma.

| Mensaje | Qué hacer |
|---|---|
| Ya existe una factura con ese número en este establecimiento. | Revise si la factura ya fue cargada; si es otra, verifique el número. |
| El importe debe ser un número entero mayor que cero, en guaraníes y sin decimales. | Escriba solo cifras, por ejemplo 1179797. |
| Los kWh facturados deben ser un número mayor o igual a cero. | Corrija el valor o déjelo vacío. |
| El medidor indicado no pertenece al establecimiento de la factura. | Elija un medidor del mismo establecimiento o ninguno. |
| El establecimiento indicado está inactivo y no admite nuevos registros. | Reactive el establecimiento o elija otro. |

### 3.5 Presupuestos

**Para qué sirve:** definir cuánto desea gastar en electricidad, ya sea un valor base para todos los meses de un establecimiento o un monto para un mes en particular. Si el gasto supera ese monto, la pantalla Alertas lo señala.

> [Captura sugerida: pantalla Presupuestos, con el mensaje de "Presupuesto vigente" y la lista de períodos]

**Presupuesto base del establecimiento**

La sección "Presupuesto base del establecimiento" permite definir el monto que se usa en todos los meses que no tengan un presupuesto propio.

1. Entre a **Presupuestos** y elija el **Establecimiento**.
2. En "Presupuesto base del establecimiento" se muestra el valor actual o "Sin presupuesto base".
3. Escriba el monto (número entero mayor que cero, en guaraníes) y presione **Guardar presupuesto base**.
4. Para dejar el establecimiento sin presupuesto base, presione **Quitar presupuesto base**.

**Presupuesto de un mes en particular**

1. En **Presupuestos**, elija el **Establecimiento** y el **Período**.
2. La pantalla indica el presupuesto vigente de ese mes y de dónde proviene.
3. Escriba el **Monto del presupuesto (Gs.)** (número entero mayor que cero).
4. Presione **Guardar presupuesto**. Si ya existía un monto para ese mes, se reemplaza.

**Cómo se elige el presupuesto de un mes:** si definió un presupuesto para ese mes, se usa ese. Si no, se usa el "presupuesto mensual por defecto" del establecimiento. Si no hay ninguno de los dos, se muestra "sin presupuesto definido" y no se genera la alerta de presupuesto para ese mes.

| Mensaje | Qué hacer |
|---|---|
| El monto debe ser un número entero mayor que cero, en guaraníes. | Escriba solo cifras. |
| El establecimiento indicado está inactivo y no admite nuevos registros. | Reactive el establecimiento o elija otro. |

### 3.6 Tablero

**Para qué sirve:** observar de un vistazo cómo evolucionan el gasto y el consumo de un establecimiento.

> [Captura sugerida: pantalla Tablero con tarjetas, gráfico de barras y gráfico de líneas]

**Pasos**

1. Entre a **Tablero**.
2. Elija el comercio y el establecimiento.
3. De manera opcional, indique **Desde** y **Hasta** (períodos) y presione **Actualizar**. Si no los indica, se muestran los últimos seis meses con datos.

**Qué muestra**

- Cuatro tarjetas: gasto del último período, variación respecto del mes anterior, presupuesto vigente y cantidad de alertas.
- Un gráfico de barras con el gasto por mes y un gráfico de líneas con dos series: el consumo medido por lecturas (línea continua) y los kWh informados en las facturas (línea punteada).
- Una tabla con el detalle: gasto, consumo y costo estimado de cada mes.

El consumo medido de un mes se calcula como la diferencia entre una lectura del medidor de ese mes y la lectura anterior. Si un mes tiene facturas pero todavía no tiene esa lectura, el gasto aparece y el consumo medido no; la pantalla lo indica con una nota. Para completarlo, registre la lectura del mes en **Lecturas**.

Un guion ("—") indica que no hay dato disponible (por ejemplo, el consumo de un mes sin lecturas).

### 3.7 Comparar

**Para qué sirve:** comparar el gasto entre dos meses de un establecimiento, o entre las sucursales de un comercio.

> [Captura sugerida: pantalla Comparar, pestaña "Entre sucursales" con tabla y gráfico]

**Comparar dos meses**

1. Entre a **Comparar** y deje elegida la opción **Entre períodos**.
2. Elija el **Establecimiento**, el **Período A (base)** y el **Período B (comparado)**.
3. Presione **Comparar**.

Se muestran el gasto y el consumo de cada mes, la variación absoluta (diferencia en guaraníes o kWh) y la variación porcentual respecto del Período A. Si el Período A no tiene gasto, no hay base de comparación y la variación porcentual se muestra con un guion.

**Comparar sucursales**

1. Elija la opción **Entre sucursales**.
2. Elija el **Comercio** y el **Período**.
3. Presione **Comparar**.

Se muestra, para cada sucursal activa, el gasto del período, el gasto del mes anterior, las variaciones y el consumo, junto con un gráfico de barras.

### 3.8 Alertas

**Para qué sirve:** ver los avisos generados cuando el gasto supera el presupuesto o aumenta más de lo definido.

> [Captura sugerida: pantalla Alertas, con una alerta de cada tipo en la lista]

**Dos tipos de alerta**

- **Presupuesto superado:** el gasto de un mes es mayor que el presupuesto vigente de ese mes.
- **Aumento sobre el umbral:** el gasto de un mes es mayor que el del mes anterior en un porcentaje superior al umbral del establecimiento (20 % si no lo cambió). Para que se evalúe, el mes anterior debe tener gasto registrado. Si el aumento es exactamente igual al umbral, no se genera alerta.

**Generar alertas**

1. Entre a **Alertas**.
2. Elija el **Período** (obligatorio para calcular). De manera opcional, elija un comercio y un establecimiento; si no elige establecimiento, se calculan todos los establecimientos activos.
3. Presione **Calcular alertas del período**.
4. La pantalla informa cuántas alertas nuevas se generaron.

Las alertas no se generan solas: se calculan cuando usted presiona el botón. Conviene hacerlo después de cargar las facturas del mes. Cada alerta se guarda una sola vez por establecimiento, período y tipo; si vuelve a calcular, no se duplican.

El mismo campo de período se usa para filtrar la lista de alertas y para calcular; si no indica período, la lista muestra todas.

| Mensaje | Qué hacer |
|---|---|
| Elija el período para el que se calcularán las alertas. | Seleccione el mes antes de presionar el botón. |
| Cálculo terminado ... 0 alertas nuevas. Si ya existían, no se duplican. | No hay alertas nuevas: no se superó ningún límite, o ya se habían generado antes. |

### 3.9 Reportes

**Para qué sirve:** obtener un cuadro consolidado por comercio, establecimiento y mes, para imprimir o descargar.

> [Captura sugerida: pantalla Reportes, tabla del reporte generado]

**Pasos**

1. Entre a **Reportes**.
2. Elija **Desde** y **Hasta** (períodos). De manera opcional, elija un comercio.
3. Presione **Generar reporte** para ver la tabla en pantalla.
4. Para imprimir, presione **Imprimir** (disponible cuando hay datos).
5. Para descargar, presione **Descargar CSV**. El archivo se abre en una hoja de cálculo.

El reporte incluye, por mes: gasto, consumo, costo estimado, presupuesto vigente y cantidad de alertas.

| Mensaje | Qué hacer |
|---|---|
| El período "Desde" no puede ser posterior a "Hasta". | Corrija el rango. |
| El campo "Desde" es obligatorio. / El campo "Hasta" es obligatorio. | Elija ambos meses. |
| No hay datos en el rango elegido. | Amplíe el rango o revise que haya facturas o lecturas cargadas. |

### 3.10 Usuarios (solo administrador)

**Para qué sirve:** crear las cuentas de las personas que usarán el sistema y limitar a cada dueño a los datos de su comercio. Esta pantalla solo aparece en el menú para el administrador.

**Roles**

| Rol | Qué ve y qué puede hacer |
|---|---|
| Administrador | Ve y administra todos los comercios y crea o modifica usuarios. |
| Dueño | Está asociado a un comercio. Solo ve ese comercio y sus establecimientos, medidores, lecturas, facturas, presupuestos, alertas, comparaciones y reportes. No ve la pantalla Usuarios, no puede crear comercios ni desactivar el suyo; en Comercios puede editar su comercio y administrar sus establecimientos. |

**Crear un usuario dueño**

1. Inicie sesión como administrador y entre a **Usuarios**.
2. Escriba el **Nombre de usuario** (mínimo 3 caracteres) y la **Contraseña** (mínimo 8 caracteres).
3. En **Rol** elija Dueño y en el campo de comercio elija el comercio al que pertenece.
4. Presione **Crear usuario**. Entregue la contraseña a la persona por un medio seguro.

**Cambiar la contraseña o el comercio:** en la lista, presione **Editar** junto al usuario, escriba la nueva contraseña (si se deja vacía, no cambia) o cambie los demás datos, y presione **Guardar cambios**. Si cambia el rol a Administrador, el usuario deja de estar asociado a un comercio.

**Desactivar o reactivar:** presione **Desactivar** junto al usuario (se pide confirmación); pierde el acceso, pero se conserva su registro. Para devolverle el acceso, presione **Activar**. Un administrador no puede desactivarse ni quitarse el rol a sí mismo. Si se desactiva el comercio de un dueño, este también pierde el acceso.

**Qué ve un dueño:** al iniciar sesión, la barra superior muestra su nombre de usuario y el de su comercio (por ejemplo, "usuario · Comercio Demo A"). Si intenta abrir una pantalla que no le corresponde, vuelve a Inicio. Los datos de otros comercios no aparecen en ninguna pantalla.

| Mensaje | Qué hacer |
|---|---|
| Ya existe un usuario con ese nombre. | Elija otro nombre de usuario. |
| La contraseña debe tener al menos 8 caracteres. | Escriba una contraseña más larga. |

Limitaciones: un usuario no puede cambiar su propia contraseña ni recuperarla; debe pedirlo al administrador. El administrador definido en la configuración del servidor no aparece en la lista de usuarios.

---

## 4. Conceptos explicados en lenguaje simple

**Consumo calculado.** Es la energía usada entre dos lecturas seguidas del mismo medidor. Se obtiene restando la lectura anterior a la nueva. Por ejemplo, si el medidor marcaba 10.000 kWh el 2 de abril y 11.996 kWh el 2 de mayo, el consumo es 1.996 kWh. Ese consumo se asigna al mes de la lectura más reciente (mayo, en el ejemplo). Si el establecimiento tiene más de un medidor, el consumo del mes es la suma de todos.

**Costo estimado.** Es un cálculo aproximado de cuánto costaría la energía consumida, usando el precio por kWh de la última factura que informa kWh. Sirve para observar tendencias y no reemplaza el importe de la factura. Si no hay ninguna factura que informe kWh, el costo estimado no se muestra.

**Gasto.** Es la suma de los importes de las facturas del mes.

**Presupuesto por defecto y presupuesto del mes.** El presupuesto por defecto se define al crear o editar el establecimiento y vale para todos los meses. El presupuesto del mes se define en la pantalla Presupuestos y, si existe, tiene prioridad sobre el de defecto.

**Alerta de umbral.** Avisa cuando el gasto sube más de cierto porcentaje respecto del mes anterior. Por defecto el porcentaje es 20 %; puede cambiarse para cada establecimiento. Por ejemplo, con el 20 %, si el mes anterior se gastó 640.200 Gs. y este mes 800.032 Gs., el aumento es del 24,97 % y se genera la alerta; si hubiera sido de 700.000 Gs. (9,34 %), no. El valor de 20 % es un punto de partida y cada comercio puede ajustarlo según su actividad.

**Dar de baja un establecimiento.** Es una baja lógica: el establecimiento deja de aparecer al elegir dónde registrar datos nuevos, pero sus facturas, lecturas y alertas anteriores se conservan y pueden consultarse. Puede reactivarse en cualquier momento desde "Mostrar inactivos".

---

## 5. Preguntas frecuentes

**1. ¿Por qué no me deja registrar una lectura menor que la anterior?**
El valor de un medidor solo aumenta con el uso. Si el número es menor, probablemente hubo un error de digitación. Si el medidor se reinició o fue cambiado por otro, marque "Reinicio de medidor" al registrar la lectura.

**2. ¿Puedo cargar dos facturas del mismo mes?**
Sí. El sistema suma los importes de todas las facturas del mes. Lo que no se permite es repetir el mismo número de factura en un mismo establecimiento.

**3. ¿Por qué no aparece una alerta si el gasto subió?**
Una alerta de umbral solo se genera si el aumento es mayor que el porcentaje definido y si el mes anterior tiene gasto registrado. Una alerta de presupuesto necesita que haya un presupuesto vigente para ese mes. Además, las alertas se calculan al presionar "Calcular alertas del período" en la pantalla Alertas.

**4. ¿Qué pasa si calculo las alertas dos veces?**
No se duplican: cada alerta se guarda una sola vez por establecimiento, mes y tipo.

**5. ¿Qué diferencia hay entre el gasto y el costo estimado?**
El gasto es lo que usted registró en las facturas. El costo estimado es una aproximación calculada con el consumo de las lecturas y el precio por kWh de una factura anterior; sirve para observar tendencias.

**6. ¿Puedo ver un establecimiento que di de baja?**
Sí. Marque "Mostrar inactivos" en la pantalla Comercios. Sus facturas y lecturas anteriores siguen disponibles, pero no se pueden registrar nuevas mientras esté inactivo.

**7. ¿Cómo cambio el porcentaje de aviso por aumento?**
En la pantalla Comercios, presione "Editar" junto al establecimiento, cambie el campo "Umbral de aumento (%)" y presione "Guardar cambios".

**8. ¿El CSV no muestra bien las tildes o las columnas?**
El archivo usa punto y coma (;) como separador y codificación UTF-8. Si su hoja de cálculo no separa las columnas, use la opción de importar datos y elija el punto y coma como separador.

---

## 6. Notas finales

- La versión publicada pide un código de verificación de 5 dígitos al iniciar sesión (sección 2); es una barrera contra automatizaciones simples y no reemplaza otras medidas de seguridad.
- Esta versión es un prototipo. En local el inicio de sesión está desactivado, por lo que cualquier persona con acceso a la computadora donde se ejecuta puede ver y modificar los datos. La versión publicada tiene inicio de sesión con usuarios por comercio (sección 3.10); no incluye recuperación de contraseña.
- Las pantallas están pensadas para adaptarse a un celular, pero no existe una aplicación móvil nativa.
- Los datos de demostración que acompañan al sistema son ficticios y no representan comercios reales.
