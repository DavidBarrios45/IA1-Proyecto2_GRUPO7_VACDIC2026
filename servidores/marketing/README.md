# Servidor 3 · Marketing

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | TypeScript (Node.js), SDK oficial MCP para TypeScript, `ml-kmeans`, `onnxruntime-node` |
| Puerto | `:8003/mcp` (Streamable HTTP) |
| Roles | gerente (todo); cliente y farmacéutico solo `productos_relacionados` |
| Pruebas | Vitest o Jest con cliente MCP real (incluye rechazo de token inválido → 401) |

- Datos de clientes: los pide por MCP al servidor de Base de datos (`:8004`) con token de servicio `rol: gerente`.
- Carga al iniciar `models/abandono/` (ONNX) y `models/reglas/` (JSON); nunca reentrena dentro de una tool.
- Capacidades: 8 tools, 5 resources, 3 prompts (ver enunciado, módulo 4).
