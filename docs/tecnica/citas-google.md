# Integración de Citas con Google Calendar

La tarjeta MCP de Citas utiliza la API REST de Google Calendar v3 desde
la PC del integrante 3. Una cuenta de servicio dedicada autentica la aplicación.
Cada sucursal habilitada dispone de un calendario independiente en
`America/Guatemala`, compartido de forma privada con permisos de escritura
para la cuenta de servicio. La API comprueba disponibilidad y permite crear
y eliminar eventos asociados a reservas de Citas.

## Contrato de configuración

| Variable de entorno | Uso |
|---|---|
| `GOOGLE_CREDENTIALS_FILE` | Ruta local al JSON de la cuenta de servicio |
| `GOOGLE_CALENDAR_ID_SUCURSAL_1` | Identificador de Calendar para la sucursal 1 |
| `GOOGLE_CALENDAR_ID_SUCURSAL_2` | Identificador de Calendar para la sucursal 2 |

La credencial y los identificadores concretos se mantienen en la configuración
local del integrante 3. Los Compose inicializan los horarios mediante
`05_configurar_calendarios.sql`, que usa variables de entorno opcionales y
protege las asociaciones de sucursales con citas activas. Los ID de Calendar
se resuelven desde `agenda.horario_atencion`, de modo que las nuevas reservas
utilizan el calendario de la sucursal correspondiente. Las dos sucursales del
ensayo están habilitadas; las demás requieren su propio calendario antes de
operar reservas reales.

Google recibe eventos privados con un identificador interno de la cita,
sin invitados ni datos personales. PostgreSQL es la fuente de la identidad,
estado y propiedad de las citas. El secreto JWT se comparte por un canal
privado entre los integrantes, según el contrato del equipo.

## Validación del 17 de diciembre de 2026

| Comprobación real | Sucursal 1 | Sucursal 2 |
|---|---|---|
| Consulta de disponibilidad mediante freeBusy | OK | OK |
| Creación de reserva en PostgreSQL y evento en Calendar | OK | OK |
| Acceso y cancelación de una cita ajena rechazados | OK | OK |
| Reserva duplicada rechazada | OK | OK |
| Cancelación y liberación del horario | OK | OK |

Los ensayos se realizaron mediante el SDK MCP oficial sobre Streamable HTTP
con PostgreSQL 16 y los calendarios compartidos de la cuenta de servicio.
El servidor también rechazó JWT ausentes y alterados con HTTP 401. MCP
Inspector ejecutó `listar_servicios` tanto en loopback como en la interfaz de
la red privada de la PC de Enner con el secreto JWT de su configuración local.
El equipo verificó además el puerto de Citas desde la PC de David, según el
[registro de red](../../despliegue/red/README.md).

La suite de regresión de SQL y MCP obtuvo 19 pruebas aprobadas en una base
descartable. Una validación adicional de la configuración SQL confirmó que
los parámetros vacíos conservan el valor anterior y que una sucursal con
citas activas no puede cambiar de calendario. Las reservas de ensayo se
cancelaron y se retiraron de la base local.
