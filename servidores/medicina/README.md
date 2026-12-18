# Servidor 1 · Medicina

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Python + SWI-Prolog (`janus`), SDK oficial MCP para Python |
| Puerto | `:8001/mcp` (Streamable HTTP) |
| Roles | farmacéutico, gerente (el rol cliente recibe `403`) |
| Pruebas | `pytest` con cliente MCP real (incluye rechazo de token inválido → 401) |

- `src/`: servidor MCP (solo traduce entre MCP y Prolog).
- `prolog/`: base de conocimiento `.pl` (toda la lógica de diagnóstico y contraindicaciones vive aquí).
- `tests/`: pruebas.
- Existencias: las pide por MCP al servidor de Base de datos (`:8004`) con token de servicio `rol: farmaceutico`.
- Capacidades: 5 tools, 3 resources, 2 prompts (ver enunciado, módulo 2).

## Estado

Esqueleto (T1.8): el servidor valida el JWT (contrato en `docs/tecnica/contrato-jwt.md`)
y expone la tool de prueba `estado_medicina`. La lógica de Prolog y las capacidades
del enunciado se agregan en los issues siguientes.

## Cómo correrlo en local

```bash
# 1. Dependencias (idealmente en un entorno virtual)
python -m pip install -r servidores/medicina/requirements.txt

# 2. Secreto compartido del grupo (mínimo 32 caracteres; nunca al repo)
#    Bash:        export JWT_SECRET="<secreto del .env>"
#    PowerShell:  $env:JWT_SECRET = "<secreto del .env>"

# 3. Levantar el servidor por Streamable HTTP en :8001/mcp
python -m uvicorn servidores.medicina.src.servidor:desde_entorno --factory --host 0.0.0.0 --port 8001
```

## Cómo probarlo

```bash
# Pruebas automáticas (401/403 y una conexión MCP real)
python -m pytest -q servidores/medicina/tests

# Token válido para MCP Inspector (rol farmacéutico o gerente)
python scripts/generar_token.py --rol farmaceutico --user-id 3 --sucursal-id 2
```

En MCP Inspector: transporte **Streamable HTTP**, URL `http://localhost:8001/mcp`,
encabezado `Authorization: Bearer <token>`. Sin token o con el token alterado el
servidor responde `401`; con un token de rol `cliente`, `403`.
