# Diagrama entidad-relación

Base de datos `GastosEnergeticos` (SQL Server). Importes en guaraníes (PYG) sin decimales; períodos como texto `AAAA-MM`.

```mermaid
erDiagram
    Comercio ||--o{ Establecimiento : "tiene"
    Comercio |o--o{ Usuario : "pertenece a (NULL para ADMIN)"
    Establecimiento ||--o{ Medidor : "tiene"
    Medidor ||--o{ Lectura : "registra"
    Establecimiento ||--o{ Factura : "recibe"
    Medidor |o--o{ Factura : "asociada a (opcional)"
    Establecimiento ||--o{ Presupuesto : "define"
    Establecimiento ||--o{ Alerta : "genera"
    Factura ||..o{ FacturaCambio : "historial (relación lógica, sin FK)"

    Comercio {
        int id PK
        nvarchar nombre
        bit activo
    }
    Usuario {
        int id PK
        varchar nombre_usuario UK
        varchar clave_hash "hash de werkzeug"
        varchar rol "ADMIN o DUENO"
        int comercio_id FK "NULL para ADMIN, obligatorio para DUENO"
        bit activo
        datetime2 creado_en
    }
    Establecimiento {
        int id PK
        int comercio_id FK
        nvarchar nombre
        nvarchar sucursal "NULL"
        decimal presupuesto_mensual "NULL, DECIMAL(14,0)"
        decimal umbral_pct_aumento "DEFAULT 20"
        bit activo
    }
    Medidor {
        int id PK
        int establecimiento_id FK
        varchar codigo UK
        nvarchar descripcion "NULL"
        bit activo
    }
    Lectura {
        int id PK
        int medidor_id FK "UK con fecha"
        date fecha "UK con medidor_id"
        decimal valor_kwh "DECIMAL(12,2)"
        bit es_reinicio
        nvarchar observacion "NULL"
    }
    Factura {
        int id PK
        int establecimiento_id FK "UK con numero"
        int medidor_id FK "NULL"
        varchar numero "UK con establecimiento_id"
        char periodo "AAAA-MM"
        date fecha_emision
        decimal importe "DECIMAL(14,0)"
        decimal kwh_facturados "NULL"
    }
    Presupuesto {
        int id PK
        int establecimiento_id FK "UK con periodo"
        char periodo "UK con establecimiento_id"
        decimal monto "DECIMAL(14,0)"
    }
    Alerta {
        int id PK
        int establecimiento_id FK "UK con periodo y tipo"
        char periodo "AAAA-MM"
        varchar tipo "PRESUPUESTO o UMBRAL"
        nvarchar mensaje "NULL"
        datetime2 generada_en
    }
    FacturaCambio {
        int id PK "esquema auditoria"
        varchar accion "UPDATE o DELETE"
        int factura_id "sin FK"
        int establecimiento_id
        varchar numero
        char periodo_anterior
        char periodo_nuevo
        decimal importe_anterior
        decimal importe_nuevo
        decimal kwh_anterior
        decimal kwh_nuevo
        nvarchar usuario "SUSER_SNAME()"
        datetime2 fecha "SYSDATETIME()"
    }
```

Notas:

- `Usuario` (ADR-006): `comercio_id` es NULL para el rol `ADMIN` y obligatorio para `DUENO` (restricción `CHECK`); `nombre_usuario` es único. El administrador definido por variables de entorno no tiene fila en esta tabla.
- `Factura.medidor_id` es opcional; la clave foránea compuesta `(medidor_id, establecimiento_id)` exige que el medidor pertenezca al mismo establecimiento de la factura.
- El consumo no se almacena: se calcula entre lecturas consecutivas (`vw_consumo_lectura`).
- Las lecturas se insertan solo mediante `sp_registrar_lectura`.
- Índices no agrupados de apoyo (`db/03_constraints_indexes.sql`): `IX_Establecimiento_comercio_id`, `IX_Medidor_establecimiento_id`, `IX_Factura_establecimiento_periodo`, `IX_Factura_medidor_id` e `IX_Alerta_periodo`. Las demás búsquedas usan los índices de las claves únicas.
- `Medidor` tiene además la clave única `(id, establecimiento_id)`, que respalda la clave foránea compuesta de `Factura`.
- Esquemas: `dbo` contiene los datos del sistema y `auditoria` (`db/07_auditoria.sql`) contiene `auditoria.FacturaCambio`. La relación con `Factura` es lógica (por `factura_id`) y no hay clave foránea a propósito, para conservar el historial de las facturas eliminadas. El trigger `dbo.tr_Factura_auditoria` (`AFTER UPDATE, DELETE` sobre `Factura`) llena la tabla.

## Objetos programables

Vistas (`db/04_views.sql`):

- `vw_consumo_lectura`: consumo de cada lectura respecto de la anterior del mismo medidor (reinicio, primera lectura y caso general).
- `vw_consumo_mensual`: consumo en kWh por medidor y período.
- `vw_gasto_mensual`: importe, kWh facturados y cantidad de facturas por establecimiento y período.
- `vw_costo_estimado_mensual`: consumo por precio de referencia (regla D-1 del ADR-003); valor orientativo.

Funciones (`db/05_procedures.sql`):

- `fn_periodo_anterior(@periodo)`: mes anterior de un período `AAAA-MM`.
- `fn_presupuesto_vigente(@establecimiento_id, @periodo)`: fila de `Presupuesto` o, si no existe, el presupuesto por defecto del establecimiento.
- `fn_resumen_mensual(@establecimiento_id, @desde = NULL, @hasta = NULL)`: función con valor de tabla en línea; por período devuelve gasto, cantidad de facturas, consumo, presupuesto vigente y si lo supera.

Procedimientos (`db/05_procedures.sql`):

- `sp_registrar_lectura`: inserta una lectura y aplica la regla de lectura decreciente y reinicio (errores 50001 a 50004).
- `sp_comparar_periodos`: compara gasto y consumo de un establecimiento entre dos períodos.
- `sp_comparar_sucursales`: compara el gasto de las sucursales activas de un comercio en un período.
- `sp_calcular_alertas`: genera alertas `PRESUPUESTO` y `UMBRAL` de forma idempotente.
- `sp_reporte_consolidado`: reporte por establecimiento y período para la exportación CSV.
- `sp_calcular_alertas_todos(@periodo)`: recorre con un cursor los establecimientos activos y ejecuta `sp_calcular_alertas` para cada uno.

Trigger (`db/07_auditoria.sql`): `dbo.tr_Factura_auditoria`, `AFTER UPDATE, DELETE` sobre `Factura`.
