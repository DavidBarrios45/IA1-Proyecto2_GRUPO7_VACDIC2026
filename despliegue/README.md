# Despliegue

Cada integrante levanta lo suyo con Docker Compose en su propia computadora.

| Carpeta | Qué corre |
|---|---|
| `pc-nicole/` | Medicina `:8001`, Soporte `:8002` |
| `pc-alvaro/` | Marketing `:8003`, Base de datos `:8004`, PostgreSQL Farmacia |
| `pc-enner/` | Citas `:8005`, PostgreSQL Citas |
| `pc-david/` | Robotín (+ Ollama de respaldo) |
| `red/` | Guía para unir las 4 PCs (Tailscale) |

Todos los servidores usan Streamable HTTP en `/mcp`. Prohibido `stdio`.

Los Compose de Nicole y Álvaro publican los servidores en la interfaz elegida
con `MEDICINA_BIND_HOST`, `SOPORTE_BIND_HOST`, `MARKETING_BIND_HOST` y `BASE_DATOS_BIND_HOST` (localhost
por defecto). `FARMACIA_BIND_HOST` controla la interfaz de PostgreSQL que usa
Robotín para autenticar a los usuarios. En la red del equipo estas variables
contienen la dirección privada de la PC correspondiente.

El Compose de Álvaro reutiliza el servicio y el volumen de Farmacia mediante
`include` (Docker Compose v2.20 o posterior); la conexión interna del MCP usa
`farmacia:5432`. Marketing accede a `mcp-base-datos:8004/mcp` por la red
interna y monta `models/` en solo lectura. Medicina consulta Base de datos
mediante `MCP_BASE_DATOS_URL` y su imagen incluye SWI-Prolog y Janus.

Soporte monta el catálogo del tutor (`SOPORTE_DATOS_HOST`) en solo lectura y
persiste el índice vectorial en un volumen propio. Su URL de embeddings
(`SOPORTE_OLLAMA_URL`) debe ser accesible desde el contenedor; Ollama se
ejecuta en la PC de Nicole con el modelo configurado. El índice se actualiza
con la herramienta `reindexar_catalogo` del rol gerente.
