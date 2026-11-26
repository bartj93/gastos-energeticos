# Scripts de demostración para la defensa

Conjunto de scripts SQL para mostrar en vivo las funciones de la base de datos
`GastosEnergeticos`. Los datos son **ficticios** (Comercio Demo A y Comercio Demo B).

**Solo para la base LOCAL** (SQL Server en `localhost`). No ejecutarlos contra la
base publicada. La aplicación local (http://localhost:5000) lee esa misma base, de
modo que los cambios se ven al recargar la pantalla indicada (F5 en el navegador).

## Requisito de partida

La base debe estar en el estado inicial de la demostración. Desde la raíz del
repositorio:

```bash
sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql
```

## Cómo ejecutarlos

- **SSMS:** abrir el archivo, comprobar que la base activa es `GastosEnergeticos` y
  presionar F5. Los resultados aparecen en las pestañas Resultados y Mensajes.
- **sqlcmd** (desde la raíz del repositorio, con rutas relativas):

```bash
sqlcmd -S localhost -E -b -f 65001 -i db/demostracion/01_consultas_y_vistas.sql
```

## Orden y pantallas a recargar

| Script | Qué muestra | Modifica datos | Recargar |
|---|---|---|---|
| `01_consultas_y_vistas.sql` | Vistas, JOIN, agregación, WHILE/IF/CASE | No | (ninguna) |
| `02_funciones.sql` | Funciones escalares y de tabla, CROSS APPLY | No | (ninguna) |
| `03_procedimientos_lecturas.sql` | `sp_registrar_lectura`; errores duplicada y decreciente | Sí (4 lecturas) | Lecturas, Tablero |
| `04_transacciones.sql` | COMMIT y ROLLBACK; facturas y presupuesto de 2026-11 | Sí (3 facturas, 1 presupuesto) | Facturas, Tablero, Inicio |
| `05_trigger_auditoria.sql` | Trigger de auditoría (UPDATE y DELETE) | Neto: ninguno | Facturas |
| `06_alertas_cursor.sql` | Alertas con cursor; idempotencia | Sí (2 alertas) | Alertas, Inicio |
| `07_comparaciones.sql` | Comparación de períodos y sucursales; reporte | No | Comparar, Reportes |
| `08_restricciones.sql` | Rechazo de datos inválidos (UNIQUE y CHECK) | No | (ninguna) |
| `09_backup.sql` | Respaldo COPY_ONLY y verificación | No | (ninguna) |
| `10_restaurar_datos_demo.sql` | Vuelve al estado inicial | Sí (restaura) | Todas |

Los scripts 01, 02, 07, 08 y 09 son independientes y pueden ejecutarse en cualquier
momento (07 muestra noviembre solo después de los pasos 03 a 06).

## Cadena 03 -> 04 -> 05 -> 06

Los scripts 03 a 06 dependen uno del otro y deben ejecutarse **en ese orden**:

- Cada uno comprueba al inicio que el anterior se ejecutó y, si no, se detiene con
  un mensaje claro.
- Si ya se ejecutó, también se detiene (no duplica datos) y sugiere restaurar.

## Datos de noviembre de 2026 (ficticios)

Tarifa de referencia (ANDE residencial, Gs/kWh): 0-50: 311,55; 51-150: 349,89;
151-300: 365,45; 301-500: 403,82; 501-1.000: 420,27; más de 1.000: 435,51. Todo el
consumo se cobra a la tarifa de su rango, sin cargos fijos ni impuestos.

| Establecimiento | kWh | Tarifa | Importe (PYG) | Presupuesto | Resultado |
|---|---|---|---|---|---|
| Casa Central | 2.740 | 435,51 | 1.193.297 | 1.200.000 | Sin alerta |
| Sucursal Norte | 2.200 | 435,51 | 958.122 | 1.000.000 | Alerta UMBRAL (+26,07 % sobre octubre) |
| Local Único | 1.180 | 435,51 | 513.902 | 500.000 | Alerta PRESUPUESTO |

## Volver al estado inicial

Después de la demostración (o para repetirla), desde la raíz del repositorio:

```bash
sqlcmd -S localhost -E -b -f 65001 -i db/06_seed_demo.sql
```

Equivalente: `sqlcmd -S localhost -E -b -f 65001 -i db/demostracion/10_restaurar_datos_demo.sql`
(usa `:r` y funciona solo con sqlcmd desde la raíz del repositorio).

## Respaldo y restauración

`09_backup.sql` crea un respaldo `.bak` en la carpeta de respaldos de la instancia
(fuera del repositorio). La restauración no se ejecuta en vivo: está en
`scripts/restaurar_bd.sql` y reemplaza la base completa.
