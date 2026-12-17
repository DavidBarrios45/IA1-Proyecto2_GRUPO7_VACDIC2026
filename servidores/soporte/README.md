# Servidor 2 · Soporte al cliente (RAG)

| | |
|---|---|
| Responsable | Álvaro (Integrante 1) |
| Stack | Go, SDK oficial MCP para Go, embeddings con Ollama, índice vectorial local (`chromem-go`) |
| Puerto | `:8002/mcp` (Streamable HTTP) |
| Roles | cliente, farmacéutico, gerente |
| Pruebas | `go test` con cliente MCP real (incluye rechazo de token inválido → 401) |

- No se conecta a ninguna base de datos.
- Documentos y catálogo: `datos/soporte/` (en calificación llegan nuevos → `reindexar_catalogo`).
- Capacidades: 4 tools, 3 resources, 2 prompts (ver enunciado, módulo 3).
- Las 10 preguntas trampa viven en `robotin/evaluacion/`.
