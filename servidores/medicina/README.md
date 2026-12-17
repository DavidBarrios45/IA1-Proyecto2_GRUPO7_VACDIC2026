# Servidor 1 · Medicina

| | |
|---|---|
| Responsable | Álvaro (Integrante 1) |
| Stack | Python + SWI-Prolog (`janus`), SDK oficial MCP para Python |
| Puerto | `:8001/mcp` (Streamable HTTP) |
| Roles | farmacéutico, gerente |
| Pruebas | `pytest` con cliente MCP real (incluye rechazo de token inválido → 401) |

- `src/`: servidor MCP (solo traduce entre MCP y Prolog).
- `prolog/`: base de conocimiento `.pl` (toda la lógica de diagnóstico y contraindicaciones vive aquí).
- `tests/`: pruebas.
- Existencias: las pide por MCP al servidor de Base de datos (`:8004`) con token de servicio `rol: farmaceutico`.
- Capacidades: 5 tools, 3 resources, 2 prompts (ver enunciado, módulo 2).
