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

## Agente

`app/mcp_cliente.py` descubre en vivo las tools, recursos y prompts de cada servidor y aplica `roles.yaml`. `app/agente.py` conversa con el modelo que indiquen `LLM_PROVEEDOR` y `LLM_MODELO` (`ollama`, `groq`, `gemini` u `openrouter`, este último solo con modelos `:free`); con `LLM_RESPALDO_MODELO` se usa Ollama si el principal falla. Mientras no exista la confirmación del usuario, las tools que modifican datos no se ejecutan.

## Inicio de sesión

`app/cuentas.py` valida usuario y contraseña (bcrypt) contra `farmacia.usuario_app` con el usuario de BD `robotin_auth`, que define `bd/farmacia/roles.sql`. `app/tokens.py` firma el JWT de la sesión y lo renueva antes de que venza.

Con el `.env` de la raíz completo (`JWT_SECRET`, `ROBOTIN_AUTH_PASSWORD`, `FARMACIA_DB_*`, `LLM_*`):

```
streamlit run robotin/app/interfaz.py
```

`tests/test_login.py` solo corre si `ROBOTIN_TEST_DSN` apunta a una base descartable con los scripts `01` y `02` de la farmacia.
