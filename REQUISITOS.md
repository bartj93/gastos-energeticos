# Especificación del Proyecto: Control de Gastos Energéticos para Pequeños Comercios

## 1. Contexto y Problema
- **Ámbito:** Pequeños comercios de Paraguay (validación inicial con 5 a 10 comercios).
- **Problema:** Los comercios registran manualmente y de forma dispersa sus facturas y lecturas eléctricas, lo que les impide comparar consumos entre meses o sucursales y detectar aumentos a tiempo.
- **Solución:** Aplicación web con base de datos relacional para registrar facturas y lecturas de medidores (ingreso manual, sin sensores IoT), calcular consumos, comparar períodos/sucursales, controlar presupuestos y generar alertas y reportes.

## 2. Requisitos Funcionales (MVP)
1. **Gestión de Comercios y Medidores:** Registrar uno o más establecimientos (sucursales) y asociarles sus respectivos medidores eléctricos.
2. **Registro de Lecturas y Facturas:** Ingresar lecturas periódicas del medidor y datos de facturas eléctricas (fecha, monto en Guaraníes/PYG, kWh consumidos).
3. **Cálculo Automático de Consumo:** Calcular la diferencia de consumo (kWh) entre dos lecturas consecutivas y organizar los importes por período mensual.
4. **Comparación de Períodos y Sucursales:** Visualizar gráficos comparativos de consumo y gasto entre distintos meses o entre diferentes locales de un mismo comercio.
5. **Control de Presupuestos y Alertas:** Permitir definir un presupuesto o umbral máximo de gasto/consumo mensual y disparar una alerta visual en el sistema cuando se supere.
6. **Reportes:** Generar reportes consolidados de consumo y gasto por período (con miras a exportación futura).

## 3. Requisitos Técnicos y Restricciones
- **Base de Datos:** SQL Server (modelo relacional con integridad referencial, restricciones, consultas optimizadas y procedimientos almacenados).
- **Interfaz:** Aplicación web responsiva, intuitiva y fácil de usar para administradores de pequeños comercios.
- **Alcance:** Versión funcional rápida y priorizada en funciones esenciales (sin integraciones externas ni hardware).
- **Entregables Técnicos:** Script SQL de creación de tablas/procedimientos, diagrama Entidad-Relación (en formato Mermaid o texto), código fuente de la aplicación web y soporte para ejecutar al menos 10 casos de prueba documentados.

