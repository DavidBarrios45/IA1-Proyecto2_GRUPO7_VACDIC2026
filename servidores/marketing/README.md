# Servidor 3 · Marketing

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | TypeScript (Node.js $\ge 20$), SDK oficial MCP para TypeScript (`@modelcontextprotocol/sdk`), `ml-kmeans`, `vitest` |
| Puerto | `:8003/mcp` (Streamable HTTP) |
| Roles | `gerente` (todo); `cliente` y `farmaceutico` solo `productos_relacionados` |
| Pruebas | `npm test` (`Vitest`) con cliente MCP real (rechazo `401`/`403`, cliente MCP hacia `:8004` y K-means dinámico) |

- Obtiene los datos agregados de clientes vía MCP desde el servidor de Base de datos (`:8004/mcp`) usando un token de servicio en memoria (`rol: gerente`, `user_id: svc:marketing`, `servicio: marketing`).
- Construye variables por cliente (RFM, `ticket_promedio`, `uso_promociones_pct`, `descuento_promedio_pct`, `diversidad_categorias`, `afiliado_lealtad`, más `categoria_principal` y `sucursal_habitual`), las estandariza (Z-score) y ejecuta K-means (`ml-kmeans`) sin ningún valor fijo de `k`.
- Estado actual (M2 / T2.3): servidor HTTP en `/mcp` con validación JWT/Origin, cliente MCP a `:8004`, módulo de variables + K-means (codo y silueta) y herramienta inicial `estado_marketing`. Las 8 tools, 5 resources y 3 prompts completos se exponen en T3.8 (`#32`), y los artefactos ONNX/JSON en T4.4 (`#43`).

## Ejecución local

```powershell
cd servidores\marketing
npm ci
npm run build
npm start
```

## Pruebas

```powershell
cd servidores\marketing
npm run typecheck
npm test
```
