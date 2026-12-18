# Servidor 2 · Soporte al cliente (RAG)

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Go, SDK oficial MCP para Go, embeddings con Ollama, índice vectorial local (`chromem-go`) |
| Puerto | `:8002/mcp` (Streamable HTTP) |
| Roles | cliente, farmacéutico, gerente |
| Pruebas | `go test` con cliente MCP real (incluye rechazo de token inválido → 401) |

- No se conecta a ninguna base de datos.
- Documentos y catálogo: `datos/soporte/` (en calificación llegan nuevos → `reindexar_catalogo`).
- Capacidades: 4 tools, 3 resources, 2 prompts (ver enunciado, módulo 3).
- Las 10 preguntas trampa viven en `robotin/evaluacion/`.

## Estructura

```
cmd/soporte/           main.go: arranca el servidor en :8002/mcp
internal/autenticacion/ middleware que valida el JWT (401/403) del contrato
internal/servidor/     arma el servidor MCP y registra las capacidades
```

## Estado

Esqueleto (T1.9): servidor MCP en Go por Streamable HTTP con la autenticación JWT
(contrato en `docs/tecnica/contrato-jwt.md`) y la tool de prueba `estado_soporte`.
El RAG (embeddings con Ollama + índice `chromem-go`) y las 4 tools del enunciado se
agregan en los issues siguientes.

## Cómo correrlo en local

Requiere Go 1.25 o superior.

```bash
# Secreto compartido del grupo (mínimo 32 caracteres; nunca al repo)
#   Bash:        export JWT_SECRET="<secreto del .env>"
#   PowerShell:  $env:JWT_SECRET = "<secreto del .env>"

cd servidores/soporte
go run ./cmd/soporte        # levanta :8002/mcp
```

## Cómo probarlo

```bash
cd servidores/soporte
go vet ./...
go test ./...               # 401/403 y una conexión MCP real

# Token válido para MCP Inspector (cualquiera de los tres roles)
python ../../scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15
```

En MCP Inspector: transporte **Streamable HTTP**, URL `http://localhost:8002/mcp`,
encabezado `Authorization: Bearer <token>`. Sin token o con el token alterado el
servidor responde `401`; un token de servicio recibe `403`.
