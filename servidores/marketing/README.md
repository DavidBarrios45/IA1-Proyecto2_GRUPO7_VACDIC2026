# Servidor 3 · Marketing

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | TypeScript (Node.js ≥ 20), SDK oficial MCP (`@modelcontextprotocol/sdk`), `ml-kmeans`, `onnxruntime-node`, `vitest` |
| Puerto | `:8003/mcp` (Streamable HTTP) y `:8003/healthz` |
| Roles | `gerente` (8 tools, 5 resources, 3 prompts); `cliente` y `farmaceutico` solo `productos_relacionados` |
| Pruebas | `npm test` (`Vitest`) con cliente MCP real (`401`/`403`, K-means dinámico, ONNX y filtrado estricto de rol) |

- Obtiene los datos agregados de clientes y catálogo público vía MCP desde Base de datos (`:8004/mcp`) usando un token de servicio en memoria (`rol: gerente`, `user_id: svc:marketing`, `servicio: marketing`).
- Estandariza variables por cliente con Z-score y ejecuta K-means dinámico sin ningún valor fijo de `k` (`evaluar_k` y `segmentar_clientes`).
- Carga al iniciar (sin reentrenar dentro de las tools) los artefactos más recientes de `MODELS_DIR` (por defecto `../../models`): `abandono/{modelo.onnx,metrics.json}` (Módulo 11) y `reglas/{reglas.json,metrics.json}` (Módulo 12), reportando siempre `version` y `fecha_corte`.
- Incluye pruebas de integración directa contra los artefactos reales versionados en `models/` (`tests/modelos-reales.test.ts`), verificando inferencia con `onnxruntime-node`, normalización de nombres en `reglas.json`, exclusión de receta/agotados para `cliente`, recarga tras reinicio con nuevos artefactos y segmentación con `k` decidido en vivo (`evaluar_k` → `segmentar_clientes`). Ver evidencia del ensayo sobre base alterna en [docs/reportes/ensayo-marketing-modelos.md](../../docs/reportes/ensayo-marketing-modelos.md).

## Capacidades expuestas

### Tools (8)
1. `evaluar_k(k_min = 2, k_max = 10)` *(solo gerente)* — Tabla de inercia (codo), silueta y `k` sugerido.
2. `segmentar_clientes(k, variables?)` *(solo gerente)* — Ejecuta K-means con el `k` elegido y devuelve centroides en escala original.
3. `describir_segmento(segmento_id)` *(solo gerente)* — Perfil completo del segmento (recencia, frecuencia, monto, categorías, sucursales, lealtad y nombre).
4. `segmento_de_cliente(cliente_id)` *(solo gerente)* — Segmento asignado y distancia al centroide.
5. `riesgo_abandono(cliente_id)` *(solo gerente)* — Inferencia ONNX, umbral, versión, fecha de corte y variables influyentes.
6. `clientes_en_riesgo(n = 20, segmento_id?)` *(solo gerente)* — Top `n` clientes por encima del umbral.
7. `productos_relacionados(producto, n = 5)` *(cliente, farmacéutico y gerente)* — Reglas de asociación (`soporte`, `confianza`, `lift`). Para `cliente` excluye productos con receta y sin disponibilidad en `v_catalogo_publico`.
8. `proponer_campana(segmento_id, objetivo?)` *(solo gerente)* — Propuesta concreta de campaña justificada con el perfil del segmento.

### Resources (5, solo gerente)
- `marketing://variables`
- `marketing://segmentacion/actual`
- `marketing://segmentos/{id}` (plantilla)
- `marketing://modelos/abandono`
- `marketing://reglas-asociacion`

### Prompts (3, solo gerente)
- `plan_de_campanas(mes)`
- `explicar_segmentacion()`
- `plan_de_retencion(segmento_id?)`

## Ejecución local

```powershell
cd servidores\marketing
pnpm install
pnpm run build
pnpm start
```

*(En CI se usa `npm ci`, `npm run typecheck` y `npm test`.)*
