# Soporte en MCP Inspector

Las capturas muestran el servidor Soporte al cliente (`:8002`) autenticado como cliente.
La búsqueda se apoya en un índice vectorial (RAG) del catálogo y las políticas. Se conecta
por Streamable HTTP a `http://100.119.243.105:8002/mcp` con un JWT HS256 de cliente.

## Evidencia

| Operación | Resultado |
|---|---|
| Descubrimiento MCP con JWT de cliente | [Catálogo: 4 tools, 3 resources y 2 prompts](soporte-catalogo.png) |
| `buscar_producto` con una consulta válida | [Coincidencias con su fuente](soporte-tool-valida.png) |
| `buscar_producto` sin el argumento `consulta` | [Error de validación](soporte-tool-invalida.png) |
| Listado de recursos y lectura de `soporte://indice` | [Estado del índice vectorial](soporte-recursos.png) |
| Listado de prompts y obtención de `atencion_cliente` | [Prompt con el argumento de la pregunta](soporte-prompts.png) |

El Inspector se abre con `npx @modelcontextprotocol/inspector`. El token se genera con
`python scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15` (el secreto
JWT del grupo va en la variable de entorno, nunca en el repo).

[Documentación oficial de MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector).
