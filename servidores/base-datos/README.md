# Servidor 4 · Base de datos

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | Go, SDK oficial MCP para Go (`go-sdk`), `pgx/v5` |
| Puerto | `:8004/mcp` (Streamable HTTP) |
| Roles | `cliente`, `farmaceutico`, `gerente` (incluye tokens de servicio `svc:medicina` y `svc:marketing`) |
| Pruebas | `go test -v ./...` con cliente MCP real (rechazo `401`/`403` y pools por rol) |

- Única puerta de acceso de lectura a la base de la farmacia. Mantiene un pool independiente por usuario de BD (`robotin_cliente`, `robotin_farmaceutico`, `robotin_gerente`) seleccionado según el rol del JWT.
- Sin lógica de permisos propia: lo que cada rol puede leer lo decide PostgreSQL (`bd/farmacia/roles.sql`).
- Estado actual (M1 / T1.11): esqueleto HTTP en `/mcp` con validación completa de `Origin` y JWT HS256, gestión de pools `pgxpool` por rol y herramienta inicial `estado_bd`. Las capacidades completas (4 tools, 2 resources y 1 prompt) se implementan en T3.6.

## Ejecución local

Definir las variables en `.env` (ver `.env.example` en la raíz) y ejecutar desde `servidores/base-datos/`:

```powershell
go run ./cmd/servidor
```

## Pruebas

```powershell
# Pruebas unitarias y de transporte MCP (sin BD):
go test -v ./...

# Con PostgreSQL de farmacia levantado en localhost:5433 (cargando bd/farmacia/.env):
go test -v -race ./...
```

## Verificación con MCP Inspector

1. Arrancar el servidor con el mismo `JWT_SECRET` que el token.
2. Abrir Inspector: `npx @modelcontextprotocol/inspector`.
3. Elegir transporte **Streamable HTTP**, URL `http://localhost:8004/mcp` y pegar el encabezado `Authorization: Bearer <token>` (generado con `python scripts/generar_token.py --rol gerente --user-id 1`).
