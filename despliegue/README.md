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
