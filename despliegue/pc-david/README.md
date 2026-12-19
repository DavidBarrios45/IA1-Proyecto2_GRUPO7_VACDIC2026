# Robotín en Docker (PC de David)

Levanta la interfaz de Robotín en `http://localhost:8501`. Ollama se ejecuta en la PC, fuera de Docker.

## Antes de empezar

1. Copiar `.env.example` a `.env` en la raíz y completar `JWT_SECRET`, las URLs `MCP_*_URL`, `FARMACIA_DB_HOST`, `ROBOTIN_AUTH_PASSWORD` y las variables `LLM_*`.
2. Para usar Ollama, como modelo principal o de respaldo: instalarlo, descargar el modelo (`ollama pull qwen2.5:7b`) y dejar la aplicación abierta.

## Comandos (desde la raíz del repositorio)

```
docker compose --env-file .env -f despliegue/pc-david/docker-compose.yml up -d --build
docker compose --env-file .env -f despliegue/pc-david/docker-compose.yml logs -f
docker compose --env-file .env -f despliegue/pc-david/docker-compose.yml down
```

La bitácora queda en el volumen `robotin_bitacora`. Para leerla: `docker compose --env-file .env -f despliegue/pc-david/docker-compose.yml exec robotin cat logs/bitacora.log`.

## Direcciones desde el contenedor

- `localhost` dentro del contenedor es el propio contenedor. Si un servidor MCP o PostgreSQL corre en esta misma PC, usar `host.docker.internal`.
- Ollama se busca en `http://host.docker.internal:11434`. Se cambia con `OLLAMA_URL_DOCKER`; `OLLAMA_URL` es solo para ejecutar sin Docker. En Linux, Ollama debe escuchar en una interfaz accesible desde Docker (`OLLAMA_HOST`).
- Las otras PCs se indican con su nombre o IP de la red privada. Si el nombre corto de Tailscale no se resuelve dentro del contenedor, usar el nombre completo (`equipo.tu-red.ts.net`) o la IP, solo en el `.env`.
- Por defecto la interfaz solo se publica en esta PC. `ROBOTIN_BIND_HOST` la cambia.
