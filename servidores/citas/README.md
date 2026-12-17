# Servidor 5 · Citas

| | |
|---|---|
| Responsable | Enner (Integrante 3) |
| Stack | Python, SDK oficial MCP para Python, API de Google Calendar, `psycopg` |
| Puerto | `:8005/mcp` (Streamable HTTP) |
| Roles | Cliente, farmacéutico y gerente |
| Pruebas | Cliente MCP oficial, PostgreSQL y calendario simulado |

El JWT determina el rol y la identidad. El descubrimiento y la ejecución
filtran las capacidades por rol. PostgreSQL controla el acceso a las citas
mediante RLS y evita reservas activas solapadas por sucursal.

La API de Calendar aporta disponibilidad y sincroniza los eventos.
PostgreSQL conserva la relación entre la cita y el cliente. Los eventos
usan un identificador interno y carecen de invitados o datos personales.
Las herramientas de escritura declaran que Robotín debe confirmar la acción.

El servicio recibe su configuración por entorno. Las credenciales que usa
la PC de Enner se almacenan fuera del repositorio.
