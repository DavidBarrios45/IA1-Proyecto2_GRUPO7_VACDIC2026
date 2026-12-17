# Servidor 5 · Citas

| | |
|---|---|
| Responsable | Enner (Integrante 3) |
| Stack | Python, SDK oficial MCP para Python, API de Google Calendar, `psycopg` |
| Puerto | `:8005/mcp` (Streamable HTTP) |
| Roles | cliente, farmacéutico, gerente |
| Pruebas | `pytest` con cliente MCP real y calendario simulado (sin credenciales reales en CI) |

- Rol, `cliente_id` y `sucursal_id` salen solo del JWT; se aplican con `SET LOCAL` y RLS (`bd/citas/citas.sql`).
- Credenciales de Google: **fuera del repositorio** (ver `.env.example`).
- Capacidades: 7 tools, 3 resources, 2 prompts (ver enunciado, módulo 6).

## Arranque y conexión

Desde la raíz, con Python 3.11:

```bash
python -m pip install -r servidores/citas/requirements.txt
# Exporta JWT_SECRET, ROBOTIN_CITAS_PASSWORD y GOOGLE_CREDENTIALS_FILE.
python -m uvicorn servidores.citas.src.servidor:desde_entorno --factory --host 0.0.0.0 --port 8005
```

En otra terminal con el mismo secreto, genera un JWT de cliente con
`python scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15`.
Abre MCP Inspector con `npx @modelcontextprotocol/inspector`, elige
**Streamable HTTP** y usa `http://127.0.0.1:8005/mcp` con el encabezado
`Authorization: Bearer <JWT>`. Lista y ejecuta `listar_servicios`.
Si Inspector envía el encabezado `Origin`, agrega el origen exacto a
`ORIGINS_PERMITIDOS` y reinicia el servidor.


## Agenda y persistencia

Aplica primero `bd/citas/citas.sql` y el esquema del tutor. Configura los
calendarios por sucursal según la guía de Google Calendar del equipo. El servidor
lee `CITAS_DB_HOST`, `CITAS_DB_PORT` y `CITAS_DB_NAME` del entorno y conecta
con el rol `robotin_citas`. Los valores locales por defecto son `127.0.0.1`,
`5434` y `citas`.

Las tools de escritura se anuncian con anotaciones y la marca
`requiere_confirmacion`. Robotín confirma la acción antes de llamar la tool.
PostgreSQL controla la visibilidad de las citas y la exclusión de reservas.
La disponibilidad combina los intervalos ocupados de PostgreSQL con Google
Calendar. Las lecturas de agenda son de PostgreSQL.

Si Google falla al agendar, PostgreSQL revierte el alta y el servidor intenta
eliminar por ID cualquier evento que se haya creado antes de interrumpirse la
respuesta. Si falla esa conciliación, revisa el log y los eventos académicos del
horario antes de reintentar. Conserva la asociación de horarios y calendarios
mientras existan citas activas.
