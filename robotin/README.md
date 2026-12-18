# Robotín · Cliente MCP y agente

| | |
|---|---|
| Responsable | David (Integrante 4, capitán) |
| Stack | Python, LangChain/LangGraph, `langchain-mcp-adapters`, Streamlit o Gradio |
| Corre en | PC de David, junto con Ollama (respaldo) |

- `app/`: interfaz, login (`robotin_auth` + bcrypt), firma del JWT, agente, panel de trazas y bitácora.
- `config/`: `servers.yaml` (URLs de los 5 servidores) y `roles.yaml` (tarjetas y tools por rol). Nada de esto va fijo en el código.
- `evaluacion/`: módulo 8: 35+ preguntas de enrutamiento, 10 trampa de Soporte, 5+ accesos indebidos a citas, script y reporte.
- `tests/`: pruebas.

## Configuración de tarjetas y roles

- `config/servers.yaml`: una entrada por servidor. La URL sale de las variables `MCP_*_URL` del `.env` (ver `.env.example`). Si falta una, ese servidor queda sin URL y la carga continúa.
- `config/roles.yaml`: tarjetas y tools de cada rol, y las tools que piden confirmación.
- `app/configuracion.py`: `cargar()` lee ambos archivos desde el entorno ya definido (no lee `.env` por sí solo).

Pruebas, desde la raíz del repositorio: `pip install -r robotin/requirements.txt pytest` y `python -m pytest -q robotin/tests`.
