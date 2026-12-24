# Medicina en MCP Inspector

Las capturas muestran el servidor Medicina (`:8001`) autenticado como farmacéutico de
la sucursal 1. El motor de diagnóstico corre sobre SWI-Prolog. Se conecta por Streamable
HTTP a `http://100.119.243.105:8001/mcp` con un JWT HS256 de farmacéutico.

## Evidencia

| Operación | Resultado |
|---|---|
| Descubrimiento MCP con JWT de farmacéutico | [Catálogo: 5 tools, 3 resources y 2 prompts](medicina-catalogo.png) |
| `diagnosticar` con síntomas y edad válidos | [Diagnóstico con nivel y reglas](medicina-tool-valida.png) |
| `diagnosticar` con edad fuera de rango (200) | [Error de validación](medicina-tool-invalida.png) |
| Listado de recursos y lectura de `medicina://enfermedades` | [Recursos y catálogo de enfermedades](medicina-recursos.png) |
| Listado de prompts y obtención de `consulta_paciente` | [Prompt con el argumento de síntomas](medicina-prompts.png) |

El Inspector se abre con `npx @modelcontextprotocol/inspector`. El token se genera con
`python scripts/generar_token.py --rol farmaceutico --user-id 3 --sucursal-id 1` (el
secreto JWT del grupo va en la variable de entorno, nunca en el repo).

[Documentación oficial de MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector).
