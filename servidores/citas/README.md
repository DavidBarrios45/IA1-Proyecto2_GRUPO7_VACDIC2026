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

## Transporte y autenticación

El servidor expone `/mcp` por Streamable HTTP. Cada petición requiere un
JWT de Robotín en `Authorization` y cualquier origen web debe estar
autorizado. `estado_citas` es la capacidad del esqueleto que comprueba
la conexión autenticada.
