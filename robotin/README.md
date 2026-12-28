# Robotín · Cliente MCP y agente

| | |
|---|---|
| Responsable | David (Integrante 4, capitán) |
| Stack | Python, LangChain/LangGraph, `langchain-mcp-adapters`, Streamlit o Gradio |
| Corre en | PC de David, junto con Ollama (respaldo) |

- `app/`: interfaz y paneles, login (`robotin_auth` + bcrypt), firma del JWT, agente, trazas y bitácora.
- `config/`: `servers.yaml` (URLs de los 5 servidores) y `roles.yaml` (tarjetas y tools por rol). Nada de esto va fijo en el código.
- `evaluacion/`: módulo 8: 35+ preguntas de enrutamiento, 10 trampa de Soporte, 5+ accesos indebidos a citas, script y reporte.
- `tests/`: pruebas.

## Configuración de tarjetas y roles

- `config/servers.yaml`: una entrada por servidor. La URL sale de las variables `MCP_*_URL` del `.env` (ver `.env.example`). Si falta una, ese servidor queda sin URL y la carga continúa.
- `config/roles.yaml`: tarjetas, tools, recursos y prompts de cada rol, y las tools que piden confirmación.
- `app/configuracion.py`: `cargar()` lee ambos archivos desde el entorno ya definido (no lee `.env` por sí solo).

Pruebas, desde la raíz del repositorio: `pip install -r robotin/requirements.txt pytest` y `python -m pytest -q robotin/tests`.

## Agente

`app/mcp_cliente.py` descubre en vivo las tools, recursos y prompts de cada servidor y aplica `roles.yaml`. `app/agente.py` conversa con el modelo que indiquen `LLM_PROVEEDOR` y `LLM_MODELO` (`ollama`, `groq`, `gemini` u `openrouter`, este último solo con modelos `:free`); con `LLM_RESPALDO_MODELO` se usa Ollama si el principal falla.

## Confirmación, trazas, recursos, prompts y bitácora

- **Confirmación:** antes de una tool listada en `requiere_confirmacion`, el agente se detiene (`HumanInTheLoopMiddleware` de LangGraph) y la pantalla muestra la tarjeta, la tool y los argumentos. Solo se ejecuta al pulsar **Confirmar**.
- **Trazas:** cada respuesta muestra tarjeta, tool, argumentos, resultado y tiempo. Los recursos y prompts usados aparecen en las trazas de la barra lateral. Una tool caída o con error queda marcada y no tumba la respuesta.
- **Recursos:** se abren desde la barra lateral (las plantillas piden sus parámetros) y se pueden adjuntar al siguiente mensaje. Cada adjunto se despliega con clic, toque o teclado. **Quitar** lo retira antes del envío. El límite es de 4000 caracteres por recurso. Las vistas de registros incluyen el JSON original.
- **Prompts:** se eligen en la barra lateral; los mensajes que devuelve el servidor se envían al agente.
- **Bitácora:** `logs/bitacora.log` (o `BITACORA_ARCHIVO`), una línea JSON por mensaje, respuesta, tool, recurso, prompt, confirmación y error, con fecha, hora y rol. No guarda contraseñas, tokens ni resultados correctos de las tools. Git ignora los `*.log`.

## Inicio de sesión

`app/cuentas.py` valida usuario y contraseña (bcrypt) contra `farmacia.usuario_app` con el usuario de BD `robotin_auth`, que define `bd/farmacia/roles.sql`. `app/tokens.py` firma el JWT de la sesión y lo renueva antes de que venza.

Con el `.env` de la raíz completo (`JWT_SECRET`, `ROBOTIN_AUTH_PASSWORD`, `FARMACIA_DB_*`, `LLM_*`):

```
streamlit run robotin/app/interfaz.py
```

`tests/test_login.py` solo corre si `ROBOTIN_TEST_DSN` apunta a una base descartable con los scripts `01` y `02` de la farmacia.

### Recordar el acceso

En un equipo personal, **Mantener sesión iniciada** permite volver durante siete días desde el mismo navegador y dirección. Desmárcalo en equipos compartidos. **Cerrar sesión** revoca el permiso. Al recuperar el acceso se vuelve a consultar el rol y se comprueba si cambió la contraseña. El chat y los adjuntos son temporales.

Usa localhost o HTTPS. La cookie `__Host-robotin` contiene un identificador aleatorio con `Secure` y `SameSite=Strict`. Streamlit la escribe con JavaScript, por lo que carece de `HttpOnly`. Evita alojar aplicaciones no confiables en el mismo host. El servidor conserva la huella del identificador, la referencia a la cuenta, la versión de credenciales y el vencimiento en `sesiones.sqlite3` junto a la bitácora (volumen persistente en Docker). Protege ese directorio y excluye la base de sesiones al compartir registros. El JWT de MCP conserva su vigencia habitual y permanece en el servidor.
