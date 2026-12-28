# Servidor 4 · Base de datos

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | Go, SDK oficial MCP para Go (`go-sdk`), `pgx/v5` |
| Puerto | `:8004/mcp` (Streamable HTTP) |
| Roles | `cliente`, `farmaceutico`, `gerente` (incluye tokens de servicio `svc:medicina` y `svc:marketing`) |
| Pruebas | `go test -v ./...` con cliente MCP real (`401`/`403`, capacidades por rol y PostgreSQL real) |

- Única puerta de acceso de solo lectura a la base de la farmacia. Mantiene un pool independiente por usuario de BD (`robotin_cliente`, `robotin_farmaceutico`, `robotin_gerente`) seleccionado según el rol del JWT.
- Sin lógica de permisos propia: lo que cada rol puede leer lo decide PostgreSQL (`bd/farmacia/roles.sql`).
- Validador léxico SQL que acepta una única sentencia `SELECT` (o `WITH ... SELECT`) por llamada en transacción de solo lectura, con timeout máximo de `5s`, límite por defecto de `100` filas y tope máximo de `500` filas. Los errores de PostgreSQL se traducen sin exponer credenciales ni cadenas de conexión.

## Capacidades MCP (Módulo 5 / T3.6)

| Tipo | Nombre | Descripción | Roles |
|---|---|---|---|
| Tool | `listar_vistas()` | Vistas y tablas visibles para el usuario de BD del rol | Los tres |
| Tool | `describir_vista(nombre)` | Columnas, tipos, descripciones y consulta ejemplo de una vista visible | Los tres |
| Tool | `consultar(sql, limite=100)` | Ejecuta una sola sentencia `SELECT` en transacción read-only (máx. 500 filas, 5s) | Los tres |
| Tool | `explicar_consulta(sql)` | Plan de ejecución (`EXPLAIN` sin `ANALYZE`) | Solo `gerente` |
| Resource | `bd://vistas` | Lista JSON de vistas visibles para el rol con descripción | Los tres |
| Resource (plantilla) | `bd://vistas/{nombre}` | Esquema JSON y ejemplo de consulta de una vista visible | Los tres |
| Prompt | `pregunta_a_sql(pregunta)` | Guía para revisar `describir_vista`, usar columnas existentes y mostrar el SQL | Los tres |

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
go test -v -count=1 ./...
```
