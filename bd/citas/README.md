# Base de datos de Citas

PostgreSQL 16 aloja la agenda en una base independiente de Farmacia. El
esquema conserva los identificadores de cliente y sucursal a partir del
contrato JWT. El puerto local del Compose es `5434`.

`citas.sql` aplica la extensión `btree_gist`, el rol de aplicación,
las políticas RLS y la consulta de intervalos ocupados sin identidades.
La restricción de exclusión impide solapar reservas activas de una misma
sucursal. Los rangos `[inicio, fin)` admiten citas consecutivas.

El servidor fija `app.rol`, `app.cliente_id` y `app.sucursal_id` como
variables locales de transacción. Los clientes acceden a sus filas, los
farmacéuticos a las de su sucursal y los gerentes tienen acceso de lectura.
El rol de aplicación puede cambiar el estado y la asistencia de una cita.
Las pruebas de integración utilizan una base descartable llamada `citas_test`.
