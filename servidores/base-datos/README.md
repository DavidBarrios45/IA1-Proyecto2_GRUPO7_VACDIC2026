# Servidor 4 · Base de datos

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | Go, SDK oficial MCP para Go, `pgx` |
| Puerto | `:8004/mcp` (Streamable HTTP) |
| Roles | cliente, farmacéutico, gerente |
| Pruebas | `go test` con cliente MCP real (incluye rechazo de token inválido → 401) |

- Única puerta a la base de la farmacia. Un pool por usuario de BD (`robotin_cliente`, `robotin_farmaceutico`, `robotin_gerente`) según el rol del JWT.
- Sin lógica de permisos propia: los permisos los decide PostgreSQL (`bd/farmacia/roles.sql`).
- Capacidades: 4 tools, 2 resources, 1 prompt (ver enunciado, módulo 5).
