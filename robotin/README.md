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
